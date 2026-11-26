"""
Interface web Streamlit pour le chatbot Agentic RAG (LangGraph).

    streamlit run app_streamlit.py
"""
import uuid

import streamlit as st
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

st.set_page_config(page_title="Agentic RAG - LangGraph", page_icon="🤖")


@st.cache_resource(show_spinner="Indexation de la base de connaissances...")
def get_graph():
    from rag_graph import build_graph  # import ici : l'indexation n'est faite qu'une fois
    return build_graph(checkpointer=InMemorySaver())


graph = get_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.history = []  # [(role, contenu, étapes)]

with st.sidebar:
    st.header("⚙️ Session")
    st.caption(f"thread_id : `{st.session_state.thread_id[:8]}`")
    if st.button("🗑️ Nouvelle conversation"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.history = []
        st.rerun()
    st.markdown("---")
    st.markdown("**Graphe**")
    try:
        st.image(graph.get_graph().draw_mermaid_png())
    except Exception:  # le rendu PNG passe par mermaid.ink (nécessite internet)
        st.code(graph.get_graph().draw_mermaid(), language="mermaid")

st.title("🤖 Chatbot Agentic RAG")
st.caption("LangGraph : décision → recherche → évaluation de pertinence → reformulation → réponse sourcée")

for role, content, steps in st.session_state.history:
    with st.chat_message(role):
        st.markdown(content)
        if steps:
            with st.expander("Étapes du graphe"):
                st.markdown(steps)

if question := st.chat_input("Posez votre question sur LangChain, LangGraph ou MCP..."):
    st.session_state.history.append(("user", question, ""))
    with st.chat_message("user"):
        st.markdown(question)

    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    steps = []
    with st.chat_message("assistant"):
        status = st.status("L'agent réfléchit...", expanded=False)
        for update in graph.stream({"messages": [HumanMessage(question)], "rewrites": 0},
                                   config, stream_mode="updates"):
            for node, data in update.items():
                msg = (data or {}).get("messages", [None])[-1]
                if isinstance(msg, AIMessage) and msg.tool_calls:
                    line = f"🔎 **{node}** → recherche : `{msg.tool_calls[0]['args'].get('query')}`"
                elif isinstance(msg, ToolMessage):
                    line = f"📄 **{node}** → {msg.content.count('[source:')} extraits récupérés"
                elif node == "rewrite_question":
                    line = f"✏️ **{node}** → « {msg.content} »"
                else:
                    line = f"✅ **{node}**"
                steps.append(line)
                status.write(line)
        status.update(label="Terminé", state="complete")
        answer = graph.get_state(config).values["messages"][-1].content
        st.markdown(answer)

    st.session_state.history.append(("assistant", answer, "\n\n".join(steps)))
