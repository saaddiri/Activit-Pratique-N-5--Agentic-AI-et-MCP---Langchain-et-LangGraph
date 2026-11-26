# Model Context Protocol (MCP)

## Définition
MCP est un protocole ouvert qui standardise la manière dont une application d'IA (client) accède à des outils,
des ressources et des prompts exposés par des serveurs externes. Un même serveur MCP peut être utilisé par
n'importe quel client compatible (agent LangChain, LangGraph, N8N, IDE...) quel que soit le LLM
(OpenAI, Gemini, DeepSeek, Llama, Mistral).

## Messages et transports
Le protocole utilise des messages **JSON-RPC 2.0**. Trois mécanismes de transport existent :
- **stdio** : le serveur est lancé comme sous-processus local, la communication passe par l'entrée et la sortie standard ;
- **SSE** (Server Sent Events) : flux serveur vers client, avec des requêtes POST séparées du client vers le serveur (déprécié) ;
- **Streamable HTTP** : un unique endpoint HTTP (par défaut `/mcp`) qui accepte des POST et peut répondre en streaming. C'est le transport recommandé pour les serveurs distants.

## Implémentation Python
Avec le SDK officiel, on crée un serveur via `FastMCP`, on déclare des tools avec le décorateur `@mcp.tool()`
et on démarre le serveur avec `mcp.run(transport="streamable-http")`.
Côté client, le package `langchain-mcp-adapters` fournit `MultiServerMCPClient` qui convertit les tools MCP
en tools LangChain utilisables par `create_agent` ou un graphe LangGraph.

## Tester un serveur
L'outil `npx @modelcontextprotocol/inspector` ouvre une interface web qui permet de se connecter à un serveur
MCP (stdio, SSE ou Streamable HTTP), de lister ses tools et de les appeler avec des paramètres.

## N8N
N8N est une plateforme d'automatisation low code. Son nœud **AI Agent** peut utiliser le sous-nœud
**MCP Client Tool** pour se connecter à un serveur MCP en Streamable HTTP et utiliser ses tools.
