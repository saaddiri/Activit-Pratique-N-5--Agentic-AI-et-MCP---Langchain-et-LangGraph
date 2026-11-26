# Activité Pratique N°5 — Agentic AI et MCP : LangChain et LangGraph

Encadrant : Pr. Mohamed YOUSSFI — Réalisé par : Saad DIRI

Le TP est découpé en **3 étapes** (un dossier et un commit par étape) :

| Étape | Dossier | Contenu |
|---|---|---|
| 1 | [`etape-1-langchain`](etape-1-langchain) | **Partie A — LangChain** : agent simple, mémoire, tools, DuckDuckGo / Tavily / PythonREPLTool, middlewares (dynamic model, dynamic prompt, gestion d'erreurs des tools, guardrails, Human In The Loop), chatbot RAG agentique |
| 2 | [`etape-2-langgraph`](etape-2-langgraph) | **Partie B — LangGraph** : concepts de base (state, reducers, nodes, edges conditionnels, boucles, parallélisme, mémoire, streaming, interrupt), chatbot Agentic RAG, LangGraph Studio, interface Streamlit |
| 3 | [`etape-3-mcp-et-synthese`](etape-3-mcp-et-synthese) | **Partie C — MCP** : serveur MCP à 2 tools, MCP Inspector, agents LangChain/LangGraph et N8N clients en Streamable HTTP. **Partie D — Synthèse** : SAV multi-agents (orchestrateur LangGraph, agent documentaire + outil distant MCP `rag_multimodal`, agent garantie + outil local `consulter_garantie`) |

[`knowledge_base/`](knowledge_base) contient les documents indexés par les chatbots RAG des étapes 1 et 2.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate sous Linux/Mac)
pip install -r requirements.txt
copy .env.example .env          # puis renseigner GROQ_API_KEY (et TAVILY_API_KEY)
```

### Choix du modèle

Les modèles sont centralisés dans [`tp_models.py`](tp_models.py) et choisis dans `.env` (format `fournisseur:modèle`) :

- par défaut **Groq (gratuit)** : `groq:openai/gpt-oss-120b` (agents), `groq:openai/gpt-oss-20b` (petit modèle),
  `groq:qwen/qwen3.8-27b` (vision) et des embeddings **locaux** FastEmbed (multilingue, sans clé API) ;
- pour **OpenAI** : `LLM_MODEL=openai:gpt-4o-mini`, `VISION_MODEL=openai:gpt-4o-mini`,
  `EMBEDDINGS_MODEL=openai:text-embedding-3-small` (voir `.env.example`).

Prérequis supplémentaires : Node.js (pour `npx @modelcontextprotocol/inspector`) et N8N (Docker ou `npx n8n`).

## Démarrage rapide

```bash
# Étape 1
jupyter notebook etape-1-langchain/01_agent_langchain.ipynb
python etape-1-langchain/02_agentic_rag_chatbot.py

# Étape 2
jupyter notebook etape-2-langgraph/01_bases_langgraph.ipynb
cd etape-2-langgraph/agentic_rag && langgraph dev                 # LangGraph Studio
cd etape-2-langgraph/agentic_rag && streamlit run app_streamlit.py

# Étape 3 - MCP
python etape-3-mcp-et-synthese/mcp-demo/mcp_server.py             # http://localhost:23000/mcp
npx @modelcontextprotocol/inspector
python etape-3-mcp-et-synthese/mcp-demo/agent_mcp_client.py

# Étape 3 - Synthèse SAV
python etape-3-mcp-et-synthese/synthese-sav/mcp_rag_server.py     # http://localhost:23001/mcp
python etape-3-mcp-et-synthese/synthese-sav/orchestrateur.py
```

## Stack

LangChain 1.x (`create_agent`, middlewares) · LangGraph 1.x · Groq (gpt-oss, Qwen vision) ou OpenAI · FastEmbed ·
FAISS · ChromaDB · PyMuPDF · MCP Python SDK (FastMCP, Streamable HTTP) · langchain-mcp-adapters · Streamlit · N8N
