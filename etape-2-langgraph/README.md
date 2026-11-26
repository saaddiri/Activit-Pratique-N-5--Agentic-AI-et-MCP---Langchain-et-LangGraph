# Étape 2 — Partie B : LangGraph

## Partie 1 : bases de LangGraph

[`01_bases_langgraph.ipynb`](01_bases_langgraph.ipynb) :

1. Graphe simple (State, Node, `START`/`END`, `compile`, visualisation Mermaid)
2. Reducers (`operator.add`, `add_messages`, remplacement par défaut)
3. Arête conditionnelle (`add_conditional_edges`)
4. Boucle (relance tant que le dossier est incomplet)
5. Exécution parallèle (fan-out / fan-in dans un super-step)
6. Agent ReAct construit à la main (`bind_tools` + `ToolNode`)
7. Mémoire (`InMemorySaver`, `thread_id`, `get_state`)
8. Streaming (`stream_mode="updates"`)
9. Human In The Loop (`interrupt()` / `Command(resume=...)`)

## Partie 2 : chatbot Agentic RAG

Dossier [`agentic_rag/`](agentic_rag) :

| Fichier | Rôle |
|---|---|
| `rag_graph.py` | Graphe Agentic RAG + version CLI (`python rag_graph.py`) |
| `langgraph.json` | Configuration pour LangGraph Studio |
| `app_streamlit.py` | Interface web Streamlit |

```mermaid
graph TD
    S([START]) --> G[generate_query_or_respond]
    G -- tool call --> R[retrieve - ToolNode]
    G -- réponse directe --> E([END])
    R -- grade_documents : pertinent --> A[generate_answer]
    R -- grade_documents : non pertinent --> W[rewrite_question]
    W --> G
    A --> E
```

- **generate_query_or_respond** : le LLM choisit entre répondre directement ou appeler le tool de recherche.
- **retrieve** : recherche vectorielle FAISS sur [`../knowledge_base`](../knowledge_base).
- **grade_documents** : un LLM avec sortie structurée (`oui`/`non`) juge la pertinence des extraits.
- **rewrite_question** : reformule la question (2 fois maximum) puis relance la recherche.
- **generate_answer** : réponse finale qui cite ses sources.

### Tester avec LangGraph Studio

```bash
cd agentic_rag
langgraph dev
```

Studio s'ouvre sur `https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024`.
On choisit le graphe `agentic_rag` et on envoie par exemple
`{"messages": [{"role": "user", "content": "Quels sont les transports MCP ?"}]}`.
Studio affiche le passage par chaque nœud et l'état après chaque étape.

![LangGraph Studio](captures/studio.png)

### Interface Streamlit

```bash
cd agentic_rag
streamlit run app_streamlit.py
```

L'interface garde la mémoire de la conversation (un `thread_id` par session), montre les étapes du graphe
(requête de recherche, nombre d'extraits, reformulations) et affiche le graphe dans la barre latérale.

![Interface Streamlit](captures/streamlit.png)
