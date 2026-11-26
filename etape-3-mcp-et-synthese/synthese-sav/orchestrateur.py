"""
Travail de synthèse - SAV d'un distributeur d'appareils électroniques.

Orchestrateur LangGraph :

    START -> orchestrateur --documentation--> agent_documentaire --+
                 ^   |                                             |
                 |   +-----garantie------> agent_garantie ---------+
                 +-------------------------------------------------+
             orchestrateur --(réponse finale disponible)--> END

- orchestrateur      : analyse la demande (LLM + sortie structurée) -> catégorie unique, référence photo,
                       numéro de série ; termine dès qu'une réponse finale est disponible
- agent_documentaire : agent (LLM + ToolNode) dont le tool `rag_multimodal` est DISTANT : publié par le
                       serveur MCP (mcp_rag_server.py) et appelé via un client MCP en Streamable HTTP
- agent_garantie     : agent (LLM + ToolNode) avec le tool LOCAL `consulter_garantie` (registre en lecture seule)

    python mcp_rag_server.py      (terminal 1)
    python orchestrateur.py       (terminal 2) -> exécute les deux exemples de l'énoncé
    python orchestrateur.py "Ma TV-55 clignote en rouge 3 fois"
"""
import asyncio
import os
import sys
from pathlib import Path
from typing import Annotated, Literal, Optional, TypedDict

from langchain.agents import create_agent
from langchain.messages import AIMessage, HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

from outils_garantie import consulter_garantie

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tp_models import get_llm  # noqa: E402  (modèles configurés dans .env)

MCP_RAG_URL = os.getenv("MCP_RAG_URL", "http://localhost:23001/mcp")
llm = get_llm()


# ================================================================== état partagé
class SAVState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    categorie: Literal["documentation", "garantie"]
    agent: str
    image_ref: Optional[str]
    numero_serie: Optional[str]
    reponse_finale: str


# ================================================================== orchestrateur
class Analyse(BaseModel):
    """Résultat de l'analyse d'une demande client."""
    categorie: Literal["documentation", "garantie"] = Field(
        description="documentation : dépannage / question technique / pictogramme / photo d'écran ; "
                    "garantie : vérification de la garantie d'un appareil à partir d'un numéro de série")
    image_ref: Optional[str] = Field(None, description="référence de la photo jointe, ex: img_px200_01, sinon null")
    numero_serie: Optional[str] = Field(
        None, description="numéro de série explicitement donné par le client, au format MODELE-NNNN "
                          "(ex: PX200-0042). Le nom d'un modèle (ex: PX-200) n'est PAS un numéro de série : null")


def _question(state: SAVState) -> str:
    return next(m.content for m in state["messages"] if isinstance(m, HumanMessage))


def orchestrateur(state: SAVState) -> dict:
    if state.get("reponse_finale"):
        print(f"[orchestrateur] réponse finale reçue de {state['agent']} -> FIN")
        return {}
    analyse = llm.with_structured_output(Analyse, method="json_schema").invoke(
        "Tu es l'orchestrateur du service après-vente. Classe la demande dans UNE seule catégorie et extrais "
        f"les références utiles.\n\nDemande : {_question(state)}"
    )
    agent = "agent_documentaire" if analyse.categorie == "documentation" else "agent_garantie"
    print(f"[orchestrateur] catégorie = {analyse.categorie} -> {agent} "
          f"(image_ref={analyse.image_ref}, numero_serie={analyse.numero_serie})")
    return {"categorie": analyse.categorie, "agent": agent,
            "image_ref": analyse.image_ref, "numero_serie": analyse.numero_serie}


def router(state: SAVState) -> Literal["agent_documentaire", "agent_garantie", "__end__"]:
    if state.get("reponse_finale"):
        return END
    return state["agent"]


# ================================================================== agent documentaire (tool distant MCP)
mcp_client = MultiServerMCPClient({"sav_rag": {"transport": "streamable_http", "url": MCP_RAG_URL}})

PROMPT_DOC = """Tu es l'agent documentaire du SAV. Pour toute demande de dépannage, appelle le tool rag_multimodal
avec la question du client et, si elle existe, la référence de la photo (image_ref).
Ta réponse finale doit être EXACTEMENT le texte renvoyé par rag_multimodal, recopié mot pour mot,
sans rien ajouter, retirer ni reformuler (y compris la section Sources)."""


async def agent_documentaire(state: SAVState) -> dict:
    tools = await mcp_client.get_tools()            # découverte du tool distant via le client MCP
    agent = create_agent(model=llm, tools=tools, system_prompt=PROMPT_DOC)
    demande = _question(state)
    if state.get("image_ref"):
        demande += f"\n(image_ref = {state['image_ref']})"
    result = await agent.ainvoke({"messages": [HumanMessage(demande)]})
    reponse = result["messages"][-1].content
    return {"reponse_finale": reponse, "messages": [AIMessage(reponse, name="agent_documentaire")]}


# ================================================================== agent garantie (tool local)
PROMPT_GARANTIE = """Tu es l'agent garantie du SAV. Utilise le tool consulter_garantie avec le numéro de série
du client, puis réponds clairement : modèle, date d'achat, date de fin de garantie, statut (sous garantie ou non)
et nombre de jours restants à la date de vérification (champ date_verification). Si le numéro est inconnu ou absent, demande au client de le vérifier
(étiquette au dos de l'appareil)."""

garantie_agent = create_agent(model=llm, tools=[consulter_garantie], system_prompt=PROMPT_GARANTIE)


def agent_garantie(state: SAVState) -> dict:
    demande = _question(state)
    if state.get("numero_serie"):
        demande += f"\n(numéro de série extrait : {state['numero_serie']})"
    result = garantie_agent.invoke({"messages": [HumanMessage(demande)]})
    reponse = result["messages"][-1].content
    return {"reponse_finale": reponse, "messages": [AIMessage(reponse, name="agent_garantie")]}


# ================================================================== graphe
def build_graph(checkpointer=None):
    g = StateGraph(SAVState)
    g.add_node("orchestrateur", orchestrateur)
    g.add_node("agent_documentaire", agent_documentaire)
    g.add_node("agent_garantie", agent_garantie)
    g.add_edge(START, "orchestrateur")
    g.add_conditional_edges("orchestrateur", router, ["agent_documentaire", "agent_garantie", END])
    g.add_edge("agent_documentaire", "orchestrateur")   # l'agent rend la main à l'orchestrateur
    g.add_edge("agent_garantie", "orchestrateur")
    return g.compile(checkpointer=checkpointer)


graph = build_graph()   # exposé à LangGraph Studio (langgraph.json)

EXEMPLES = [
    ("Exemple 1 - Assistance documentaire",
     "Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ? "
     "La photo est fournie sous la référence img_px200_01."),
    ("Exemple 2 - Vérification de garantie",
     "Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042."),
]


async def main():
    sys.stdout.reconfigure(encoding="utf-8")
    exemples = [("Demande", " ".join(sys.argv[1:]))] if len(sys.argv) > 1 else EXEMPLES
    for titre, demande in exemples:
        print("=" * 90, f"\n{titre}\n« {demande} »\n" + "-" * 90)
        state = await graph.ainvoke({"messages": [HumanMessage(demande)]})
        print(f"\nCatégorie : {state['categorie']}  ·  Agent : {state['agent']}\n")
        print(state["reponse_finale"], "\n")


if __name__ == "__main__":
    asyncio.run(main())
