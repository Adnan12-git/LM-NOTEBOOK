# AI Notebook Studio

A Streamlit learning workspace inspired by NotebookLM. Upload documents and use Groq-powered tools to create study guides, quizzes, FAQs, briefings, flashcards, mind maps, audio scripts and video storyboards.

## Features

- Upload PDF, DOCX, PPTX, TXT, Markdown and CSV files
- Chat with uploaded sources
- Study guide, quiz, briefing document, FAQ, mind map, flashcards and summaries
- Two-host audio overview script with optional single-voice MP3 text-to-speech
- Video overview narration and storyboard package

> Important: the video overview currently generates a storyboard and production script, not a finished video. The audio MP3 uses single-voice gTTS and requires internet access.

## 1. Requirements

- Python 3.10+
- A Groq API key: https://console.groq.com/keys

## 2. Run locally on Windows

Open Command Prompt in this project folder and run:

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` and add:

```toml
GROQ_API_KEY = "paste_your_groq_api_key_here"
```

Then start the app:

```bat
streamlit run app.py
```

You can alternatively paste the API key into the sidebar while the app is running. Do not share screenshots containing your key.

## 3. Push to GitHub using the website UI

1. Sign in at https://github.com and create a new repository, for example `ai-notebook-studio`.
2. Keep the repository empty initially (do not add a README if you are uploading this folder's README).
3. Open the repository and choose **Add file → Upload files**.
4. Upload `app.py`, `requirements.txt`, `README.md`, `.gitignore`, and the `.streamlit` folder containing `config.toml`.
5. Do **not** upload `.streamlit/secrets.toml`, your `.venv` folder, or any API key.
6. Enter a commit message such as `Add AI Notebook Studio MVP` and click **Commit changes**.

## 4. Deploy on Streamlit Community Cloud

1. Visit https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** and select your repository, branch `main`, and file `app.py`.
3. Open **Advanced settings → Secrets** and paste:

```toml
GROQ_API_KEY = "your_real_groq_api_key"
```

4. Select a supported Python version (3.11 or 3.12) and deploy.
5. If deployment fails, inspect the app logs and confirm `requirements.txt` is in the repository root.

## 5. Security

- Never commit API keys, `.streamlit/secrets.toml`, `.env`, or private documents to GitHub.
- Uploaded document text is sent to Groq when you request AI generation. Do not upload confidential material unless you are comfortable sending it to the API provider.
- The current MVP stores uploaded source text in Streamlit session state; it is not a permanent cloud library.

## Current MVP limitations

- Source-grounded retrieval uses a bounded text context rather than a persistent vector database. Very large document collections may be truncated for individual requests.
- PDF extraction works for text-based PDFs; scanned PDFs require OCR, which is not included.
- Audio is single-voice TTS; the conversational two-host script is not converted into distinct speakers.
- Video overview creates a storyboard and script only; it does not generate video footage.
- Quiz output is generated as a document with an answer key, not yet an interactive scored exam.

## Run basic checks

```bat
py -m py_compile app.py
```
