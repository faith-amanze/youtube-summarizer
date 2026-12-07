import os
import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(page_title="YouTube Summarizer", page_icon="🎬")
st.title("🎬 YouTube Video Summarizer")

with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Enter your Groq API key",
        value=os.environ.get("GROQ_API_KEY", ""),
        type="password",
    )

def get_video_id(url: str):
    match = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None

yt_url = st.text_input("YouTube link (optional if pasting transcript)")
pasted_transcript = st.text_area("Or paste transcript here", height=160)

if st.button("Summarize"):
    if not api_key:
        st.error("Please enter a Groq API key in Configuration.")
        st.stop()

    transcript_text = pasted_transcript.strip()
    if not transcript_text and yt_url.strip():
        vid = get_video_id(yt_url.strip())
        if vid:
            try:
                chunks = YouTubeTranscriptApi.get_transcript(vid)
                transcript_text = " ".join(item["text"] for item in chunks)
            except Exception as e:
                st.error(f"Could not fetch captions automatically ({e}). Please paste the transcript below instead.")
                st.stop()
        else:
            st.error("Could not read a valid YouTube video ID from that link.")
            st.stop()

    if not transcript_text:
        st.warning("Provide a YouTube link or paste a transcript first.")
        st.stop()

    st.session_state["transcript"] = transcript_text
    st.session_state["messages"] = []

    client = Groq(api_key=api_key)
    prompt = f"""Summarize this transcript cleanly using these exact headings:
## Overview
## Key Points
## Conclusion

Transcript:
{transcript_text[:12000]}"""

    resp = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
    )
    st.session_state["summary"] = resp.choices[0].message.content

if "summary" in st.session_state:
    st.markdown(st.session_state["summary"])
    st.divider()
    st.subheader("Ask Follow-Up Questions")

    for msg in st.session_state.get("messages", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask a question about this video...")
    if question:
        st.session_state["messages"].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        client = Groq(api_key=api_key)
        qa_prompt = f"""Answer using only this transcript if possible:
{st.session_state["transcript"][:12000]}

Question: {question}"""
        reply = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": qa_prompt}],
        ).choices[0].message.content

        st.session_state["messages"].append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)
