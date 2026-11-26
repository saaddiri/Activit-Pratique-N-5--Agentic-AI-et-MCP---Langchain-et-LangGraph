"""
Partie C - Agent LangChain qui utilise le serveur MCP via le protocole Streamable HTTP.

    1) python mcp_server.py
    2) python agent_mcp_client.py
       Question : Salaire de Mohamed
"""
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=True)

mcp_client = MultiServerMCPClient(
    {
        "mcp_server_tp5": {
            "transport": "streamable_http",
            "url": os.getenv("MCP_URL", "http://localhost:23000/mcp"),
        }
    }
)


async def main():
    # Découverte des tools exposés par le serveur MCP -> convertis en tools LangChain
    tools = await mcp_client.get_tools()
    print("Tools MCP disponibles :", [t.name for t in tools])

    agent = create_agent(
        model=ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0),
        tools=tools,
        system_prompt="Réponds à la question de l'utilisateur en utilisant les tools fournis.",
        checkpointer=InMemorySaver(),
    )
    config = {"configurable": {"thread_id": "mcp"}}
    while True:
        query = input("\nQuestion : ").strip()
        if query.lower() in {"exit", "quit"}:
            break
        response = await agent.ainvoke({"messages": [HumanMessage(query)]}, config=config)
        print(response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
