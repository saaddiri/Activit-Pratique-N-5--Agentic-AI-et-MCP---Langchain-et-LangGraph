# Partie C — MCP

| Fichier | Rôle |
|---|---|
| `mcp_server.py` | Serveur MCP (FastMCP) qui expose 2 tools : `get_employee_infos` et `web_search`, en Streamable HTTP sur `http://localhost:23000/mcp` |
| `agent_mcp_client.py` | Agent LangChain (`create_agent`) qui récupère les tools via `MultiServerMCPClient` (transport `streamable_http`) |
| `agent_mcp_langgraph.py` | Même chose avec un graphe LangGraph construit à la main (`ToolNode` + `tools_condition`) |
| `n8n_mcp_agent_workflow.json` | Workflow N8N : Chat Trigger → AI Agent (Groq + mémoire) + MCP Client Tool en Streamable HTTP |

## 1. Lancer le serveur MCP

```bash
python mcp_server.py
# INFO: Uvicorn running on http://0.0.0.0:23000
```

## 2. Tester avec MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```

Dans l'interface web (lien affiché dans le terminal, http://127.0.0.1:6274?MCP_INSPECTOR_API_TOKEN=...) :
- **Add Servers** (ou **Edit** sur un serveur existant) : transport `streamable-http`, URL `http://localhost:23000/mcp`
- Activer l'interrupteur → **Connected**
- Onglet **Tools** : les deux tools `get_employee_infos` et `web_search` apparaissent avec leur schéma
- `get_employee_infos`, `Name = Mohamed` → **Execute Tool** → `{"name": "Mohamed", "salary": 21000, "currency": "MAD", ...}`

![MCP Inspector](captures/mcp_inspector.png)

## 3. Agent LangChain / LangGraph client MCP

```bash
python agent_mcp_client.py
Tools MCP disponibles : ['get_employee_infos', 'web_search']
Question : Quel est le salaire de Mohamed ?
Le salaire de Mohamed est de 21 000 MAD.
Question : Et son poste ?
Son poste est Architecte logiciel.            <- mémoire de la conversation
Question : Quelle est la dernière version de LangGraph ?
...                                            <- tool web_search (Tavily)
```

```bash
python agent_mcp_langgraph.py "Quel est le poste de Yassine ?"
```

## 4. Agent N8N

1. Lancer N8N : `docker run -it --rm -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n`
   (ou `npx n8n`).
2. Ouvrir http://localhost:5678 → **Workflows → Import from file** → `n8n_mcp_agent_workflow.json`.
3. Dans le nœud **Groq Chat Model** (modèle `openai/gpt-oss-20b`), créer la credential Groq (clé `gsk_...`).
   Pour OpenAI, remplacer ce nœud par **OpenAI Chat Model**.
4. Le nœud **MCP Client Tool** est configuré avec :
   - *Endpoint* : `http://host.docker.internal:23000/mcp` (N8N dans Docker) ou `http://localhost:23000/mcp` (N8N lancé avec npx)
   - *Server Transport* : `HTTP Streamable`
   - *Tools to include* : `All`
5. Cliquer sur **Open chat** et demander « Quel est le salaire de Saad ? » : l'agent appelle `get_employee_infos`
   via MCP (visible dans les logs du nœud et dans la console du serveur).

   Import possible en ligne de commande :
   `docker cp n8n_mcp_agent_workflow.json n8n:/tmp/wf.json && docker exec n8n n8n import:workflow --input=/tmp/wf.json`

![Agent N8N utilisant le serveur MCP](captures/n8n_agent_mcp.png)
