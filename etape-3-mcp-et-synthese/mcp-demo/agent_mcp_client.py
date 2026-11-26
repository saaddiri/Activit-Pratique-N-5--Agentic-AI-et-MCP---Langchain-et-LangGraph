"""
Partie C - Agent LangChain qui utilise le serveur MCP via le protocole Streamable HTTP.

    1) python mcp_server.py
    2) python agent_mcp_client.py
       Question : Salaire de Mohamed
"""
import asyncio
import os
from pathlib import Path

from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import InMemorySaver

import sys  # noqa: E402,I001
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tp_models import get_llm  # noqa: E402  (modèles configurés dans .env)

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
        model=get_llm(),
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
