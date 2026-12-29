"""
translator.py
=============
All translation-related logic lives here, separate from the Streamlit UI.

* Calls the real, free MyMemory Translation API (REST) using `requests`.
  No API key or credit card is needed. An optional email raises the daily limit.
* Asks MyMemory to detect the source language when none is given.
* Converts text to speech with gTTS.
* Turns every failure (bad key, no internet, rate limit...) into a
  `TranslationError` carrying a message that is safe to show to users.

No translation is ever simulated: if the API cannot be reached, an error is raised.
"""

from __future__ import annotations

import html
import io
import os
import re
from dataclasses import dataclass
from typing import Optional

import requests
from dotenv import load_dotenv

# Load variables from a local ".env" file (if present) into the environment.
load_dotenv()

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #
API_URL = "https://api.mymemory.translated.net/get"
EMAIL_NAME = "MYMEMORY_EMAIL"  # optional: raises the free daily quota
REQUEST_TIMEOUT = 15  # seconds
CHUNK_BYTES = 450  # MyMemory accepts at most 500 bytes per request, so long text is split
MAX_CHARS = 2000  # keeps one translation to a handful of requests
MAX_TTS_CHARS = 3000  # keep audio generation fast

AUTO_DETECT = "Auto-detect"

# Display name -> language code
LANGUAGES: dict[str, str] = {
    "English": "en",
    "Urdu": "ur",
    "Arabic": "ar",
    "Hindi": "hi",
    "French": "fr",
    "Spanish": "es",
    "German": "de",
    "Chinese (Simplified)": "zh-CN",
    "Japanese": "ja",
    "Korean": "ko",
    "Portuguese": "pt",
    "Russian": "ru",
    "Italian": "it",
    "Turkish": "tr",
    "Persian": "fa",
    "Pashto": "ps",
    "Punjabi": "pa",
    "Bengali": "bn",
    "Dutch": "nl",
    "Indonesian": "id",
    "Thai": "th",
    "Vietnamese": "vi",
}

# Reverse lookup (code -> name). "zh" is what the API may return for Chinese.
_CODE_TO_NAME: dict[str, str] = {code: name for name, code in LANGUAGES.items()}
_CODE_TO_NAME["zh"] = "Chinese (Simplified)"
_CODE_TO_NAME["zh-CN"] = "Chinese (Simplified)"


class TranslationError(Exception):
    """Raised for any problem the user should be told about (message is user-friendly)."""


@dataclass
class TranslationResult:
    """What a successful translation returns."""

    text: str
    target_code: str
    detected_code: Optional[str] = None  # only set when the source was auto-detected


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def get_email() -> Optional[str]:
    """Return the optional MyMemory email from the environment / .env or Streamlit secrets."""
    value = os.getenv(EMAIL_NAME)
    if value and value.strip():
        return value.strip()
    try:
        import streamlit as st

        secret = st.secrets.get(EMAIL_NAME)
        if secret and str(secret).strip():
            return str(secret).strip()
    except Exception:
        pass  # no secrets configured: the app simply uses the anonymous quota
    return None


def get_language_name(code: Optional[str]) -> Optional[str]:
    """Convert a language code such as 'fr' or 'en-US' into a display name such as 'French'."""
    if not code:
        return None
    return _CODE_TO_NAME.get(code) or _CODE_TO_NAME.get(code.split("-")[0].lower())


def _split_text(text: str) -> list[list[str]]:
    """
    Split text into lines, and each line into chunks small enough for one API request.
    Returns a list of lines; an empty list stands for a blank line.
    """
    lines: list[list[str]] = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            lines.append([])
            continue

        # Break at sentence ends (including Urdu/Arabic/CJK punctuation).
        sentences = re.split(r"(?<=[.!?\u06d4\u061f\u3002\uff01\uff1f])\s+", line)
        chunks: list[str] = []
        current = ""
        for sentence in sentences:
            candidate = f"{current} {sentence}".strip()
            if len(candidate.encode("utf-8")) <= CHUNK_BYTES:
                current = candidate
                continue
            if current:
                chunks.append(current)
            # A single very long sentence: split it by words.
            current = ""
            for word in sentence.split(" "):
                candidate = f"{current} {word}".strip()
                if len(candidate.encode("utf-8")) <= CHUNK_BYTES:
                    current = candidate
                else:
                    if current:
                        chunks.append(current)
                    current = word
        if current:
            chunks.append(current)
        lines.append(chunks)
    return lines


def _translate_chunk(chunk: str, langpair: str, email: Optional[str]) -> tuple[str, Optional[str]]:
    """Send one chunk (max ~450 bytes) to MyMemory. Returns (translation, detected_code)."""
    params = {"q": chunk, "langpair": langpair}
    if email:
        params["de"] = email  # MyMemory's "de" parameter identifies you for the higher quota

    try:
        response = requests.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise TranslationError("Could not reach the translation service. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise TranslationError("The translation service took too long to respond. Please try again.")
    except requests.exceptions.RequestException:
        raise TranslationError("Something went wrong while contacting the translation service.")

    if response.status_code == 429:
        raise TranslationError("Daily free limit reached. Try again tomorrow or add MYMEMORY_EMAIL for a higher limit.")
    if response.status_code >= 500:
        raise TranslationError("The translation service is temporarily unavailable. Try again shortly.")

    try:
        body = response.json()
        data = body.get("responseData") or {}
        status = int(body.get("responseStatus", response.status_code))
        translated = data.get("translatedText") or ""
        details = str(body.get("responseDetails") or "")
    except (ValueError, TypeError, AttributeError):
        raise TranslationError("Received an unexpected response from the translation service.")

    if body.get("quotaFinished") or "MYMEMORY WARNING" in translated.upper():
        raise TranslationError("Daily free limit reached. Try again tomorrow or add MYMEMORY_EMAIL for a higher limit.")
    if status == 429:
        raise TranslationError("Too many requests. Wait a moment and try again.")
    if status != 200:
        if "LANGUAGE" in details.upper():
            raise TranslationError("This language pair is not supported by the translation service.")
        raise TranslationError(f"Translation failed: {details or 'unknown error'}")
    if not translated:
        raise TranslationError("The translation service returned an empty result.")

    return html.unescape(translated), data.get("detectedLanguage")


# --------------------------------------------------------------------------- #
# Translation
# --------------------------------------------------------------------------- #
def translate_text(
    text: str,
    target_code: str,
    source_code: Optional[str] = None,
    email: Optional[str] = None,
) -> TranslationResult:
    """
    Translate `text` into `target_code` using the free MyMemory API.

    If `source_code` is None, MyMemory detects the source language. When it reports
    the detected language, it is returned in `TranslationResult.detected_code`.
    """
    text = (text or "").strip()
    if not text:
        raise TranslationError("Please enter some text to translate.")
    if len(text) > MAX_CHARS:
        raise TranslationError(f"Text is too long. Please keep it under {MAX_CHARS:,} characters.")

    email = email or get_email()
    langpair = f"{source_code or 'Autodetect'}|{target_code}"

    detected: Optional[str] = None
    output_lines: list[str] = []
    for chunks in _split_text(text):
        translated_chunks = []
        for chunk in chunks:
            translated, found = _translate_chunk(chunk, langpair, email)
            translated_chunks.append(translated)
            if not source_code and not detected and found:
                detected = found
        output_lines.append(" ".join(translated_chunks))

    return TranslationResult(
        text="\n".join(output_lines).strip(),
        target_code=target_code,
        detected_code=detected if not source_code else None,
    )


# --------------------------------------------------------------------------- #
# Text-to-speech
# --------------------------------------------------------------------------- #
def text_to_speech(text: str, language_code: str) -> bytes:
    """Return MP3 audio bytes of `text` spoken in `language_code` (uses gTTS)."""
    from gtts import gTTS
    from gtts.lang import tts_langs

    if not text.strip():
        raise TranslationError("There is no text to read aloud.")

    supported = tts_langs()
    if language_code not in supported:
        name = get_language_name(language_code) or language_code
        raise TranslationError(f"Audio is not available for {name}.")

    try:
        buffer = io.BytesIO()
        gTTS(text=text[:MAX_TTS_CHARS], lang=language_code).write_to_fp(buffer)
        return buffer.getvalue()
    except Exception:
        raise TranslationError("Could not generate audio. Check your internet connection and try again.")
