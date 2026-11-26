# Architecture

## Design Principles

- **Single contract:** Every stage reads `storyboard.json` and validates against `schema/storyboard.schema.json` before running.
- **Separation of concerns:** Environment loading lives in `pipeline/config.py`, HTTP clients and retry logic live in `pipeline/providers/`, and media assembly stays in numbered stage modules.
- **No silent fakes:** Missing API keys or missing Kaggle GPU outputs fail fast with an explicit error unless an explicit fallback flag (`ALLOW_TTS_FALLBACK` or `ALLOW_MOTION_FALLBACK`) is enabled in `.env`.
- **Deterministic caching:** Each stage hashes its inputs (text, source file bytes, model ID, target duration, aspect ratio) into output filenames so editing one shot only regenerates that shot.
- **Auditability:** Every API call, cache hit, and render logs one JSON line to `runs.jsonl` with timestamp, stage, shot ID, model name, latency, and status.

## Stage Flow

```text
storyboard.json
  ├── Stage 0 (validator.py)             -> JSON Schema + 60-90s duration check
  ├── Stage 1 (01_script_storyboard.py)  -> Gemini text/translation alignment check
  ├── Stage 2 (02_narration.py)          -> Gemini Flash TTS -> 48kHz mono WAV stems
  ├── Stage 3 (03_keyframes.py)          -> FLUX / Pillow uncropped ambient 9:16 & 16:9 PNGs
  ├── Stage 4 (04_moving_shots.py)       -> Wan 2.2 clips -> 24fps graded MP4s + shot 10 disclosure
  ├── Stage 5 (05_music.py)              -> ACE-Step 1.5 score -> normalized stereo WAV
  └── Stage 6 (06_assemble.py)           -> FFmpeg sidechaincompress + loudnorm + ASS burn -> 9:16 & 16:9 MP4
```

## Failure Handling

- **Transient HTTP errors (429, 5xx):** Both `pipeline/providers/gemini.py` and `pipeline/providers/cloudflare.py` retry up to 3 times with exponential backoff (`1s`, `2s`, `4s`).
- **Temporary file cleanup:** Intermediate `.tmp` audio and video files are removed in `finally` blocks so aborted runs do not corrupt cached outputs.
- **Secret isolation:** All credentials are read from `.env` via `python-dotenv`. `.env` is excluded in `.gitignore`.
