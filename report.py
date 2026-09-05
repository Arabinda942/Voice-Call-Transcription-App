"""
report.py
---------
Formats the final bilingual (English + Hindi) transcription report,
matching the exact layout style requested:

================================================================================
VOICE TRANSCRIPTION REPORT - <filename>
================================================================================
Recording File    : ...
Call Type         : ...
Account Ref ID    : ...
Customer Phone    : ...
Call Date & Time  : ...
Language / Accent : ...
================================================================================
--- FULL CONVERSATION TRANSCRIPT (ENGLISH) ---
...
--- FULL CONVERSATION TRANSCRIPT (HINDI) ---
...
--- TIMESTAMPED DIALOGUE BREAKDOWN (ENGLISH) ---
[00:00 - 00:03] ...
--- TIMESTAMPED DIALOGUE BREAKDOWN (HINDI) ---
[00:00 - 00:03] ...
================================================================================
"""

from dataclasses import dataclass
from typing import List

from parser import CallMetadata
from transcriber import Segment

BAR = "=" * 80

LANG_LABELS = {
    "en": "English",
    "hi": "Hindi",
    "bn": "Bengali",
}


@dataclass
class BilingualSegment:
    start: float
    end: float
    text_en: str
    text_hi: str

    def label(self) -> str:
        m1, s1 = divmod(int(round(self.start)), 60)
        m2, s2 = divmod(int(round(self.end)), 60)
        return f"[{m1:02d}:{s1:02d} - {m2:02d}:{s2:02d}]"


def build_report(
    meta: CallMetadata,
    detected_language: str,
    full_text_en: str,
    full_text_hi: str,
    segments_en: List[BilingualSegment],
) -> str:
    lang_label = LANG_LABELS.get(detected_language, detected_language.upper())
    lines = []
    lines.append(BAR)
    lines.append(f"VOICE TRANSCRIPTION REPORT - {meta.filename}")
    lines.append(BAR)
    lines.append(f"Recording File    : {meta.filename}")
    lines.append(f"Call Type         : {meta.call_type}")
    lines.append(f"Account Ref ID    : {meta.account_ref_id or 'N/A'}")
    lines.append(f"Customer Phone    : {meta.customer_phone or 'N/A'}")
    lines.append(f"Call Date & Time  : {meta.call_datetime_str}")
    lines.append(f"Language / Accent : Detected source = {lang_label} "
                  f"(EN + HI versions generated)")
    lines.append(BAR)

    lines.append("--- FULL CONVERSATION TRANSCRIPT (ENGLISH) ---")
    lines.append(full_text_en if full_text_en else "[No speech detected]")

    lines.append("--- FULL CONVERSATION TRANSCRIPT (HINDI) ---")
    lines.append("(हिंदी)")
    lines.append(full_text_hi if full_text_hi else "[कोई वाणी नहीं मिली]")

    lines.append("--- TIMESTAMPED DIALOGUE BREAKDOWN (ENGLISH) ---")
    if segments_en:
        for seg in segments_en:
            lines.append(f"{seg.label()} {seg.text_en}")
    else:
        lines.append("[No segments available]")

    lines.append("--- TIMESTAMPED DIALOGUE BREAKDOWN (HINDI) ---")
    if segments_en:
        for seg in segments_en:
            lines.append(f"{seg.label()} {seg.text_hi}")
    else:
        lines.append("[कोई खंड उपलब्ध नहीं]")

    lines.append(BAR)
    return "\n".join(lines)
