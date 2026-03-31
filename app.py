"""Streamlit Chat UI for the NextLeap Chatbot."""

import streamlit as st
from chatbot import NextLeapChatbot

st.set_page_config(
    page_title="NextLeap Chatbot",
    page_icon="🎓",
    layout="centered",
)

st.title("NextLeap Chatbot")
st.caption("Ask anything about NextLeap — courses, fees, curriculum, placements, and more.")


@st.cache_resource
def load_chatbot():
    return NextLeapChatbot()


try:
    bot = load_chatbot()
except FileNotFoundError:
    st.error(
        "Scraped data not found. Run `python scraper.py` first to scrape the website."
    )
    st.stop()

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hi! I'm the NextLeap assistant. I can answer questions about "
                "NextLeap's courses, fees, curriculum, placements, interview "
                "preparation resources, and more. What would you like to know?"
            ),
        }
    ]

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User input
if prompt := st.chat_input("Ask about NextLeap..."):
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate answer
    with st.chat_message("assistant"):
        with st.spinner("Searching..."):
            response = bot.answer(prompt)
        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
