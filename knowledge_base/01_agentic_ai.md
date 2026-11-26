# Agentic AI : concepts fondamentaux

## Définition d'un agent
Un agent d'intelligence artificielle est une entité autonome composée de quatre éléments :
- un **cerveau** : le modèle de langage (LLM) qui raisonne ;
- un **corps** : les outils (tools) qui permettent d'agir sur l'environnement (bases de données, API, recherche web, exécution de code) ;
- un **prompt système** qui décrit le but à atteindre et le comportement attendu ;
- une **mémoire conversationnelle** qui maintient le contexte entre les échanges.

## Le pattern ReAct
ReAct signifie *Reasoning and Acting*. L'agent alterne trois phases en boucle :
1. **Reasoning** : le LLM analyse la question, le contexte et la liste des tools disponibles pour décider de l'étape suivante.
2. **Action** : le LLM demande l'appel d'un tool avec des arguments précis (tool call).
3. **Observation** : le résultat du tool est ajouté au contexte et renvoyé au LLM.
La boucle s'arrête lorsque le LLM estime disposer de suffisamment d'informations pour produire la réponse finale.

## Frameworks
- No code / low code : N8N, Agent Builder.
- Haut niveau : LangChain, CrewAI, OpenAI Agents SDK, AutoGen, SmolAgents.
- Bas niveau : LangGraph.
- Écosystème Java : Spring AI, LangChain4J.

## Middlewares LangChain
Depuis LangChain 1.0, la fonction `create_agent` accepte une liste de middlewares qui s'exécutent à des points
précis de la boucle de l'agent : `before_agent`, `before_model`, `wrap_model_call`, `after_model`,
`wrap_tool_call` et `after_agent`. Ils permettent de choisir dynamiquement le modèle (dynamic model),
de construire le prompt système à l'exécution (dynamic prompt), de gérer les erreurs des tools,
d'appliquer des garde-fous (guardrails) et d'insérer un humain dans la boucle (Human In The Loop).

## Guardrails
Les garde-fous valident et filtrent le contenu aux étapes clés de l'exécution de l'agent.
Les garde-fous **déterministes** utilisent des règles (regex, mots-clés) : ils sont rapides et économiques.
Les garde-fous **basés sur un modèle** utilisent un LLM ou un classificateur pour une compréhension sémantique :
ils sont plus précis sur les cas subtils mais plus lents et plus coûteux.
Le middleware `PIIMiddleware` détecte les informations personnelles (email, carte bancaire, IP, URL, adresse MAC)
et applique une stratégie : `redact`, `mask`, `hash` ou `block`.
