# LangGraph

## Pourquoi LangGraph ?
LangChain est idéal pour prototyper rapidement et chaîner prompts, outils et retrievers.
Il montre ses limites pour des agents complexes avec un état persistant, des boucles, des branches,
des reprises (retries) et de l'intervention humaine. LangGraph est un framework d'orchestration de bas niveau
qui modélise un système d'agents comme un **graphe d'états et de transitions**.

## Concepts de base
- **State** : structure de données partagée (TypedDict, Pydantic ou dataclass) qui représente l'instantané courant de l'application.
- **Reducers** : fonctions qui contrôlent la façon dont les mises à jour sont appliquées à l'état. Par défaut une mise à jour remplace la valeur ; le reducer `add_messages` ajoute les nouveaux messages à la liste existante.
- **Nodes** : fonctions Python qui reçoivent l'état, effectuent un traitement (appel LLM, tool, logique métier) et renvoient une mise à jour partielle de l'état.
- **Edges** : transitions entre nœuds. Une arête normale est fixe ; une arête conditionnelle (`add_conditional_edges`) appelle une fonction de routage qui choisit le nœud suivant.
- **START / END** : nœuds virtuels de début et de fin du graphe.
- **Super-step** : les nœuds d'une même itération peuvent s'exécuter en parallèle.

## Exécutions durables
LangGraph permet de sauvegarder l'état exact à chaque étape grâce à un **checkpointer**
(`InMemorySaver`, `SqliteSaver`, `PostgresSaver`). On peut ainsi reprendre après un crash, garder la mémoire
d'une conversation par `thread_id`, et interrompre le graphe avec `interrupt()` pour demander une validation
humaine, puis reprendre avec `Command(resume=...)`.

## LangGraph Studio
LangGraph Studio est un IDE visuel pour tester et déboguer un graphe. On décrit le graphe dans un fichier
`langgraph.json` puis on lance `langgraph dev`. Studio affiche les nœuds, les transitions, l'état à chaque étape
et permet de rejouer une exécution depuis n'importe quel checkpoint.

## Systèmes multi-agents
Dans un système multi-agents (MAS), un nœud **superviseur** (orchestrateur) analyse la demande et route vers
l'agent spécialisé le plus adapté. Après son traitement, l'agent rend la main au superviseur qui décide
de continuer ou de terminer.
