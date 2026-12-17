"""HR/IT assistant page. Type a question or press the microphone.

Voice is only an input and output format:
    speech -> transcribe() -> CompanyAgent.answer() -> synthesize() -> speech
Typed questions call the same CompanyAgent.answer(), with the same guardrails.
"""
import streamlit as st

from agent.graph import CompanyAgent
from voice.speech_to_text import TranscriptionError, transcribe
from voice.text_to_speech import synthesize

st.title("🧑‍💼 HR/IT Assistant")
st.caption("Type a question, or click the microphone and ask out loud.")


@st.cache_resource(show_spinner=False)
def get_agent():
    return CompanyAgent()


def show(message, autoplay=False):
    with st.chat_message(message["role"]):
        if message.get("voice"):
            st.caption("🎤 Transcribed from voice")
        if message.get("tool_call"):
            st.caption("MCP tool called")
            st.code(message["tool_call"], language="python")
        st.markdown(message["text"])
        for c in message.get("citations", []):
            page = f" · page {c['page']}" if c.get("page") else ""
            st.info(f"**Source:** {c['document']}{page}  \n**Section:** {c['section']}")
        if message.get("audio"):
            st.audio(message["audio"], format=message["mime"], autoplay=autoplay)


messages = st.session_state.setdefault("hr_messages", [])

with st.sidebar:
    speak_typed = st.toggle("Also speak answers to typed questions")
    if st.button("Clear chat", use_container_width=True):
        messages.clear()
        st.session_state.pop("hr_pending", None)

autoplay_last = st.session_state.pop("hr_autoplay", False)
for i, m in enumerate(messages):
    show(m, autoplay=autoplay_last and i == len(messages) - 1)


def choose(reply):
    st.session_state.hr_button = reply


buttons = st.empty()
if st.session_state.get("hr_pending"):
    with buttons.container():
        left, right = st.columns(2)
        left.button("✅ Create ticket", on_click=choose, args=("yes",), use_container_width=True)
        right.button("❌ Cancel", on_click=choose, args=("no",), use_container_width=True)

submitted = st.chat_input("Ask an HR or IT question...", accept_audio=True)
clicked = st.session_state.pop("hr_button", None)
if submitted or clicked:
    buttons.empty()
    question, spoken = clicked or (submitted.text or "").strip(), False
    if submitted and submitted.audio is not None:
        with st.spinner("Listening..."):
            try:
                question, spoken = transcribe(submitted.audio.getvalue()), True
            except TranscriptionError as error:
                st.error(str(error))
                st.stop()
    if not question:
        st.stop()

    messages.append({"role": "user", "text": question, "voice": spoken})
    show(messages[-1])

    # One pipeline for text and voice: guardrails -> RAG or MCP -> output guardrails.
    with st.spinner("Thinking..."):
        try:
            state = get_agent().answer(question, pending=st.session_state.pop("hr_pending", None))
            st.session_state.hr_pending = state.pending
            reply = {"role": "assistant", "text": state.answer,
                     "citations": state.citations, "tool_call": state.tool_call}
        except Exception as error:
            reply = {"role": "assistant", "text": f"Something went wrong: {error}"}

    if spoken or speak_typed:
        with st.spinner("Preparing the spoken answer..."):
            try:
                reply["audio"], reply["mime"] = synthesize(reply["text"])
            except Exception as error:
                st.warning(f"Couldn't create audio: {error}")
    messages.append(reply)
    if st.session_state.get("hr_pending"):
        st.session_state.hr_autoplay = True
        st.rerun()   # redraw with the Create / Cancel buttons
    show(reply, autoplay=True)
