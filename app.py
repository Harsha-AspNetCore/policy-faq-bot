import streamlit as st

from answering import make_reader, reply_to
from indexing import DOCS_FOLDER, index_file, open_store


def show_message(message: dict) -> None:
    """Shows one chat message, with its sources in an expander."""
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message["sources"]:
            with st.expander("Sources"):
                for source in message["sources"]:
                    st.write(source)


st.set_page_config(page_title="Riverbend Policy FAQ", page_icon=":material/policy:")
st.title("Riverbend Policy FAQ")
st.caption(
    "Ask about Riverbend's policies, and see the handbook page behind every answer."
)
store = open_store()
reader = make_reader()

with st.sidebar:
    st.header("Handbook")
    if st.button("Rebuild index"):
        store.reset_collection()
        for path in sorted(DOCS_FOLDER.glob("*.pdf")):
            index_file(store, path)
        st.success("The index was rebuilt.")
    for path in sorted(DOCS_FOLDER.glob("*.pdf")):
        st.write(path.name)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    show_message(message)

question = st.chat_input("Ask about a Riverbend policy")
if question:
    user_message = {"role": "user", "content": question, "sources": []}
    st.session_state.messages.append(user_message)
    show_message(user_message)
    with st.spinner("Searching the handbook..."):
        text, citations = reply_to(question, store, reader)
    reply = {"role": "assistant", "content": text, "sources": citations}
    st.session_state.messages.append(reply)
    show_message(reply)
