#!/usr/bin/env python3
"""
Voice Call Transcription App
=============================
Converts call-center voice recordings into bilingual (English + Hindi)
transcription reports, using metadata parsed from the filename plus a
local Whisper speech-to-text model.

USAGE
-----
    # Single file
    python main.py path/to/recording.wav

    # Whole folder (batch mode) - processes every audio file inside
    python main.py path/to/folder/ --batch

    # Choose a different Whisper model size (tiny/base/small/medium/large)
    python main.py recording.gsm --model base

    # Force source language instead of auto-detect (e.g. Hindi)
    python main.py recording.wav --language hi

    # Write report(s) to a specific output folder (default: ./reports)
    python main.py recording.wav --outdir ./reports

FIRST RUN
---------
The first time you transcribe anything, Whisper downloads its model
weights (one-time, needs internet). After that it runs fully offline.
Translation (English <-> Hindi) always needs internet since it calls the
free Google Translate web endpoint.

INSTALL
-------
    pip install -r requirements.txt
    # ffmpeg must also be installed and on PATH:
    #   Windows : choco install ffmpeg   (or download from ffmpeg.org)
    #   macOS   : brew install ffmpeg
    #   Linux   : sudo apt install ffmpeg
"""

import argparse
import os
import sys
from pathlib import Path

from parser import parse_filename
from transcriber import transcribe, DEFAULT_MODEL_SIZE
from translator import to_english, to_hindi, translate_segments
from report import build_report, BilingualSegment

AUDIO_EXTENSIONS = {
    ".wav", ".wav_done", ".gsm", ".mp3", ".m4a", ".flac",
    ".ogg", ".amr", ".opus", ".aac",
}


def _is_audio_file(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(ext) for ext in AUDIO_EXTENSIONS)


def process_file(audio_path: Path, outdir: Path, model_size: str,
                  language: str | None) -> Path:
    print(f"\n>> Processing: {audio_path.name}")

    meta = parse_filename(str(audio_path))
    print(f"   Call Type       : {meta.call_type}")
    print(f"   Account Ref ID  : {meta.account_ref_id}")
    print(f"   Customer Phone  : {meta.customer_phone}")
    print(f"   Call Date/Time  : {meta.call_datetime_str}")

    print("   Transcribing audio (Whisper)...")
    result = transcribe(str(audio_path), model_size=model_size, language=language)
    print(f"   Detected language: {result.language}")

    print("   Translating full transcript...")
    full_en = result.full_text if result.language == "en" else to_english(result.full_text)
    full_hi = result.full_text if result.language == "hi" else to_hindi(result.full_text)

    print(f"   Translating {len(result.segments)} segment(s)...")
    seg_texts = [s.text for s in result.segments]
    seg_en_texts = seg_texts if result.language == "en" else translate_segments(seg_texts, "en")
    seg_hi_texts = seg_texts if result.language == "hi" else translate_segments(seg_texts, "hi")

    bilingual_segments = [
        BilingualSegment(start=s.start, end=s.end, text_en=en, text_hi=hi)
        for s, en, hi in zip(result.segments, seg_en_texts, seg_hi_texts)
    ]

    report_text = build_report(
        meta=meta,
        detected_language=result.language,
        full_text_en=full_en,
        full_text_hi=full_hi,
        segments_en=bilingual_segments,
    )

    outdir.mkdir(parents=True, exist_ok=True)
    out_path = outdir / f"{Path(meta.filename).stem}_report.txt"
    out_path.write_text(report_text, encoding="utf-8")
    print(f"   Saved report -> {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(
        description="Transcribe call recordings into bilingual EN/HI reports."
    )
    ap.add_argument("input", help="Audio file, or folder (with --batch)")
    ap.add_argument("--batch", action="store_true",
                     help="Treat input as a folder and process every audio file in it")
    ap.add_argument("--model", default=DEFAULT_MODEL_SIZE,
                     choices=["tiny", "base", "small", "medium", "large"],
                     help="Whisper model size (default: %(default)s)")
    ap.add_argument("--language", default=None,
                     help="Force source language code (e.g. hi, en). Default: auto-detect")
    ap.add_argument("--outdir", default="reports",
                     help="Output folder for report .txt files (default: %(default)s)")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    input_path = Path(args.input)

    if args.batch:
        if not input_path.is_dir():
            sys.exit(f"Error: {input_path} is not a directory (needed for --batch)")
        audio_files = sorted(p for p in input_path.iterdir() if _is_audio_file(p))
        if not audio_files:
            sys.exit(f"No audio files found in {input_path}")
        print(f"Found {len(audio_files)} audio file(s) to process.")
        for f in audio_files:
            try:
                process_file(f, outdir, args.model, args.language)
            except Exception as exc:  # noqa: BLE001
                print(f"   [error] Failed to process {f.name}: {exc}")
    else:
        if not input_path.is_file():
            sys.exit(f"Error: {input_path} is not a file")
        process_file(input_path, outdir, args.model, args.language)

    print("\nDone.")


if __name__ == "__main__":
    main()
