# Architecture

## Design Principles

- **Single contract:** Every stage reads `storyboard.json` and validates against `schema/storyboard.schema.json` (`60 <= total_duration <= 90`, valid assets) before execution.
- **Separation of concerns:** `.env` loading and `Settings` live in `pipeline/config.py`, HTTP clients with exponential-backoff retries live in `pipeline/providers/`, and each media stage is an independent module.
- **No silent fakes:** Missing API keys or missing Kaggle GPU outputs fail fast unless an explicit fallback flag (`ALLOW_TTS_FALLBACK`, `ALLOW_MOTION_FALLBACK`, `ALLOW_MUSIC_FALLBACK`) is enabled in `.env`.
- **Deterministic caching:** Outputs are keyed by MD5 hashes of inputs (text, source bytes, model ID, duration, aspect ratio) so editing one shot regenerates only that shot.
- **Auditability:** Every model call, cache hit, fallback, and render writes one JSON line to `runs.jsonl`.

## Stage Flow

```text
storyboard.json
  ├── Stage 0 (validator.py)             -> JSON Schema + 60-90s duration + asset check
  ├── Stage 1 (01_script_storyboard.py)  -> Gemini 3.8 Flash / gemini-flash-lite-latest review
  ├── Stage 2 (02_narration.py)          -> Gemini 3.8 Flash TTS unified take -> RMS silence split -> 10 WAV stems
  ├── Stage 3 (03_keyframes.py)          -> Dimension-aware framing -> outputs/keyframes/9_16/ & 16_9/
  ├── Stage 4 (04_moving_shots.py)       -> Wan 2.2 TI2V-5B clips (or FFmpeg 24fps fallback) -> 24fps MP4s
  ├── Stage 5 (05_music.py)              -> ACE-Step 1.5 score (outputs/audio/ace_step_score.wav) -> -18 LUFS stereo WAV
  └── Stage 6 (06_assemble.py)           -> FFmpeg sidechaincompress + -14 LUFS loudnorm + ASS burn -> 9:16 & 16:9 MP4
```

## Key Subsystems

- **Unified Narration & Incremental Edits (`pipeline/02_narration.py`):** On a fresh run, Stage 2 generates the full script in a single Gemini TTS call for uniform voice and pacing, removes sub-bass rumble and trailing noise spikes (`highpass=f=70`, `silenceremove`), locates natural paragraph pauses via `_find_pause_boundaries()`, updates `storyboard.json` timestamps, and slices into `shot_01.wav`–`shot_10.wav`. Editing a single shot later invalidates only that shot's hash.
- **Resilient Providers (`pipeline/providers/gemini.py`):** Automatically falls back from `gemini-3.8-flash` to `gemini-flash-lite-latest` on `503`/`ReadTimeout`, and from `gemini-3.8-flash-tts` to `gemini-3.8-flash-lite-tts` on `429`/`503`.
- **Clean Reset (`pipeline/clean.py`):** Clears `runs.jsonl` and generated media while preserving Kaggle inputs (`ace_step_score.wav`, `wan2_clips/`), or wipes `outputs/` completely with `--all`.
