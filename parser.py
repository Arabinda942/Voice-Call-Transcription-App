"""
parser.py
---------
Extracts call metadata (call type, account ref ID, phone numbers, date/time)
directly from voice-recording filenames.

Handles filename styles like:
    VoiceLogger_outgoing_clicktocall_7980197701_8530170581_20230427171841.wav_done
    Trade_Conf_1_70009534_9831161510_20251210213715.gsm
    Incoming_Call_70012345_9830012345_20260115093012.wav

General shape assumed:
    <call-type words / tags>_<accountRefId>_<customerPhone>_<YYYYMMDDHHMMSS>.<ext>

The parser is heuristic and tolerant: it strips known extensions (including
odd ones like ".wav_done"), finds the trailing 14-digit timestamp, then walks
backward to find two number-like tokens for account ref ID and phone number.
Everything before that is treated as the call-type descriptor.
"""

import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


KNOWN_CALL_TYPES = {
    "trade_conf": "Trade Confirmation",
    "trade confirmation": "Trade Confirmation",
    "outgoing_clicktocall": "Outgoing Click-to-Call",
    "outgoing click to call": "Outgoing Click-to-Call",
    "clicktocall": "Click-to-Call",
    "incoming_call": "Incoming Call",
    "outgoing_call": "Outgoing Call",
    "ivr": "IVR Interaction",
    "welcome_call": "Welcome Call",
    "kyc": "KYC Verification Call",
}

TIMESTAMP_RE = re.compile(r"(\d{14})")
PHONE_RE = re.compile(r"^\d{7,15}$")


@dataclass
class CallMetadata:
    filename: str
    call_type: str
    account_ref_id: Optional[str]
    customer_phone: Optional[str]
    call_datetime: Optional[datetime]

    @property
    def call_datetime_str(self) -> str:
        if not self.call_datetime:
            return "Unknown"
        return self.call_datetime.strftime("%Y-%m-%d %H:%M:%S")


def _strip_known_extensions(name: str) -> str:
    """Strip one or more trailing extensions, including odd suffixes
    like '.wav_done' that aren't real audio extensions."""
    known_exts = (
        ".wav_done", ".wav", ".gsm", ".mp3", ".m4a", ".flac", ".ogg",
        ".amr", ".opus", ".aac", ".done",
    )
    lowered = name.lower()
    for ext in known_exts:
        if lowered.endswith(ext):
            return name[: -len(ext)]
    # fallback: strip a single generic extension if present
    root, ext = os.path.splitext(name)
    return root if ext else name


def _humanize_call_type(raw_tokens: list) -> str:
    joined = "_".join(raw_tokens).lower()
    for key, label in KNOWN_CALL_TYPES.items():
        if key.replace(" ", "_") in joined:
            return label
    # fallback: title-case the raw tokens, dropping obviously numeric ones
    words = [t for t in raw_tokens if not t.isdigit()]
    if not words:
        return "Unclassified Call"
    return " ".join(w.capitalize() for w in words)


def parse_filename(filepath: str) -> CallMetadata:
    base = os.path.basename(filepath)
    stem = _strip_known_extensions(base)

    ts_match = TIMESTAMP_RE.search(stem)
    call_datetime = None
    before_ts = stem
    if ts_match:
        ts_str = ts_match.group(1)
        try:
            call_datetime = datetime.strptime(ts_str, "%Y%m%d%H%M%S")
        except ValueError:
            call_datetime = None
        before_ts = stem[: ts_match.start()].rstrip("_")

    tokens = [t for t in before_ts.split("_") if t != ""]

    # Walk from the end, pulling off numeric tokens as phone / account ref
    numeric_tokens = []
    descriptor_tokens = []
    for tok in tokens:
        if PHONE_RE.match(tok):
            numeric_tokens.append(tok)
        else:
            descriptor_tokens.append(tok)

    customer_phone = None
    account_ref_id = None
    if len(numeric_tokens) >= 2:
        # Convention observed: account_ref_id comes before customer_phone
        account_ref_id, customer_phone = numeric_tokens[-2], numeric_tokens[-1]
    elif len(numeric_tokens) == 1:
        customer_phone = numeric_tokens[0]

    call_type = _humanize_call_type(descriptor_tokens)

    return CallMetadata(
        filename=base,
        call_type=call_type,
        account_ref_id=account_ref_id,
        customer_phone=customer_phone,
        call_datetime=call_datetime,
    )


if __name__ == "__main__":
    samples = [
        "VoiceLogger_outgoing_clicktocall_7980197701_8530170581_20230427171841.wav_done",
        "Trade_Conf_1_70009534_9831161510_20251210213715.gsm",
    ]
    for s in samples:
        print(parse_filename(s))
