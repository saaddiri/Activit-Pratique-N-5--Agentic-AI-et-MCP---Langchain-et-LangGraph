"""
Variante LangGraph : graphe ReAct construit à la main dont les tools viennent du serveur MCP.

    python mcp_server.py
    python agent_mcp_langgraph.py "Quel est le poste de Yassine ?"
"""
import asyncio
import os
import sys
from pathlib import Path
from typing import Annotated, Sequence, TypedDict

from dotenv import load_dotenv
from langchain.messages import AnyMessage, HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=True)


class State(TypedDict):
    messages: Annotated[Sequence[AnyMessage], add_messages]


async def build_graph():
    client = MultiServerMCPClient(
        {"tp5": {"transport": "streamable_http", "url": os.getenv("MCP_URL", "http://localhost:23000/mcp")}}
    )
    tools = await client.get_tools()
    llm = ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0).bind_tools(tools)

    async def assistant(state: State):
        system = SystemMessage("Utilise les tools MCP pour répondre.")
        return {"messages": [await llm.ainvoke([system] + list(state["messages"]))]}

    g = StateGraph(State)
    g.add_node("assistant", assistant)
    g.add_node("tools", ToolNode(tools))
    g.add_edge(START, "assistant")
    g.add_conditional_edges("assistant", tools_condition)
    g.add_edge("tools", "assistant")
    return g.compile()


async def main():
    graph = await build_graph()
    question = " ".join(sys.argv[1:]) or "Quel est le salaire de Mohamed ?"
    result = await graph.ainvoke({"messages": [HumanMessage(question)]})
    for m in result["messages"]:
        m.pretty_print()


if __name__ == "__main__":
    asyncio.run(main())
