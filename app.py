"""NoteBook AI - turn any PDF into notes, a video overview, a quiz and a chat."""
import os

import streamlit as st
from dotenv import load_dotenv

from modules import ai, pdf_reader, video

load_dotenv()
st.set_page_config(page_title="NoteBook AI", page_icon="📓", layout="wide")

st.markdown("""
<style>
.hero{background:linear-gradient(120deg,#6C5CE7,#0984E3);padding:26px 30px;border-radius:20px;
      color:white;margin-bottom:18px}
.hero h1{margin:0;font-size:2.1rem;color:white}
.hero p{margin:6px 0 0;font-size:1.05rem;color:#eef3ff}
.stTabs [data-baseweb="tab"]{font-weight:700;font-size:1rem}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:700}
</style>
""", unsafe_allow_html=True)


def default_key():
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY", "")
        except Exception:
            key = ""
    return key


for name, value in {"doc": None, "sig": None, "notes": "", "video": None,
                    "quiz": [], "quiz_id": 0, "chat": []}.items():
    st.session_state.setdefault(name, value)

st.markdown('<div class="hero"><h1>📓 NoteBook AI</h1>'
            '<p>Upload a PDF and get short notes, a video overview, a quiz, and a chat that answers from your document.</p></div>',
            unsafe_allow_html=True)

# ---------- sidebar ----------
with st.sidebar:
    st.header("🔑 Groq API key")
    api_key = st.text_input("Groq API key", value=default_key(), type="password",
                            help="Get a free key at console.groq.com")
    st.header("📄 Your PDF")
    upload = st.file_uploader("Upload a PDF", type=["pdf"])

if upload is not None:
    signature = (upload.name, upload.size)
    if st.session_state.sig != signature:
        try:
            pages = pdf_reader.extract_pages(upload)
        except Exception as error:
            st.sidebar.error(f"Could not read this PDF: {error}")
            pages = []
        st.session_state.update(sig=signature, notes="", video=None, quiz=[], chat=[], doc=None)
        if pages:
            text = pdf_reader.full_text(pages)
            st.session_state.doc = {"name": upload.name, "pages": len(pages), "text": text,
                                    "source": pdf_reader.condense(text),
                                    "chunks": pdf_reader.make_chunks(pages)}
        else:
            st.sidebar.warning("No readable text found. Scanned PDFs (images only) are not supported.")

doc = st.session_state.doc
if not doc:
    st.info("👈 Upload a PDF in the sidebar to begin.")
    st.stop()

st.sidebar.success(f"Loaded **{doc['name']}** ({doc['pages']} pages with text)")
if len(doc["text"]) > 12000:
    st.sidebar.caption("Long document: the AI reads samples from across the whole PDF for notes, video and quiz. Chat searches all of it.")


def need_key():
    if not api_key:
        st.warning("Enter your Groq API key in the sidebar first.")
        return True
    return False


tab_notes, tab_video, tab_quiz, tab_chat = st.tabs(
    ["📝 Short Notes", "🎬 Video Overview", "🧠 Quiz", "💬 Chat with PDF"])

# ---------- short notes ----------
with tab_notes:
    length = st.selectbox("Notes length", ["very short (about 5 bullets)", "short", "detailed revision"])
    if st.button("Make notes", type="primary") and not need_key():
        with st.spinner("Writing your notes..."):
            try:
                client = ai.get_client(api_key)
                st.session_state.notes = ai.short_notes(client, doc["source"], length)
            except Exception as error:
                st.error(f"Could not make notes: {error}")
    if st.session_state.notes:
        st.markdown(st.session_state.notes)
        st.download_button("⬇️ Download notes", st.session_state.notes, file_name="notes.md")

# ---------- video overview ----------
with tab_video:
    st.caption("Creates narrated slides and joins them into a video.")
    count = st.slider("Number of slides", 4, 8, 5)
    if st.button("Create video overview", type="primary") and not need_key():
        result = {"script": None, "pngs": [], "audios": [], "mp4": None, "error": ""}
        bar = st.progress(0.0, text="Writing the script...")
        try:
            client = ai.get_client(api_key)
            script = ai.make_video_script(client, doc["source"], count)
            result["script"] = script
            total = len(script["slides"])
            for i, slide in enumerate(script["slides"], start=1):
                bar.progress(i / (total + 1), text=f"Making slide {i} of {total}...")
                result["pngs"].append(video.render_slide(slide["title"], slide["bullets"], i, total))
                result["audios"].append(video.make_audio(slide["narration"]))
            bar.progress(0.95, text="Joining everything into a video...")
            try:
                result["mp4"] = video.build_video(result["pngs"], result["audios"])
            except Exception as error:
                result["error"] = f"Video file could not be built ({error}). Showing slides with audio instead."
            bar.progress(1.0, text="Done!")
        except Exception as error:
            bar.empty()
            st.error(f"Could not create the overview: {error}")
            result["script"] = None
        st.session_state.video = result
    result = st.session_state.video
    if result and result["script"]:
        st.subheader(result["script"]["title"])
        if result["mp4"]:
            st.video(result["mp4"])
            st.download_button("⬇️ Download video", result["mp4"], file_name="overview.mp4", mime="video/mp4")
        else:
            if result["error"]:
                st.warning(result["error"])
            for png, mp3 in zip(result["pngs"], result["audios"]):
                st.image(png)
                st.audio(mp3, format="audio/mp3")
        with st.expander("Read the narration"):
            for i, slide in enumerate(result["script"]["slides"], start=1):
                st.markdown(f"**{i}. {slide['title']}**: {slide['narration']}")

# ---------- quiz ----------
with tab_quiz:
    col1, col2 = st.columns(2)
    questions = col1.slider("Number of questions", 3, 10, 5)
    level = col2.selectbox("Difficulty", ["easy", "medium", "hard"], index=1)
    if st.button("Generate quiz", type="primary") and not need_key():
        with st.spinner("Writing questions..."):
            try:
                client = ai.get_client(api_key)
                st.session_state.quiz = ai.make_quiz(client, doc["source"], questions, level)
                st.session_state.quiz_id += 1
            except Exception as error:
                st.error(f"Could not make the quiz: {error}")
    quiz = st.session_state.quiz
    if quiz:
        with st.form(f"quiz_form_{st.session_state.quiz_id}"):
            picks = []
            for i, q in enumerate(quiz):
                st.markdown(f"**Q{i + 1}. {q['question']}**")
                picks.append(st.radio("Choose one", q["options"], index=None,
                                      key=f"q{st.session_state.quiz_id}_{i}",
                                      label_visibility="collapsed"))
            submitted = st.form_submit_button("Submit answers")
        if submitted:
            score = 0
            for i, (q, pick) in enumerate(zip(quiz, picks), start=1):
                right = q["options"][q["answer_index"]]
                if pick == right:
                    score += 1
                    st.success(f"Q{i}: Correct! {q['explanation']}")
                else:
                    st.error(f"Q{i}: Answer is **{right}**. {q['explanation']}")
            st.subheader(f"🏆 Score: {score} / {len(quiz)}")
            if score == len(quiz):
                st.balloons()

# ---------- chat with pdf ----------
with tab_chat:
    st.caption("Ask anything about your PDF. Answers come only from the document and show page numbers.")
    for message in st.session_state.chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Ask a question about your PDF")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            if not api_key:
                reply = "Please enter your Groq API key in the sidebar first."
            else:
                try:
                    passages = pdf_reader.search(doc["chunks"], question, k=4)
                    reply = ai.answer_question(ai.get_client(api_key), question, passages)
                except Exception as error:
                    reply = f"Sorry, something went wrong: {error}"
            st.markdown(reply)
        st.session_state.chat.append({"role": "assistant", "content": reply})
