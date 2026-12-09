# 📓 NoteBook AI

Upload a PDF and get:
- 📝 **Short notes** (download as Markdown)
- 🎬 **Video overview**: narrated slides joined into an MP4
- 🧠 **Quiz** with scoring and explanations
- 💬 **Chat with your PDF** with page-number sources

## Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```
3. Install packages: `pip install -r requirements.txt`
4. Get a free key at https://console.groq.com, then copy `.env.example` to `.env` and paste the key (or paste it into the app sidebar).
5. Start: `streamlit run app.py`

## Deploy free on Streamlit Community Cloud

1. Push this folder to GitHub.
2. Go to https://share.streamlit.io, click **Create app**, pick your repo, branch `main`, main file `app.py`.
3. In **Advanced settings → Secrets** add: `GROQ_API_KEY = "your_key_here"`
4. Click **Deploy**.

## Notes

- Scanned PDFs (pictures of text) are not supported.
- For long PDFs the AI reads samples spread across the whole document (notes, video, quiz). Chat searches the full text.
- The video voice uses Google Text-to-Speech and needs internet. It is English only.
- If the model name stops working, set `GROQ_MODEL` in `.env` to a current Groq model.
