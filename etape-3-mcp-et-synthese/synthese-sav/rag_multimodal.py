"""
Agent RAG multimodal (derrière le tool MCP `rag_multimodal`).

Indexation (PDF -> ChromaDB) :
    - texte de chaque page découpé en chunks           -> documents type="texte"
    - images de chaque page extraites en PNG + légende
      "Figure N - ..." + description par un LLM vision -> documents type="figure" (metadata image_path)

Interrogation :
    - si une photo client est fournie (ex: img_px200_01), elle est décrite par le LLM vision
    - un agent LangChain dispose de 2 tools : rechercher_passages / rechercher_figures
    - il produit une réponse sourcée : [manuel_PX-200.pdf p.2] / [Figure 2 - manuel_PX-200.pdf p.2]

    python rag_multimodal.py --reindex          (re)construit la base Chroma
    python rag_multimodal.py "question" [image_ref]
"""
import base64
import os
import re
import sys
from pathlib import Path

import pymupdf
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain.tools import tool
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tp_models import get_embeddings, get_llm, get_vision_llm  # noqa: E402  (modèles configurés dans .env)

DATA = HERE / "data"
MANUELS, PHOTOS, FIGURES, CHROMA_DIR = DATA / "manuels", DATA / "photos", DATA / "figures", DATA / "chroma_db"
COLLECTION = "manuels_sav"

llm = get_llm()
vision_llm = get_vision_llm()      # modèle multimodal (texte + image)
embeddings = get_embeddings()


# ================================================================== vision
def decrire_image(path: Path, consigne: str) -> str:
    """Décrit une image avec le LLM vision (message multimodal texte + image base64)."""
    b64 = base64.b64encode(path.read_bytes()).decode()
    msg = HumanMessage(content=[
        {"type": "text", "text": consigne},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
    ])
    return vision_llm.invoke([msg]).content


def trouver_photo(image_ref: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg"):
        p = PHOTOS / f"{image_ref}{ext}"
        if p.exists():
            return p
    return None


# ================================================================== indexation
def _ouvrir_chroma() -> Chroma:
    return Chroma(collection_name=COLLECTION, embedding_function=embeddings, persist_directory=str(CHROMA_DIR))


def indexer(store: Chroma | None = None) -> Chroma:
    """(Ré)indexe les manuels. On vide la collection au lieu de supprimer le dossier :
    sous Windows, le fichier SQLite de Chroma reste verrouillé tant qu'il est ouvert."""
    store = store or _ouvrir_chroma()
    store.reset_collection()
    FIGURES.mkdir(parents=True, exist_ok=True)
    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=120)
    docs: list[Document] = []

    for pdf in sorted(MANUELS.glob("*.pdf")):
        appareil = pdf.stem.replace("manuel_", "")
        with pymupdf.open(pdf) as doc:
            for page in doc:
                num = page.number + 1
                texte = page.get_text()
                base_meta = {"source": pdf.name, "page": num, "appareil": appareil}
                # -- passages texte
                for chunk in splitter.split_text(texte):
                    docs.append(Document(page_content=chunk, metadata={**base_meta, "type": "texte"}))
                # -- figures
                legendes = re.findall(r"(Figure \d+ - [^\n]+)", texte)
                for i, img in enumerate(page.get_images(full=True)):
                    pix = pymupdf.Pixmap(doc, img[0])
                    if pix.n - pix.alpha >= 4:
                        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                    img_path = FIGURES / f"{pdf.stem}_p{num}_{i + 1}.png"
                    pix.save(img_path)
                    legende = legendes[i] if i < len(legendes) else f"Figure page {num}"
                    description = decrire_image(
                        img_path,
                        f"Cette figure provient du manuel de l'appareil {appareil} (légende : '{legende}'). "
                        "Décris précisément en français ce qu'elle montre : pictogrammes (forme, couleur, libellés), "
                        "zones, repères, composants.",
                    )
                    print(f"  figure indexée : {img_path.name} ({legende})")
                    docs.append(Document(
                        page_content=f"{legende}\n{description}",
                        metadata={**base_meta, "type": "figure", "legende": legende,
                                  "image_path": img_path.relative_to(HERE).as_posix()},
                    ))

    store.add_documents(docs)
    print(f"{len(docs)} documents indexés dans Chroma")
    return store


def get_vectorstore() -> Chroma:
    store = _ouvrir_chroma()
    if not store.get(limit=1)["ids"]:
        print("Base Chroma vide -> indexation des manuels...")
        store = indexer(store)
    return store


_vs: Chroma | None = None


def vs() -> Chroma:
    global _vs
    if _vs is None:
        _vs = get_vectorstore()
    return _vs


# ================================================================== tools de l'agent RAG
def _format(docs: list[Document]) -> str:
    out = []
    for d in docs:
        m = d.metadata
        ref = f"{m['source']} p.{m['page']}"
        if m["type"] == "figure":
            ref = f"{m['legende']} - {ref} - image: {m['image_path']}"
        out.append(f"[{ref}]\n{d.page_content}")
    return "\n\n".join(out) or "Aucun résultat."


@tool
def rechercher_passages(requete: str, appareil: str = "") -> str:
    """Recherche des passages de texte dans les manuels (procédures, signification des voyants, garantie...).
    `appareil` (optionnel) : PX-200 ou TV-55 pour filtrer sur un manuel."""
    filtre = {"$and": [{"type": "texte"}, {"appareil": appareil}]} if appareil else {"type": "texte"}
    return _format(vs().similarity_search(requete, k=4, filter=filtre))


@tool
def rechercher_figures(requete: str, appareil: str = "") -> str:
    """Recherche des figures (pictogrammes, schémas) dans les manuels à partir d'une description visuelle.
    `appareil` (optionnel) : PX-200 ou TV-55."""
    filtre = {"$and": [{"type": "figure"}, {"appareil": appareil}]} if appareil else {"type": "figure"}
    return _format(vs().similarity_search(requete, k=2, filter=filtre))


SYSTEM_RAG = """Tu es un agent RAG de support technique pour un service après-vente d'appareils électroniques.
Méthode :
1. Si une description de photo client est fournie, utilise rechercher_figures avec cette description visuelle
   pour identifier le pictogramme correspondant dans les manuels.
2. Utilise rechercher_passages pour trouver la signification et la procédure de résolution.
3. Rédige une réponse claire en français : signification du pictogramme / problème, puis étapes numérotées.
   Les étapes doivent reprendre FIDÈLEMENT la procédure du manuel (mêmes actions, mêmes zones, mêmes repères
   de figure, codes d'erreur) : n'ajoute aucune étape ni aucun conseil qui ne figure pas dans les passages.
4. Termine par une section "Sources" listant chaque passage et figure utilisés au format
   [fichier p.N] ou [Figure N - ... - fichier p.N].
N'invente rien : si les manuels ne contiennent pas l'information, dis-le."""

rag_agent = create_agent(model=llm, tools=[rechercher_passages, rechercher_figures], system_prompt=SYSTEM_RAG)


def _preparer_message(question: str, image_ref: str | None) -> str:
    message = f"Question du client : {question}"
    if image_ref:
        photo = trouver_photo(image_ref)
        if photo is None:
            message += f"\n(Photo {image_ref} introuvable.)"
        else:
            description = decrire_image(
                photo,
                "Photo de l'écran d'un appareil envoyée par un client au SAV. Décris précisément le pictogramme "
                "affiché (forme, couleur, symbole), les voyants allumés et tout texte visible.",
            )
            message += f"\nDescription de la photo jointe ({image_ref}) : {description}"
    return message


async def arepondre(question: str, image_ref: str | None = None) -> str:
    vs()
    result = await rag_agent.ainvoke({"messages": [HumanMessage(_preparer_message(question, image_ref))]})
    return result["messages"][-1].content


def repondre(question: str, image_ref: str | None = None) -> str:
    vs()
    result = rag_agent.invoke({"messages": [HumanMessage(_preparer_message(question, image_ref))]})
    return result["messages"][-1].content


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--reindex" in sys.argv:
        _vs = indexer()
    else:
        q = sys.argv[1] if len(sys.argv) > 1 else "Que signifie le pictogramme sur la photo ?"
        ref = sys.argv[2] if len(sys.argv) > 2 else "img_px200_01"
        print(repondre(q, ref))
