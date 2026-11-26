"""
Partie A - Chatbot basé sur un RAG agentique (LangChain).

Différence avec un RAG classique : la recherche dans la base vectorielle est un *tool*.
C'est l'agent (pattern ReAct) qui décide s'il doit chercher, avec quelle requête,
et s'il doit relancer une recherche reformulée avant de répondre.

Usage :
    python 02_agentic_rag_chatbot.py
    > Question : C'est quoi le transport streamable-http ?
"""
from pathlib import Path

from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain.tools import tool
from langchain_community.document_loaders import DirectoryLoader, PyPDFDirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import InMemorySaver

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tp_models import get_embeddings, get_llm  # noqa: E402  (modèles configurés dans .env)

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"


# 1) Ingestion : chargement des documents (.md/.txt et .pdf) + découpage en chunks
def load_documents(folder: Path):
    docs = []
    for pattern in ("**/*.md", "**/*.txt"):
        docs += DirectoryLoader(str(folder), glob=pattern, loader_cls=TextLoader,
                                loader_kwargs={"encoding": "utf-8"}).load()
    if any(folder.glob("**/*.pdf")):
        docs += PyPDFDirectoryLoader(str(folder)).load()
    return docs


def build_vectorstore():
    docs = load_documents(KB_DIR)
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    print(f"{len(docs)} documents -> {len(chunks)} chunks indexés")
    # 2) Embeddings + base vectorielle FAISS
    return FAISS.from_documents(chunks, get_embeddings())


vectorstore = build_vectorstore()
retriever = vectorstore.as_retriever(search_kwargs={"k": 4})


# 3) Le retriever devient un tool de l'agent
@tool
def kb_search(query: str) -> str:
    """Recherche dans la base de connaissances du cours (Agentic AI, LangChain, middlewares,
    guardrails, LangGraph, LangGraph Studio, MCP, transports, N8N).
    Utilise une requête courte et précise. Retourne des extraits avec leur source."""
    docs = retriever.invoke(query)
    if not docs:
        return "Aucun document pertinent."
    return "\n\n".join(
        f"[source: {Path(d.metadata.get('source', '?')).name}]\n{d.page_content}" for d in docs
    )


SYSTEM_PROMPT = """Tu es un assistant pédagogique pour un cours d'Agentic AI.
- Pour toute question technique, utilise d'abord le tool kb_search (tu peux l'appeler plusieurs fois
  avec des requêtes reformulées si le premier résultat ne suffit pas).
- Réponds uniquement à partir des extraits trouvés et cite les sources entre crochets, ex: [03_mcp.md].
- Si l'information n'est pas dans la base (y compris pour une question de culture générale hors du cours),
  n'utilise pas tes connaissances : réponds "Je ne sais pas, cette information n'est pas dans la base de connaissances."
- Pour les salutations ou les questions sur la conversation, réponds directement sans tool."""

# 4) Agent + mémoire conversationnelle => chatbot
chatbot = create_agent(
    model=get_llm(),
    tools=[kb_search],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=InMemorySaver(),
)


def main():
    config = {"configurable": {"thread_id": "rag-chat"}}
    print("Chatbot RAG agentique (tapez 'exit' pour quitter)")
    while True:
        question = input("\nQuestion : ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue
        before = len(chatbot.get_state(config).values.get("messages", []))
        result = chatbot.invoke({"messages": [HumanMessage(question)]}, config=config)
        new_messages = result["messages"][before:]
        tool_calls = [tc["args"] for m in new_messages for tc in getattr(m, "tool_calls", [])]
        if tool_calls:
            print(f"   (recherches effectuées : {tool_calls})")
        print(f"\nAssistant : {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
