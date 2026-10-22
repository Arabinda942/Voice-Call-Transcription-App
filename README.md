# Voice Call Transcription App

Converts call recordings into bilingual (English + Hindi) transcription
reports, in the exact report format:

```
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
```

## How it works

1. **`parser.py`** — pulls Call Type, Account Ref ID, Customer Phone, and
   Call Date/Time straight out of the recording's filename (no hardcoding —
   it's a heuristic parser tolerant of formats like both
   `VoiceLogger_outgoing_clicktocall_<acct>_<phone>_<timestamp>.wav_done`
   and `Trade_Conf_1_<acct>_<phone>_<timestamp>.gsm`).
2. **`transcriber.py`** — runs the recording through OpenAI's open-source
   **Whisper** model, 100% locally (no API key, no per-minute cost).
   Whisper auto-detects the spoken language, which works well for
   Hindi / English / mixed Hinglish calls, and returns timestamped segments.
3. **`translator.py`** — uses the free Google Translate web endpoint (via
   `deep-translator`) to produce whichever of English/Hindi wasn't the
   original spoken language.
4. **`report.py`** — assembles everything into the exact template above.
5. **`main.py`** — the CLI you actually run.

## Install

```bash
pip install -r requirements.txt
```

You also need **ffmpeg** on your PATH (Whisper uses it to decode audio):

- Windows: `choco install ffmpeg` (or download from ffmpeg.org) winget install --id Gyan.FFmpeg.Shared -e
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

## Usage

Single file:

```bash
python main.py "VoiceLogger_outgoing_clicktocall_7980197701_8530170581_20230427171841.wav_done"
```

Whole folder of recordings:

```bash
python main.py ./recordings --batch
```

Options:

```bash
python main.py recording.wav --model base       # tiny/base/small/medium/large
python main.py recording.wav --language hi       # force source language instead of auto-detect
python main.py recording.wav --outdir ./reports  # where .txt reports are saved (default: ./reports)
```

Each processed file produces a `<name>_report.txt` in the output folder.

## Notes on accuracy / cost

- **Whisper model size**: `small` is the default — a good balance for
  8kHz phone-quality audio. `medium`/`large` are more accurate but slower
  and need more RAM; `tiny`/`base` are faster but less accurate.
- **First run**: Whisper downloads its model weights once (needs internet),
  then caches them under `~/.cache/whisper`. After that, transcription
  itself runs fully offline.
- **Translation**: always needs internet (it calls Google Translate's free
  endpoint). If it's unreachable, the app falls back to showing the
  original transcribed text instead of failing outright.
- **"Language / Accent" field**: the report shows Whisper's detected
  source language. Whisper doesn't reliably identify regional *accents*
  (e.g. "Bengali-accented Hindi"), so that finer detail isn't guessed —
  only the detected language code is reported, to avoid showing you
  something inaccurate.

## Files

```
call_transcriber/
├── main.py           # CLI entry point
├── parser.py          # filename -> call metadata
├── transcriber.py      # Whisper speech-to-text
├── translator.py       # EN <-> HI translation
├── report.py           # report template builder
└── requirements.txt
```
