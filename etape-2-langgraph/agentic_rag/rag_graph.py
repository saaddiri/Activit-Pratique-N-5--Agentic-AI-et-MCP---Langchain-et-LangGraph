"""
Partie B.2 - Chatbot Agentic RAG avec LangGraph.

Graphe :
    START -> generate_query_or_respond --(tool call ?)--> retrieve --> grade_documents
                     |                                                   |        |
                     +-- (pas de tool call) --> END        pertinent --> generate_answer --> END
                                                           non pertinent --> rewrite_question --> generate_query_or_respond

- generate_query_or_respond : le LLM décide s'il doit chercher dans la base (tool call) ou répondre directement
- retrieve                  : ToolNode qui exécute le tool de recherche vectorielle
- grade_documents           : un LLM juge si les documents récupérés sont pertinents (sortie structurée)
- rewrite_question          : reformule la question si les documents ne sont pas pertinents (max 2 fois)
- generate_answer           : génère la réponse finale sourcée à partir du contexte

`graph` est exporté pour LangGraph Studio (voir langgraph.json).
`build_graph(checkpointer)` est utilisé par l'interface Streamlit (mémoire par thread).
"""
import os
from pathlib import Path
from typing import Annotated, Literal, Sequence, TypedDict

from dotenv import load_dotenv
from langchain.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langchain.tools import tool
from langchain_community.document_loaders import DirectoryLoader, PyPDFDirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env", override=True)

KB_DIR = Path(os.getenv("KB_DIR", ROOT / "knowledge_base"))
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
MAX_REWRITES = 2

# ---------------------------------------------------------------- 1) Indexation
def _load_documents():
    docs = []
    for pattern in ("**/*.md", "**/*.txt"):
        docs += DirectoryLoader(str(KB_DIR), glob=pattern, loader_cls=TextLoader,
                                loader_kwargs={"encoding": "utf-8"}).load()
    if any(KB_DIR.glob("**/*.pdf")):
        docs += PyPDFDirectoryLoader(str(KB_DIR)).load()
    return docs


_chunks = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150).split_documents(_load_documents())
_vectorstore = FAISS.from_documents(_chunks, OpenAIEmbeddings(model="text-embedding-3-small"))
_retriever = _vectorstore.as_retriever(search_kwargs={"k": 4})


# ---------------------------------------------------------------- 2) Tool de recherche
@tool
def retrieve_documents(query: str) -> str:
    """Recherche dans la base de connaissances du cours : agents IA, pattern ReAct, LangChain,
    middlewares, guardrails, LangGraph (state, nodes, edges, checkpointer, Studio, multi-agents),
    MCP (transports, FastMCP, inspector, N8N)."""
    docs = _retriever.invoke(query)
    return "\n\n".join(f"[source: {Path(d.metadata.get('source', '?')).name}]\n{d.page_content}" for d in docs)


tools = [retrieve_documents]
llm = ChatOpenAI(model=MODEL, temperature=0)


# ---------------------------------------------------------------- 3) État
class RagState(TypedDict):
    messages: Annotated[Sequence[AnyMessage], add_messages]
    rewrites: int


def _last_question(state: RagState) -> str:
    for m in reversed(state["messages"]):
        if isinstance(m, HumanMessage):
            return m.content
    return ""


# ---------------------------------------------------------------- 4) Nœuds
SYSTEM = SystemMessage(
    "Tu es l'assistant d'un cours d'Agentic AI (LangChain, LangGraph, MCP). "
    "Pour toute question technique, appelle le tool retrieve_documents. "
    "Pour une salutation ou une question sur la conversation elle-même, réponds directement."
)


def generate_query_or_respond(state: RagState):
    response = llm.bind_tools(tools).invoke([SYSTEM] + list(state["messages"]))
    return {"messages": [response]}


class GradeDocuments(BaseModel):
    """Score binaire de pertinence des documents récupérés."""
    binary_score: Literal["oui", "non"] = Field(description="'oui' si les documents sont pertinents pour la question")


def grade_documents(state: RagState) -> Literal["generate_answer", "rewrite_question"]:
    """Arête conditionnelle : les documents récupérés répondent-ils à la question ?"""
    if state.get("rewrites", 0) >= MAX_REWRITES:
        return "generate_answer"
    question = _last_question(state)
    context = state["messages"][-1].content
    grade = llm.with_structured_output(GradeDocuments).invoke(
        f"Tu évalues la pertinence d'extraits de documents pour une question.\n"
        f"Question : {question}\n\nExtraits :\n{context}\n\n"
        "Les extraits contiennent-ils des informations utiles pour répondre ? Réponds 'oui' ou 'non'."
    )
    return "generate_answer" if grade.binary_score == "oui" else "rewrite_question"


def rewrite_question(state: RagState):
    question = _last_question(state)
    better = llm.invoke(
        "Reformule cette question pour améliorer une recherche sémantique dans une base de documents "
        f"techniques sur LangChain / LangGraph / MCP. Retourne uniquement la question reformulée.\n\n{question}"
    ).content
    return {"messages": [HumanMessage(better)], "rewrites": state.get("rewrites", 0) + 1}


def generate_answer(state: RagState):
    question = _last_question(state)
    context = state["messages"][-1].content
    answer = llm.invoke(
        "Tu es un assistant pédagogique. Réponds à la question uniquement à partir du contexte, "
        "de façon claire et concise, et cite les sources entre crochets (ex: [02_langgraph.md]). "
        "Si le contexte ne permet pas de répondre, dis-le.\n\n"
        f"Question : {question}\n\nContexte :\n{context}"
    )
    return {"messages": [AIMessage(answer.content)], "rewrites": 0}


# ---------------------------------------------------------------- 5) Graphe
def build_graph(checkpointer=None):
    wf = StateGraph(RagState)
    wf.add_node("generate_query_or_respond", generate_query_or_respond)
    wf.add_node("retrieve", ToolNode(tools))
    wf.add_node("rewrite_question", rewrite_question)
    wf.add_node("generate_answer", generate_answer)

    wf.add_edge(START, "generate_query_or_respond")
    wf.add_conditional_edges("generate_query_or_respond", tools_condition, {"tools": "retrieve", END: END})
    wf.add_conditional_edges("retrieve", grade_documents, ["generate_answer", "rewrite_question"])
    wf.add_edge("rewrite_question", "generate_query_or_respond")
    wf.add_edge("generate_answer", END)
    return wf.compile(checkpointer=checkpointer)


# Graphe exposé à LangGraph Studio (le serveur gère lui-même la persistance)
graph = build_graph()


if __name__ == "__main__":
    from langgraph.checkpoint.memory import InMemorySaver

    chat = build_graph(InMemorySaver())
    cfg = {"configurable": {"thread_id": "cli"}}
    while (q := input("\nQuestion : ").strip()) not in {"exit", "quit"}:
        for update in chat.stream({"messages": [HumanMessage(q)], "rewrites": 0}, cfg, stream_mode="updates"):
            print("  ->", ", ".join(update.keys()))
        print(chat.get_state(cfg).values["messages"][-1].content)
