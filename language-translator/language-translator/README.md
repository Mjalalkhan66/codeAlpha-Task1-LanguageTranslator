# Polyglot: AI Language Translator

A Streamlit web app that translates text between 20+ languages using the free **MyMemory Translation API** (no API key and no credit card needed). It detects the source language automatically, reads translations aloud, keeps a session history and lets you copy or download results.

## Features

- 22 languages including English, Urdu, Arabic, Hindi, French, Spanish, German, Chinese and Japanese
- Automatic source-language detection and a swap button
- Real API translation only (no simulated output); friendly errors for empty input, daily limit reached and network problems
- Long text is split automatically, because MyMemory accepts about 500 bytes per request
- Copy to clipboard, text-to-speech (gTTS) and download as `.txt`
- Recent translation history (stored in Streamlit session state) with a clear button
- Right-to-left text (Urdu, Arabic, Persian) displays correctly

## Project structure

```
language-translator/
├── app.py            # Streamlit interface and app flow
├── translator.py     # API integration, language list, text-to-speech
├── requirements.txt  # Dependencies
├── .env.example      # Example key configuration
├── .gitignore
├── README.md
└── .streamlit/
    └── config.toml   # Theme colours
```

## 1. API key: none needed

MyMemory is free and works without signing up. Anonymous use allows about **5,000 characters per day**. To raise that to about **50,000 characters per day**, add any real email address (no password, no card):

```
MYMEMORY_EMAIL=you@example.com
```

Limits are set by MyMemory and can change, so see https://mymemory.translated.net/doc/spec.php for current details.

## 2. Install and run locally

```bash
# 1. Go to the project folder
cd language-translator

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) raise the daily limit
cp .env.example .env            # Windows: copy .env.example .env
# open .env and put your email after MYMEMORY_EMAIL=

# 5. Run
streamlit run app.py
```

The app opens at http://localhost:8501.

Alternatively, create `.streamlit/secrets.toml` (already git-ignored) instead of `.env`:

```toml
MYMEMORY_EMAIL = "you@example.com"
```

## 3. Deploy on Streamlit Community Cloud

1. Push the project to a **GitHub** repository. Confirm `.env` and `secrets.toml` are **not** committed (`.gitignore` already excludes them).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **Create app**, choose your repository and branch, and set the main file to `app.py`.
4. (Optional) Open **Advanced settings > Secrets** and paste `MYMEMORY_EMAIL = "you@example.com"` to raise the daily limit.
5. Click **Deploy**. You get a public `*.streamlit.app` link to share.

## Troubleshooting

| Message | Fix |
|---|---|
| Daily free limit reached | Wait until tomorrow, or set `MYMEMORY_EMAIL` for a higher limit |
| Could not reach the translation service | Check your internet connection |
| Language pair is not supported | Choose a different language |
| Audio is not available | gTTS does not support that language (for example Persian or Pashto) |

## Notes

- **Pyperclip** is not used. It copies on the machine running Python, which is the server once deployed. The copy button runs in the browser instead, so it works for every visitor.
- History is stored per browser session and is lost when the page is refreshed or closed.
- Free machine translation can be less accurate than paid services, especially for long or technical text. The code in `translator.py` is the only place to change if you later switch to another provider.
