"""
app.py
======
Streamlit interface for Polyglot, the AI Language Translator.

Run with:  python -m streamlit run app.py

Translation, language data and text-to-speech live in translator.py.
This file only deals with layout, styling, session state and user actions.
"""

import html
import json
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

from translator import (
    AUTO_DETECT,
    EMAIL_NAME,
    LANGUAGES,
    MAX_CHARS,
    TranslationError,
    get_email,
    get_language_name,
    text_to_speech,
    translate_text,
)

MAX_HISTORY = 10
LANGUAGE_NAMES = list(LANGUAGES.keys())

st.set_page_config(page_title="Polyglot | World Language Hub", page_icon="🌍", layout="wide")

# --------------------------------------------------------------------------- #
# Cultural data: native name, a greeting in that language, and where it is spoken
# --------------------------------------------------------------------------- #
INFO = {
    "English": ("English", "Hello", "Worldwide"),
    "Urdu": ("اردو", "السلام علیکم", "South Asia"),
    "Arabic": ("العربية", "مرحبا", "Middle East & North Africa"),
    "Hindi": ("हिन्दी", "नमस्ते", "South Asia"),
    "French": ("Français", "Bonjour", "Europe & Africa"),
    "Spanish": ("Español", "Hola", "Europe & the Americas"),
    "German": ("Deutsch", "Hallo", "Central Europe"),
    "Chinese (Simplified)": ("中文", "你好", "East Asia"),
    "Japanese": ("日本語", "こんにちは", "East Asia"),
    "Korean": ("한국어", "안녕하세요", "East Asia"),
    "Portuguese": ("Português", "Olá", "Europe, Americas & Africa"),
    "Russian": ("Русский", "Привет", "Eurasia"),
    "Italian": ("Italiano", "Ciao", "Southern Europe"),
    "Turkish": ("Türkçe", "Merhaba", "Anatolia & Europe"),
    "Persian": ("فارسی", "سلام", "Iran, Afghanistan & Tajikistan"),
    "Pashto": ("پښتو", "سلام", "Afghanistan & Pakistan"),
    "Punjabi": ("ਪੰਜਾਬੀ", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "South Asia"),
    "Bengali": ("বাংলা", "নমস্কার", "South Asia"),
    "Dutch": ("Nederlands", "Hallo", "Western Europe"),
    "Indonesian": ("Bahasa Indonesia", "Halo", "Southeast Asia"),
    "Thai": ("ไทย", "สวัสดี", "Southeast Asia"),
    "Vietnamese": ("Tiếng Việt", "Xin chào", "Southeast Asia"),
}


def lang_label(name: str) -> str:
    """Selectbox label: native name first, English name second."""
    if name == AUTO_DETECT:
        return "✨  Auto-detect"
    return f"{INFO[name][0]}   ·   {name}"


# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;700&family=Manrope:wght@400;500;600;700;800&family=Noto+Naskh+Arabic:wght@400;600&family=Noto+Sans+Devanagari:wght@400;600&display=swap');

:root {
    --ink: #17163A; --muted: #6A688F; --line: #E4E1F7; --soft: #F3F1FF;
    --blue: #3B5BDB; --violet: #6D4AE0; --night: #14123A;
    --script: 'Manrope', 'Noto Naskh Arabic', 'Noto Sans Devanagari', 'Segoe UI', sans-serif;
}
.stApp, .stMarkdown, button, textarea, input, label { font-family: 'Manrope', sans-serif; }
.stApp { background: linear-gradient(180deg, #F1EFFF 0%, #FAF9FF 35%, #FFFFFF 100%); color: var(--ink); }
.block-container { max-width: 1160px; padding-top: 1.2rem; padding-bottom: 3rem; }
header[data-testid="stHeader"] { background: transparent; }

/* ---------- Hero ---------- */
.hero {
    position: relative; overflow: hidden; border-radius: 28px; padding: 3rem 3rem 2.6rem;
    background: radial-gradient(900px 400px at 85% 0%, #5B3FD6 0%, rgba(91,63,214,0) 60%),
                radial-gradient(700px 400px at 0% 100%, #2D4BC4 0%, rgba(45,75,196,0) 60%), var(--night);
    box-shadow: 0 24px 50px rgba(30, 24, 100, 0.30);
}
.hero .globe { position: absolute; right: -70px; top: -50px; width: 470px; opacity: 0.95; pointer-events: none; }
.eyebrow { color: #B9B3FF; font-weight: 700; font-size: 0.78rem; letter-spacing: 0.22em; text-transform: uppercase; }
.hero h1 {
    font-family: 'Fraunces', Georgia, serif; font-weight: 700; color: #fff; margin: 0.6rem 0 0.8rem;
    font-size: clamp(2.1rem, 5vw, 3.6rem); line-height: 1.08; letter-spacing: -0.02em; position: relative;
}
.hero h1 em { font-style: italic; color: #C9C2FF; }
.hero p { color: #D8D5FA; font-size: 1.08rem; max-width: 560px; margin: 0 0 1.4rem; line-height: 1.6; position: relative; }
.pills { display: flex; flex-wrap: wrap; gap: 0.6rem; position: relative; }
.pill {
    background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.20); color: #fff;
    padding: 0.4rem 0.95rem; border-radius: 999px; font-size: 0.85rem; font-weight: 600;
}

/* ---------- Greeting ribbon ---------- */
.ribbon {
    overflow: hidden; margin: 1.1rem 0 1.4rem; padding: 0.8rem 0; background: #fff; border: 1px solid var(--line);
    border-radius: 999px; box-shadow: 0 6px 20px rgba(60,50,140,0.06);
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent);
            mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent);
}
.ribbon-track { display: flex; width: max-content; animation: slide 55s linear infinite; }
.ribbon:hover .ribbon-track { animation-play-state: paused; }
.ribbon-item { font-family: var(--script); font-size: 1.15rem; font-weight: 600; padding: 0 1.3rem; white-space: nowrap; color: var(--blue); }
.ribbon-item:nth-child(even) { color: var(--violet); }
.ribbon-item::after { content: "✦"; color: #CFC9F5; margin-left: 2.6rem; font-size: 0.8rem; }
@keyframes slide { from { transform: translateX(0); } to { transform: translateX(-50%); } }

/* ---------- Tabs ---------- */
button[data-baseweb="tab"] { font-weight: 700; font-size: 1rem; padding: 0.7rem 1.2rem; }
div[data-baseweb="tab-highlight"] { background: linear-gradient(90deg, var(--blue), var(--violet)); height: 3px; border-radius: 3px; }

/* ---------- Cards ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #fff; border-radius: 22px; border: 1px solid var(--line);
    box-shadow: 0 10px 30px rgba(60, 50, 140, 0.07);
}
.panel-title { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.5rem; }
.panel-title .t { font-weight: 800; font-size: 0.82rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
.panel-title .l { font-family: var(--script); font-weight: 700; font-size: 1.1rem; color: var(--violet); }

/* ---------- Inputs ---------- */
textarea { border-radius: 16px !important; font-size: 1.08rem !important; line-height: 1.6 !important; background: #FBFAFF !important; }
div[data-baseweb="select"] > div { border-radius: 14px; min-height: 48px; background: #FBFAFF; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button {
    border-radius: 999px; font-weight: 700; border: 1px solid #D9D5F5; padding: 0.45rem 1.2rem; background: #fff;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--violet); color: var(--violet); }
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(120deg, var(--blue), var(--violet)); color: #fff; border: none;
    padding: 0.8rem 1.8rem; font-size: 1.08rem; letter-spacing: 0.02em; box-shadow: 0 12px 26px rgba(91,75,219,0.35);
}
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { color: #fff; filter: brightness(1.08); }

/* ---------- Output ---------- */
.out-card {
    background: linear-gradient(160deg, #F3F1FF, #ECF0FF); border-radius: 16px; padding: 1.1rem 1.2rem; min-height: 245px;
    color: var(--ink); font-family: var(--script); font-size: 1.18rem; line-height: 1.8; overflow-wrap: anywhere;
}
.out-empty-wrap { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 0.6rem; }
.out-greet { font-size: 2.4rem; font-weight: 700; color: #B7B0EE; }
.out-empty { color: #8B89AD; font-size: 0.95rem; font-family: 'Manrope', sans-serif; }
.out-meta { font-size: 0.82rem; color: var(--muted); margin-top: 0.6rem; font-weight: 600; }

/* ---------- History ---------- */
.bubble { background: #F7F6FF; border-radius: 12px; padding: 0.75rem 0.95rem; font-family: var(--script); font-size: 1rem; overflow-wrap: anywhere; }
.hist-meta { font-size: 0.8rem; color: var(--muted); margin-bottom: 0.4rem; font-weight: 700; }
.section-title { font-family: 'Fraunces', Georgia, serif; font-size: 1.7rem; font-weight: 700; margin: 1.4rem 0 0.2rem; color: var(--ink); }
.section-sub { color: var(--muted); margin-bottom: 1rem; }

/* ---------- Explore grid ---------- */
.lang-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 16px; margin-top: 0.6rem; }
.lang-card {
    background: #fff; border: 1px solid var(--line); border-radius: 20px; padding: 1.2rem 1.2rem 1rem;
    box-shadow: 0 8px 22px rgba(60,50,140,0.06); transition: transform .18s ease, box-shadow .18s ease;
}
.lang-card:hover { transform: translateY(-4px); box-shadow: 0 16px 32px rgba(60,50,140,0.14); }
.lang-native { font-family: var(--script); font-size: 1.9rem; font-weight: 700; color: var(--ink); line-height: 1.3; }
.lang-english { color: var(--muted); font-weight: 700; font-size: 0.85rem; letter-spacing: 0.04em; }
.lang-hello {
    display: inline-block; margin: 0.8rem 0 0.7rem; padding: 0.3rem 0.8rem; border-radius: 999px; font-family: var(--script);
    font-weight: 600; background: linear-gradient(120deg, #E8EDFF, #EFE9FF); color: var(--violet);
}
.lang-region { color: var(--muted); font-size: 0.78rem; }

.footer { text-align: center; color: var(--muted); font-size: 0.86rem; margin-top: 2.6rem; padding-top: 1.4rem; border-top: 1px solid var(--line); }
.footer b { color: var(--violet); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #
DEFAULT_STATE = {
    "src_lang": AUTO_DETECT,
    "tgt_lang": "Urdu",
    "input_text": "",
    "result": "",           # translated text currently shown
    "result_meta": None,    # dict: source name, target name, target code, original text
    "audio": None,          # MP3 bytes for the current translation
    "history": [],          # newest first
}
for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------------------------------- #
# Callbacks (run before the page re-renders, so they can safely change widget state)
# --------------------------------------------------------------------------- #
def swap_languages():
    """Swap source and target languages (and the texts, when a translation exists)."""
    src, tgt = st.session_state.src_lang, st.session_state.tgt_lang
    meta = st.session_state.result_meta

    if src == AUTO_DETECT:
        # We can only swap if we know which language was detected.
        detected = meta["source_name"] if meta else None
        if detected not in LANGUAGES:
            st.session_state.swap_notice = "Translate something first, so the source language is known."
            return
        src = detected

    st.session_state.src_lang, st.session_state.tgt_lang = tgt, src

    if st.session_state.result:
        # The translation becomes the new input; the output is cleared until the next Translate.
        st.session_state.input_text = st.session_state.result
        st.session_state.result = ""
        st.session_state.result_meta = None
        st.session_state.audio = None


def clear_text():
    st.session_state.input_text = ""
    st.session_state.result = ""
    st.session_state.result_meta = None
    st.session_state.audio = None


def clear_history():
    st.session_state.history = []


# --------------------------------------------------------------------------- #
# UI helpers
# --------------------------------------------------------------------------- #
def esc(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def bubble(text: str) -> str:
    """Safe HTML for a block of text; dir='auto' makes Urdu/Arabic render right-to-left."""
    return f'<div class="bubble" dir="auto">{esc(text)}</div>'


def panel_title(label: str, language: str) -> str:
    native = INFO[language][0] if language in INFO else language
    return f'<div class="panel-title"><span class="t">{label}</span><span class="l">{html.escape(native)}</span></div>'


def render_output(placeholder):
    """Draw the translation card inside the given placeholder."""
    meta = st.session_state.result_meta
    if st.session_state.result and meta:
        detected = ""
        if meta["detected"]:
            detected = f'<div class="out-meta">Detected source language: {html.escape(meta["source_name"])}</div>'
        placeholder.markdown(
            f'<div class="out-card" dir="auto">{esc(st.session_state.result)}</div>{detected}',
            unsafe_allow_html=True,
        )
    else:
        hello = INFO[st.session_state.tgt_lang][1]
        placeholder.markdown(
            '<div class="out-card out-empty-wrap">'
            f'<div class="out-greet" dir="auto">{html.escape(hello)}</div>'
            '<div class="out-empty">Your translation will appear here.</div></div>',
            unsafe_allow_html=True,
        )


def copy_button(text: str):
    """Clipboard button. Runs in the browser so it works locally and when deployed."""
    safe_text = json.dumps(text).replace("</", "<\\/")
    page = f"""
        <button id="copy-btn" style="
            width:100%; height:38px; border-radius:999px; border:1px solid #D9D5F5;
            background:#fff; color:#17163A; font:700 14px 'Manrope', sans-serif; cursor:pointer;">
            📋 Copy
        </button>
        <script>
        const text = {safe_text};
        const btn = document.getElementById("copy-btn");
        function done(ok) {{
            btn.textContent = ok ? "✅ Copied" : "Copy failed";
            setTimeout(() => btn.textContent = "📋 Copy", 1800);
        }}
        function fallback() {{
            const area = document.createElement("textarea");
            area.value = text; document.body.appendChild(area); area.select();
            let ok = false;
            try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
            document.body.removeChild(area); done(ok);
        }}
        btn.addEventListener("click", () => {{
            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(text).then(() => done(true), fallback);
            }} else {{ fallback(); }}
        }});
        </script>
        """.strip()
    # Newer Streamlit versions replace components.html with st.iframe; support both.
    if hasattr(st, "iframe"):
        st.iframe(page, height=44)
    else:
        components.html(page, height=44)


# --------------------------------------------------------------------------- #
# Hero + greeting ribbon
# --------------------------------------------------------------------------- #
GLOBE_SVG = (
    '<svg class="globe" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg">'
    '<g fill="none" stroke="#ffffff" stroke-opacity="0.22" stroke-width="1.2">'
    '<circle cx="200" cy="200" r="180"/><ellipse cx="200" cy="200" rx="70" ry="180"/>'
    '<ellipse cx="200" cy="200" rx="130" ry="180"/><line x1="20" y1="200" x2="380" y2="200"/>'
    '<path d="M32 125 Q200 165 368 125"/><path d="M32 275 Q200 235 368 275"/>'
    '<path d="M70 65 Q200 95 330 65"/><path d="M70 335 Q200 305 330 335"/></g>'
    '<g fill="#C9C2FF"><circle cx="150" cy="130" r="4"/><circle cx="262" cy="110" r="3"/>'
    '<circle cx="230" cy="215" r="4"/><circle cx="120" cy="240" r="3"/><circle cx="300" cy="260" r="3.5"/>'
    '<circle cx="190" cy="305" r="3"/></g></svg>'
)

st.markdown(
    '<div class="hero">' + GLOBE_SVG +
    '<div class="eyebrow">World Language Hub</div>'
    "<h1>Every language,<br><em>one conversation.</em></h1>"
    "<p>Translate between 22 languages, hear them spoken aloud and explore the "
    "scripts and cultures behind every word.</p>"
    '<div class="pills"><span class="pill">🌍 22 languages</span><span class="pill">✍️ 10 writing systems</span>'
    '<span class="pill">🔊 Listen to translations</span><span class="pill">✨ Auto-detect</span></div></div>',
    unsafe_allow_html=True,
)

ribbon_items = "".join(f'<span class="ribbon-item" dir="auto">{html.escape(v[1])}</span>' for v in INFO.values())
st.markdown(
    f'<div class="ribbon"><div class="ribbon-track">{ribbon_items}{ribbon_items}</div></div>',
    unsafe_allow_html=True,
)

email = get_email()  # optional: only raises the free daily limit

tab_translate, tab_explore = st.tabs(["🌐  Translate", "🧭  Explore languages"])

# =========================================================================== #
# TAB 1: Translate
# =========================================================================== #
with tab_translate:
    if not email:
        st.caption(
            "Using the free MyMemory API (no key needed, about 5,000 characters per day). "
            f"Add `{EMAIL_NAME}` to raise the limit to about 50,000."
        )

    # ----- Language selection -----
    with st.container(border=True):
        col_from, col_swap, col_to = st.columns([5, 1.3, 5], vertical_alignment="bottom")
        with col_from:
            st.selectbox("From", [AUTO_DETECT] + LANGUAGE_NAMES, key="src_lang", format_func=lang_label)
        with col_swap:
            st.button("⇄ Swap", on_click=swap_languages, use_container_width=True, help="Swap languages")
        with col_to:
            st.selectbox("To", LANGUAGE_NAMES, key="tgt_lang", format_func=lang_label)

        notice = st.session_state.pop("swap_notice", None)
        if notice:
            st.info(notice)

    # ----- Input and output -----
    left, right = st.columns(2, gap="medium")

    with left:
        with st.container(border=True):
            src_shown = st.session_state.src_lang
            if src_shown == AUTO_DETECT:
                st.markdown(
                    '<div class="panel-title"><span class="t">Original</span><span class="l">Auto-detect</span></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(panel_title("Original", src_shown), unsafe_allow_html=True)
            st.text_area(
                "Original text",
                key="input_text",
                height=260,
                max_chars=MAX_CHARS,
                placeholder="Enter text you want to translate...",
                label_visibility="collapsed",
            )
            count_col, clear_col = st.columns([3, 1], vertical_alignment="center")
            count_col.caption(f"{len(st.session_state.input_text):,} / {MAX_CHARS:,} characters")
            clear_col.button("Clear", on_click=clear_text, use_container_width=True)

    with right:
        with st.container(border=True):
            meta_now = st.session_state.result_meta
            title_lang = meta_now["target_name"] if (st.session_state.result and meta_now) else st.session_state.tgt_lang
            st.markdown(panel_title("Translation", title_lang), unsafe_allow_html=True)
            output_slot = st.empty()  # filled after the translate button is handled below

    # ----- Translate button (centered) -----
    _, mid, _ = st.columns([1.4, 1, 1.4])
    translate_clicked = mid.button("Translate  →", type="primary", use_container_width=True)

    if translate_clicked:
        text = st.session_state.input_text
        src_name, tgt_name = st.session_state.src_lang, st.session_state.tgt_lang

        if not text.strip():
            st.warning("Enter some text to translate.")
        elif src_name == tgt_name:
            st.warning("The source and target languages are the same. Pick a different target language.")
        else:
            try:
                with st.spinner("Translating..."):
                    result = translate_text(
                        text,
                        target_code=LANGUAGES[tgt_name],
                        source_code=None if src_name == AUTO_DETECT else LANGUAGES[src_name],
                        email=email,
                    )
            except TranslationError as err:
                st.error(str(err))
            else:
                if result.detected_code:
                    shown_source = get_language_name(result.detected_code) or result.detected_code
                else:
                    shown_source = src_name

                st.session_state.result = result.text
                st.session_state.audio = None
                st.session_state.result_meta = {
                    "source_name": shown_source,
                    "target_name": tgt_name,
                    "target_code": result.target_code,
                    "detected": bool(result.detected_code),
                    "original": text,
                }
                st.session_state.history.insert(
                    0,
                    {
                        "original": text,
                        "translated": result.text,
                        "source": shown_source,
                        "target": tgt_name,
                        "time": datetime.now().strftime("%H:%M"),
                    },
                )
                del st.session_state.history[MAX_HISTORY:]

    render_output(output_slot)

    # ----- Tools: copy, listen, download -----
    meta = st.session_state.result_meta
    if st.session_state.result and meta:
        with st.container(border=True):
            c_copy, c_listen, c_download = st.columns(3)

            with c_copy:
                copy_button(st.session_state.result)

            with c_listen:
                if st.button("🔊 Listen", use_container_width=True):
                    try:
                        with st.spinner("Generating audio..."):
                            st.session_state.audio = text_to_speech(st.session_state.result, meta["target_code"])
                    except TranslationError as err:
                        st.session_state.audio = None
                        st.error(str(err))

            with c_download:
                download_body = (
                    f"Original ({meta['source_name']}):\n{meta['original']}\n\n"
                    f"Translation ({meta['target_name']}):\n{st.session_state.result}\n"
                )
                st.download_button(
                    "⬇ Download",
                    data=download_body,
                    file_name="translation.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

            if st.session_state.audio:
                st.audio(st.session_state.audio, format="audio/mp3")

    # ----- History -----
    st.markdown('<div class="section-title">Recent translations</div>', unsafe_allow_html=True)
    if not st.session_state.history:
        st.caption("Your last translations will show up here.")
    else:
        st.button("Clear history", on_click=clear_history)
        for item in st.session_state.history:
            with st.container(border=True):
                st.markdown(
                    f'<div class="hist-meta">{html.escape(item["source"])} → {html.escape(item["target"])} · {item["time"]}</div>',
                    unsafe_allow_html=True,
                )
                h_left, h_right = st.columns(2)
                h_left.markdown(bubble(item["original"]), unsafe_allow_html=True)
                h_right.markdown(bubble(item["translated"]), unsafe_allow_html=True)

# =========================================================================== #
# TAB 2: Explore languages
# =========================================================================== #
with tab_explore:
    st.markdown('<div class="section-title">Greetings from around the world</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">Every language Polyglot speaks, written in its own script. '
        "Use the Translate tab to start a conversation in any of them.</div>",
        unsafe_allow_html=True,
    )
    cards = "".join(
        '<div class="lang-card">'
        f'<div class="lang-native" dir="auto">{html.escape(native)}</div>'
        f'<div class="lang-english">{html.escape(name.upper())}</div>'
        f'<div class="lang-hello" dir="auto">{html.escape(hello)}</div>'
        f'<div class="lang-region">📍 {html.escape(region)}</div></div>'
        for name, (native, hello, region) in INFO.items()
    )
    st.markdown(f'<div class="lang-grid">{cards}</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="footer"><b>Polyglot</b> · Connecting people across languages<br>'
    "Built with Streamlit, MyMemory Translation API and gTTS.</div>",
    unsafe_allow_html=True,
)
