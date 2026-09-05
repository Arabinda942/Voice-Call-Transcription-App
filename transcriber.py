"""
transcriber.py
--------------
Wraps OpenAI's open-source Whisper model for fully local, offline
speech-to-text. No API key and no per-call cost; the model weights are
downloaded once (by pip/whisper itself) the first time you run the app,
then cached under ~/.cache/whisper.

Whisper auto-detects the spoken language and is solid on Hindi, English,
and mixed Hinglish speech -- a good fit for Indian call-center recordings.
"""

from dataclasses import dataclass
from typing import List, Optional

import whisper


# Model size vs. speed/accuracy tradeoff. "small" is a good default for
# phone-quality (8kHz) call recordings; use "base"/"tiny" for speed on
# weaker machines, or "medium"/"large" for higher accuracy.
DEFAULT_MODEL_SIZE = "small"

_model_cache = {}


@dataclass
class Segment:
    start: float
    end: float
    text: str

    def timestamp_label(self) -> str:
        return f"[{_fmt(self.start)} - {_fmt(self.end)}]"


@dataclass
class TranscriptionResult:
    full_text: str
    language: str
    segments: List[Segment]


def _fmt(seconds: float) -> str:
    m, s = divmod(int(round(seconds)), 60)
    return f"{m:02d}:{s:02d}"


def _get_model(model_size: str):
    if model_size not in _model_cache:
        _model_cache[model_size] = whisper.load_model(model_size)
    return _model_cache[model_size]


def transcribe(audio_path: str, model_size: str = DEFAULT_MODEL_SIZE,
               language: Optional[str] = None) -> TranscriptionResult:
    """
    Transcribe an audio file in its original spoken language.

    language: force a language code (e.g. "hi", "en"); leave None to let
    Whisper auto-detect (recommended for mixed Hinglish calls).
    """
    model = _get_model(model_size)
    result = model.transcribe(audio_path, language=language, verbose=False)

    segments = [
        Segment(start=seg["start"], end=seg["end"], text=seg["text"].strip())
        for seg in result.get("segments", [])
    ]

    return TranscriptionResult(
        full_text=result["text"].strip(),
        language=result.get("language", "unknown"),
        segments=segments,
    )
