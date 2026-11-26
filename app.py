import streamlit as st

import agent_core

st.set_page_config(page_title="Study Plan Helper", page_icon="📚")
st.title("📚 Study Plan Helper")
st.caption(
    "Explore a fictional study-task list and draft plans. Bring your own Gemini key; "
    "the app does not write it to a file."
)
st.info(
    "Sample data only: check deadlines and estimates yourself. Drafts are suggestions, "
    "not changes to a calendar."
)

api_key = st.sidebar.text_input(
    "Your Gemini API key",
    type="password",
    help="Get a key from Google AI Studio. It is used only for this Streamlit session.",
)
if st.sidebar.button("Clear chat"):
    st.session_state.pop("chat", None)
    st.session_state.pop("history", None)

if not api_key:
    st.info("Paste your Gemini API key in the sidebar to start.")
    st.stop()

if "chat" not in st.session_state:
    st.session_state.chat = []
    st.session_state.history = []
if st.session_state.get("graph_key") != api_key:
    st.session_state.graph = agent_core.build_graph(agent_core.make_llm(api_key))
    st.session_state.graph_key = api_key

for role, text, steps, stopped in st.session_state.chat:
    with st.chat_message(role):
        st.write(text)
        if steps:
            with st.expander(f"Agent steps ({len(steps)} tool calls)"):
                for number, step in enumerate(steps, 1):
                    st.markdown(f"**{number}. {step['tool']}** with `{step['args']}`")
                    st.caption(f"Result: {str(step['result'])[:300]}")
        if stopped:
            st.warning("The step limit stopped this run.")

question = st.chat_input("Ask about the sample study tasks")
if question:
    st.session_state.chat.append(("user", question, None, False))
    try:
        answer, steps, stopped, st.session_state.history = agent_core.run_agent(
            st.session_state.graph,
            st.session_state.history,
            question,
        )
    except Exception as error:
        answer = (
            f"The request failed ({type(error).__name__}). Check your key or try again; "
            "no task data was changed."
        )
        steps, stopped = [], False
    st.session_state.chat.append(("assistant", answer, steps, stopped))
    st.rerun()
