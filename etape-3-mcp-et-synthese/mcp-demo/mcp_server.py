"""
Partie C - Serveur MCP (FastMCP) exposant deux tools en Streamable HTTP.

    python mcp_server.py           -> http://localhost:23000/mcp

Tools :
    - get_employee_infos(name)     : infos RH d'un employé (données locales)
    - web_search(query)            : recherche web (Tavily si TAVILY_API_KEY, sinon DuckDuckGo)
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=True)

mcp = FastMCP(name="mcp-server-tp5", host="0.0.0.0", port=int(os.getenv("MCP_PORT", 23000)))

EMPLOYEES = {
    "mohamed": {"name": "Mohamed", "salary": 21000, "currency": "MAD", "seniority": 12, "job": "Architecte logiciel"},
    "saad": {"name": "Saad", "salary": 15000, "currency": "MAD", "seniority": 2, "job": "Data Engineer"},
    "yassine": {"name": "Yassine", "salary": 18000, "currency": "MAD", "seniority": 6, "job": "DevOps"},
}


@mcp.tool()
def get_employee_infos(name: str) -> dict:
    """Retourne les informations d'un employé (nom, salaire mensuel en MAD, ancienneté, poste) à partir de son prénom."""
    return EMPLOYEES.get(name.strip().lower(), {"error": f"Aucun employé nommé {name}"})


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Recherche sur le web et retourne les résultats (titre, extrait, URL)."""
    if os.getenv("TAVILY_API_KEY"):
        from langchain_tavily import TavilySearch

        res = TavilySearch(max_results=max_results).invoke({"query": query})
        return "\n".join(f"- {r['title']} : {r['content'][:300]} ({r['url']})" for r in res.get("results", []))
    from ddgs import DDGS

    res = DDGS().text(query, max_results=max_results)
    return "\n".join(f"- {r['title']} : {r['body']} ({r['href']})" for r in res) or "Aucun résultat"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
