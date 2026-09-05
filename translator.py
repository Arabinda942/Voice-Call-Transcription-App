"""
translator.py
-------------
Produces English and Hindi versions of transcribed text using the free
Google Translate web endpoint (via deep-translator). Requires internet
access at run time (separate from Whisper, which runs fully offline
after its one-time model download).

If translation fails (e.g. no internet, rate limit), the original text
is returned untouched and a warning is printed -- the app still produces
a usable report.
"""

from typing import List
from deep_translator import GoogleTranslator


def _safe_translate(text: str, target: str) -> str:
    if not text.strip():
        return text
    try:
        return GoogleTranslator(source="auto", target=target).translate(text)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] translation to '{target}' failed ({exc}); "
              f"keeping original text.")
        return text


def to_english(text: str) -> str:
    return _safe_translate(text, "en")


def to_hindi(text: str) -> str:
    return _safe_translate(text, "hi")


def translate_segments(texts: List[str], target: str) -> List[str]:
    """Translate a list of segment texts. Batches would be faster, but
    deep-translator's free tier is per-string; simple loop keeps this
    dependency-light and robust to individual segment failures."""
    return [_safe_translate(t, target) for t in texts]
