import io
import os
import re
import json
import textwrap
from pathlib import Path

import streamlit as st
from groq import Groq
from pypdf import PdfReader
from docx import Document
from pptx import Presentation

APP_NAME = "AI Notebook Studio"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

st.set_page_config(page_title=APP_NAME, page_icon="📚", layout="wide")

st.markdown("""
<style>
:root { color-scheme: dark; }
.block-container { padding-top: 1.8rem; max-width: 1320px; }
[data-testid="stSidebar"] { border-right: 1px solid rgba(128,128,128,.22); }
.hero { padding: 1.5rem 1.7rem; border: 1px solid rgba(140,140,160,.25); border-radius: 18px;
        background: linear-gradient(120deg, rgba(90,80,180,.20), rgba(20,150,160,.10)); margin-bottom: 1rem; }
.hero h1 { margin: 0 0 .35rem 0; letter-spacing: -.04em; }
.small-muted { color: #9ca3af; font-size: .9rem; }
div[data-testid="stMetric"] { background: rgba(128,128,128,.07); padding: 14px; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

if "sources" not in st.session_state: st.session_state.sources = {}
if "chat" not in st.session_state: st.session_state.chat = []
if "outputs" not in st.session_state: st.session_state.outputs = {}


def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    return key or os.getenv("GROQ_API_KEY", "")


def extract_text(upload):
    name = upload.name.lower()
    raw = upload.getvalue()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(raw))
        return "\n".join(p.text for p in doc.paragraphs)
    if name.endswith(".pptx"):
        prs = Presentation(io.BytesIO(raw))
        lines = []
        for slide_no, slide in enumerate(prs.slides, 1):
            lines.append(f"SLIDE {slide_no}")
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip(): lines.append(shape.text)
        return "\n".join(lines)
    if name.endswith((".txt", ".md", ".csv")):
        return raw.decode("utf-8", errors="replace")
    raise ValueError("Unsupported file type. Upload PDF, DOCX, PPTX, TXT, MD or CSV.")


def chunk_text(text, size=8500, overlap=500):
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text: return []
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]


def get_client():
    key = get_api_key()
    if not key: return None
    return Groq(api_key=key)


def ask_groq(prompt, context="", system="You are a precise research and learning assistant. Use only the supplied source context when answering source-based questions. If the source does not contain the answer, say so clearly.", temperature=0.35):
    client = get_client()
    if client is None: raise RuntimeError("Add your Groq API key in the sidebar or Streamlit secrets first.")
    messages = [{"role": "system", "content": system}]
    if context:
        messages.append({"role": "user", "content": "SOURCE MATERIAL:\n" + context[:45000]})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model=st.session_state.get("model", DEFAULT_MODEL),
        messages=messages,
        temperature=temperature,
        max_tokens=3500,
    )
    return response.choices[0].message.content or "No response returned."


def all_source_text():
    return "\n\n".join(f"SOURCE: {name}\n{data['text']}" for name, data in st.session_state.sources.items())


def save_output(label, content):
    st.session_state.outputs[label] = content


def render_download(label, content, filename=None):
    st.download_button("⬇ Download", content, file_name=filename or (re.sub(r'[^a-zA-Z0-9_-]+', '_', label.lower()) + ".md"), mime="text/markdown", key="download_" + re.sub(r'\W+', '_', label))

with st.sidebar:
    st.markdown("# 📚 AI Notebook Studio")
    st.caption("Your personal source-grounded learning workspace")
    st.divider()
    api_key_input = st.text_input("Groq API key", type="password", placeholder="gsk_...", help="Used only for this app session. For deployment, use Streamlit Secrets.")
    if api_key_input.strip(): st.session_state.session_api_key = api_key_input.strip()
    if st.session_state.get("session_api_key"):
        # session key takes priority without writing it to disk
        os.environ["GROQ_API_KEY"] = st.session_state.session_api_key
    st.session_state.model = st.selectbox("Groq model", [DEFAULT_MODEL, "openai/gpt-oss-120b", "llama-3.1-8b-instant"], index=0)
    st.divider()
    st.markdown("**Workspace**")
    st.caption(f"{len(st.session_state.sources)} source(s) loaded")
    if st.button("Clear workspace", use_container_width=True):
        st.session_state.sources = {}; st.session_state.chat = []; st.session_state.outputs = {}; st.rerun()
    st.markdown("<div class='small-muted'>Keep your API key private. Never commit it to GitHub.</div>", unsafe_allow_html=True)

st.markdown("<div class='hero'><h1>Think deeper. Learn faster.</h1><div class='small-muted'>Turn your documents into conversations, study materials, audio and visual learning assets.</div></div>", unsafe_allow_html=True)

if not get_api_key():
    st.info("Add your Groq API key in the sidebar to enable AI generation. You can still upload and preview supported documents.")

with st.expander("＋ Add your sources", expanded=not bool(st.session_state.sources)):
    files = st.file_uploader("Upload research materials", type=["pdf", "docx", "pptx", "txt", "md", "csv"], accept_multiple_files=True)
    if files and st.button("Process uploaded sources", type="primary"):
        for f in files:
            try:
                extracted = extract_text(f)
                if not extracted.strip(): st.warning(f"No extractable text found in {f.name}.")
                else: st.session_state.sources[f.name] = {"text": extracted, "chunks": chunk_text(extracted)}
            except Exception as exc: st.error(f"{f.name}: {exc}")
        st.rerun()

if st.session_state.sources:
    cols = st.columns(4)
    cols[0].metric("Sources", len(st.session_state.sources))
    cols[1].metric("Words", f"{sum(len(x['text'].split()) for x in st.session_state.sources.values()):,}")
    cols[2].metric("Text chunks", sum(len(x['chunks']) for x in st.session_state.sources.values()))
    cols[3].metric("Generated assets", len(st.session_state.outputs))
    with st.expander("View and manage sources"):
        for source_name, source in list(st.session_state.sources.items()):
            c1, c2 = st.columns([5, 1])
            c1.write(f"📄 **{source_name}** · {len(source['text'].split()):,} words")
            if c2.button("Remove", key="remove_" + source_name):
                del st.session_state.sources[source_name]; st.rerun()
else:
    st.warning("Upload at least one source document to unlock source-based notebook tools.")

source_context = all_source_text()

pages = ["Chat with sources", "Study guide", "Audio overview", "Video overview", "Quiz", "Briefing document", "FAQ", "Mind map", "Flashcards", "Source summary"]
page = st.tabs(pages)

# 1 Chat
with page[0]:
    st.subheader("💬 Chat with your sources")
    st.caption("Ask questions grounded in the documents you've uploaded.")
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    question = st.chat_input("Ask something about your sources...", disabled=not bool(source_context))
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("assistant"):
            with st.spinner("Searching your notebook and composing an answer..."):
                try:
                    answer = ask_groq(question + "\n\nCite the source filename(s) you used. Do not invent page numbers.", source_context)
                    st.markdown(answer); st.session_state.chat.append({"role": "assistant", "content": answer})
                except Exception as exc: st.error(str(exc))

# Generic generation helper
def generator_tab(container, title, instruction, button_label="Generate"):
    with container:
        st.subheader(title)
        st.caption("Generated from the currently loaded source material.")
        extra = st.text_area("Optional instructions", placeholder="e.g. Keep it beginner-friendly, use examples, focus on exam preparation...", key="extra_" + title, height=90)
        if st.button(button_label, type="primary", key="go_" + title, disabled=not bool(source_context)):
            with st.spinner("Generating with Groq..."):
                try:
                    result = ask_groq(instruction + ("\nAdditional instructions: " + extra if extra else ""), source_context)
                    save_output(title, result)
                except Exception as exc: st.error(str(exc))
        if title in st.session_state.outputs:
            st.markdown(st.session_state.outputs[title])
            render_download(title, st.session_state.outputs[title])

# 2 Study guide
generator_tab(page[1], "📘 Study guide", "Create a comprehensive study guide using only the sources. Include: title, learning objectives, key terms with definitions, topic-by-topic explanations in simple language, worked examples where possible, common misconceptions, exam-important points, and a concise revision summary. Do not invent facts absent from the sources.")

# 3 Audio overview
with page[2]:
    st.subheader("🎧 Audio overview")
    st.caption("Create a two-host conversational podcast script, then optionally synthesize an MP3.")
    if st.button("Generate audio conversation script", type="primary", disabled=not bool(source_context)):
        with st.spinner("Writing the audio overview..."):
            try: save_output("Audio overview", ask_groq("Write a natural, engaging two-host audio overview of the source. Host A is the explainer; Host B asks thoughtful questions. Include an opening, discussion, examples, transitions and closing. Keep claims faithful to the source. Label every speaker.", source_context))
            except Exception as exc: st.error(str(exc))
    if "Audio overview" in st.session_state.outputs:
        script = st.session_state.outputs["Audio overview"]
        st.markdown(script); render_download("Audio overview", script, "audio_overview_script.md")
        if st.button("Create MP3 narration", key="make_mp3"):
            try:
                from gtts import gTTS
                plain = re.sub(r"\*\*|#+|`", "", script)
                audio = io.BytesIO(); gTTS(plain, lang="en", slow=False).write_to_fp(audio)
                st.audio(audio.getvalue(), format="audio/mp3")
                st.download_button("Download MP3", audio.getvalue(), "audio_overview.mp3", "audio/mpeg")
                st.caption("This is single-voice text-to-speech, not a multi-speaker studio recording.")
            except Exception as exc: st.error(f"Audio generation failed. Check internet access and gTTS availability: {exc}")

# 4 Video overview
with page[3]:
    st.info("This MVP creates a production-ready narrated video plan and storyboard. It does not render a finished video file; that requires a separate video-generation or editing service.")
generator_tab(page[3], "🎬 Video overview", "Create a cinematic educational video overview package based on the source. Include: compelling title, 30-second hook, full narration, scene-by-scene storyboard with timestamps, on-screen text, visual/B-roll directions, transitions, music and sound design notes, and closing. Make it suitable for a 3–5 minute explainer. Never depict unsupported facts as real.", "Generate video plan")

# 5 Quiz
with page[4]:
    st.subheader("🧠 Quiz generator")
    qcount = st.slider("Number of questions", 5, 20, 10)
    difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
    if st.button("Generate quiz", type="primary", disabled=not bool(source_context)):
        with st.spinner("Building your quiz..."):
            try:
                result = ask_groq(f"Create exactly {qcount} {difficulty.lower()} multiple-choice questions based only on the sources. For each question provide four options A-D, mark the correct answer, and explain why it is correct. Avoid duplicate questions. Put the answer key after all questions.", source_context)
                save_output("Quiz", result)
            except Exception as exc: st.error(str(exc))
    if "Quiz" in st.session_state.outputs:
        st.markdown(st.session_state.outputs["Quiz"]); render_download("Quiz", st.session_state.outputs["Quiz"], "quiz.md")

# 6 Briefing
generator_tab(page[5], "📝 Briefing document", "Prepare an executive briefing document from the source. Include executive summary, context, key findings, supporting evidence, implications, risks or limitations, open questions, and recommended next steps. Clearly separate source facts from analysis.")

# 7 FAQ
generator_tab(page[6], "❓ Frequently asked questions", "Generate 12 useful FAQs with concise, accurate answers grounded in the source. Cover foundational concepts, practical implications, confusing points and likely follow-up questions. If an answer is not supported by the source, say so.")

# 8 Mind map
generator_tab(page[7], "🗺️ Mind map", "Create a hierarchical mind map from the source. Output (1) a clear central topic, (2) 5–8 main branches with concise sub-branches, and (3) a Mermaid mindmap code block. Keep the hierarchy readable and source-grounded.")

# 9 Flashcards
generator_tab(page[8], "🃏 Flashcards", "Create 20 study flashcards from the source. Format each as **Q:** followed by **A:**. Keep answers concise, test one concept per card, and avoid duplicates.")

# 10 Summary
generator_tab(page[9], "📄 Source summary", "Summarize the uploaded sources in a structured way. Include a short overview, main themes, key facts, important terminology, and limitations or missing information. Mention source filenames where relevant.")

st.divider()
st.caption("AI Notebook Studio · MVP · Answers can contain model errors. Verify important information against your original sources.")
