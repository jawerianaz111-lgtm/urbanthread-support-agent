import uuid

import streamlit as st
from langgraph.types import Command

st.set_page_config(page_title="UrbanThread Support", page_icon="🛍️")


@st.cache_resource
def get_graph():
    from graph import graph
    return graph


graph = get_graph()


def new_chat():
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.pending = None


if "thread_id" not in st.session_state:
    new_chat()

config = {"configurable": {"thread_id": st.session_state.thread_id}}


def handle(out):
    if "__interrupt__" in out:
        st.session_state.pending = out["__interrupt__"][0].value
        st.session_state.messages.append(
            ("assistant", "This request needs a manager's approval. Please wait a moment...")
        )
    else:
        st.session_state.pending = None
        st.session_state.messages.append(("assistant", out["reply"]))


def resume(answer):
    out = graph.invoke(Command(resume=answer), config)
    handle(out)
    st.rerun()


# ---------- Side panel: manager ----------
with st.sidebar:
    st.header("Manager panel")
    if st.session_state.pending:
        st.warning(st.session_state.pending)
        col1, col2 = st.columns(2)
        if col1.button("Approve"):
            resume("yes")
        if col2.button("Reject"):
            resume("no")
    else:
        st.write("No pending approvals.")
    st.divider()
    if st.button("New chat"):
        new_chat()
        st.rerun()
    st.caption("Demo orders: 1234 (ali@example.com), 1236 (omar@example.com), 1237 (hina@example.com)")

# ---------- Main: chat ----------
st.title("UrbanThread Support")

for role, text in st.session_state.messages:
    with st.chat_message(role):
        st.write(text)

prompt = st.chat_input(
    "Type your message", disabled=st.session_state.pending is not None
)
if prompt:
    st.session_state.messages.append(("user", prompt))
    out = graph.invoke({"message": prompt}, config)
    handle(out)
    st.rerun()