# Étape 1 — Partie A : LangChain

| Fichier | Contenu |
|---|---|
| [`01_agent_langchain.ipynb`](01_agent_langchain.ipynb) | Agent simple, mémoire, tools personnalisés, tools prédéfinis (DuckDuckGo, Tavily, PythonREPLTool), middlewares (`dynamic_model`, `dynamic_prompt`, gestion d'erreurs des tools, Guardrails PII / before_agent / after_agent, Human In The Loop, middleware personnalisé) |
| [`02_agentic_rag_chatbot.py`](02_agentic_rag_chatbot.py) | Chatbot RAG agentique : le retriever FAISS est un tool `kb_search`, l'agent décide quand et comment chercher, avec mémoire conversationnelle |

La base de connaissances indexée se trouve dans [`../knowledge_base`](../knowledge_base) (fichiers `.md`, on peut y ajouter des `.pdf`).

## Lancer

```bash
pip install -r ../requirements.txt
cp ../.env.example ../.env   # renseigner OPENAI_API_KEY et TAVILY_API_KEY
jupyter notebook 01_agent_langchain.ipynb
python 02_agentic_rag_chatbot.py
```

## Points clés

- **Agent = LLM + tools + prompt + mémoire**, boucle ReAct (Reasoning → Action → Observation).
- **Mémoire** : `checkpointer=InMemorySaver()` + `config={"configurable": {"thread_id": ...}}`.
- **Tools** : décorateur `@tool`, la docstring sert de description au LLM.
- **Middlewares** :
  - `@wrap_model_call` → choix dynamique du modèle (`request.override(model=...)`)
  - `@dynamic_prompt` → prompt système calculé à partir du `context`
  - `@wrap_tool_call` → capture des exceptions des tools et renvoi d'un `ToolMessage` d'erreur
  - `PIIMiddleware`, `@before_agent`, `@after_agent` → guardrails déterministes et basés sur un modèle
  - `HumanInTheLoopMiddleware` → interruption avant un tool sensible, reprise avec `Command(resume=...)`
- **RAG agentique** : contrairement au RAG classique (retrieve puis generate systématiquement), l'agent choisit
  d'appeler ou non le tool de recherche, et peut le rappeler avec une requête reformulée.
