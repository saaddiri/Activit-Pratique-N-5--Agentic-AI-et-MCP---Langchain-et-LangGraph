# Partie D — Travail de synthèse : SAV d'un distributeur d'appareils électroniques

Architecture vue en cours (tableau) :

![Architecture](architecture_tableau.jpg)

## Architecture implémentée

```mermaid
graph TD
    S([START]) -->|question + photo| O[orchestrateur<br/>LLM + sortie structurée]
    O -->|documentation| D[agent_documentaire<br/>LLM + ToolNode]
    O -->|garantie| G[agent_garantie<br/>LLM + ToolNode]
    D -->|rend la main| O
    G -->|rend la main| O
    O -->|réponse finale disponible| E([END])

    D -. client MCP<br/>Streamable HTTP .-> M[[Serveur MCP<br/>tool rag_multimodal]]
    M --> R[Agent RAG<br/>rechercher_passages / rechercher_figures]
    R --> C[(ChromaDB)]
    P[Manuels PDF] -->|texte → chunks| C
    P -->|images → légende + description vision| C
    G --> T[tool local consulter_garantie] --> DB[(registre SQLite<br/>lecture seule)]
```

| Fichier | Rôle |
|---|---|
| `orchestrateur.py` | Graphe LangGraph : `orchestrateur` → `agent_documentaire` / `agent_garantie` → `orchestrateur` → `END` |
| `mcp_rag_server.py` | Serveur MCP (FastMCP, Streamable HTTP, port 23001) qui publie l'outil distant `rag_multimodal` |
| `rag_multimodal.py` | Indexation multimodale des manuels dans ChromaDB + agent RAG qui produit une réponse sourcée |
| `outils_garantie.py` | Outil local `consulter_garantie` (SQLite ouvert en `mode=ro`) |
| `generer_donnees.py` | Génère les manuels PDF (texte + figures), la photo client `img_px200_01` et le registre |
| `langgraph.json` | Configuration LangGraph Studio |
| `data/` | `manuels/*.pdf`, `photos/img_px200_01.png`, `registre_garanties.db` |

### Fonctionnement

1. **Orchestrateur** : un LLM avec sortie structurée (`Analyse`) classe la demande dans **une seule** catégorie
   (`documentation` ou `garantie`) et extrait la référence de la photo et le numéro de série.
   Une arête conditionnelle envoie vers l'agent spécialisé. Quand l'agent revient avec `reponse_finale`,
   l'orchestrateur termine l'exécution (`END`).
2. **Agent documentaire** : agent `create_agent` (LLM + ToolNode) dont le seul tool, `rag_multimodal`, est
   récupéré par `MultiServerMCPClient` sur `http://localhost:23001/mcp` (transport `streamable_http`).
3. **Outil distant `rag_multimodal`** (serveur MCP) : derrière, un agent RAG :
   - décrit la photo client avec le LLM vision (`img_px200_01` → « triangle rouge avec point d'exclamation… ») ;
   - `rechercher_figures` : retrouve la figure correspondante (Figure 1 - pictogrammes, P2) ;
   - `rechercher_passages` : retrouve la signification et la procédure (bourrage papier, section 2) ;
   - rédige une réponse avec une section **Sources** (`[manuel_PX-200.pdf p.1]`, `[Figure 2 - … p.2]`).
   - Indexation : texte des pages découpé en chunks + images extraites des PDF (PyMuPDF), chacune indexée avec
     sa légende « Figure N - … » et une description générée par le modèle vision (Qwen via Groq, ou GPT-4o-mini), métadonnées `type`, `page`,
     `appareil`, `image_path`.
4. **Agent garantie** : agent (LLM + ToolNode) avec le tool local `consulter_garantie` qui lit le registre SQLite
   en lecture seule (`file:...?mode=ro`) et calcule la date de fin et le statut de la garantie.

## Lancer

```bash
# (une seule fois, déjà fait : les données sont versionnées)
python generer_donnees.py

# Terminal 1 : serveur MCP (indexe les manuels dans ChromaDB au premier lancement)
python mcp_rag_server.py

# Terminal 2 : les deux exemples de l'énoncé
python orchestrateur.py
# ou une demande libre
python orchestrateur.py "Ma TV-55 clignote en rouge trois fois, que faire ?"
```

Test du serveur MCP avec l'inspector : `npx @modelcontextprotocol/inspector` → Streamable HTTP →
`http://localhost:23001/mcp` → tool `rag_multimodal` (`question`, `image_ref = img_px200_01`).

LangGraph Studio : `langgraph dev` dans ce dossier (le serveur MCP doit tourner), graphe `sav_orchestrateur`.

## Résultats obtenus

Sortie complète des deux exemples de l'énoncé : [`resultats_exemples.md`](resultats_exemples.md).

| Exemple | Catégorie | Agent | Résultat |
|---|---|---|---|
| 1 — « Que signifie le pictogramme sur la photo jointe ? » (`img_px200_01`) | documentation | agent_documentaire | Le LLM vision reconnaît le triangle rouge ; le RAG retrouve le pictogramme **P2 = bourrage papier** et la procédure du manuel (bac de sortie B, capot arrière A, code E-02), avec les sources `[manuel_PX-200.pdf p.1]`, `[p.2]`, `[Figure 2]` |
| 2 — « Est-ce que mon imprimante est encore sous garantie ? » (`PX200-0042`) | garantie | agent_garantie | `consulter_garantie` → achat le 14/03/2025, fin le 14/03/2027, **sous garantie**, 108 jours restants au 26/11/2026 |
