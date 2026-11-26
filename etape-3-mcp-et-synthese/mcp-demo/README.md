# Partie C — MCP

| Fichier | Rôle |
|---|---|
| `mcp_server.py` | Serveur MCP (FastMCP) qui expose 2 tools : `get_employee_infos` et `web_search`, en Streamable HTTP sur `http://localhost:23000/mcp` |
| `agent_mcp_client.py` | Agent LangChain (`create_agent`) qui récupère les tools via `MultiServerMCPClient` (transport `streamable_http`) |
| `agent_mcp_langgraph.py` | Même chose avec un graphe LangGraph construit à la main (`ToolNode` + `tools_condition`) |
| `n8n_mcp_agent_workflow.json` | Workflow N8N : Chat Trigger → AI Agent (OpenAI + mémoire) + MCP Client Tool en Streamable HTTP |

## 1. Lancer le serveur MCP

```bash
python mcp_server.py
# INFO: Uvicorn running on http://0.0.0.0:23000
```

## 2. Tester avec MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```

Dans l'interface web (http://localhost:6274) :
- **Transport Type** : `Streamable HTTP`
- **URL** : `http://localhost:23000/mcp`
- **Connect** → onglet **Tools** → **List Tools** : les deux tools apparaissent avec leur schéma JSON.
- On sélectionne `get_employee_infos`, `name = Mohamed` → **Run Tool** → `{"name": "Mohamed", "salary": 21000, ...}`

## 3. Agent LangChain / LangGraph client MCP

```bash
python agent_mcp_client.py
Tools MCP disponibles : ['get_employee_infos', 'web_search']
Question : Salaire de Mohamed
Le salaire de Mohamed est de 21 000.
Question : Quelle est la dernière version de LangGraph ?
...
```

```bash
python agent_mcp_langgraph.py "Quel est le poste de Yassine ?"
```

## 4. Agent N8N

1. Lancer N8N : `docker run -it --rm -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n`
   (ou `npx n8n`).
2. Ouvrir http://localhost:5678 → **Workflows → Import from file** → `n8n_mcp_agent_workflow.json`.
3. Dans le nœud **OpenAI Chat Model**, choisir ou créer la credential OpenAI.
4. Le nœud **MCP Client Tool** est configuré avec :
   - *Endpoint* : `http://host.docker.internal:23000/mcp` (N8N dans Docker) ou `http://localhost:23000/mcp` (N8N lancé avec npx)
   - *Server Transport* : `HTTP Streamable`
   - *Tools to include* : `All`
5. Cliquer sur **Open chat** et demander « Quel est le salaire de Saad ? » : l'agent appelle `get_employee_infos`
   via MCP (visible dans les logs du nœud et dans la console du serveur).
