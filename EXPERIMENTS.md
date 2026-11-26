# Experiments Log

| # | Hypothesis | Change | Result |
|---|---|---|---|
| 1 | Cutting Amharic script to ~145 words keeps total runtime inside the 60-90s rule. | Tightened 10 narration lines in `storyboard.json`. | Total timeline dropped from 95s to 81.2s. |
| 2 | Padding each narration stem to exact shot `duration_sec` prevents cumulative audio/video drift. | Added `apad=whole_dur` + `-t` trim per shot in `02_narration.py`. | Zero cumulative drift across 10 concatenated shots. |
| 3 | Detecting RMS speech onset/offset in each WAV aligns subtitles better than fixed shot bounds. | Added `_get_speech_window()` in `subtitles_generator.py`. | Subtitles appear at ~0.2s speech onset and clear right after speech ends. |
| 4 | Uncropped ambient framing preserves wide UI screenshots in 9:16 better than center-cropping. | Replaced center crop with fit-inside + Gaussian-blurred background in `03_keyframes.py`. | 100% of EthioCropAI UI and landscape horizons remain visible. |
| 5 | Removing artificial TTS pitch/rate overrides improves natural Amharic cadence. | Reset Edge TTS fallback to `+0%` rate and `+0Hz` pitch. | Eliminated robotic drag; Gemini Flash TTS wired as primary in `providers/gemini.py`. |
| 6 | Sidechain compression ducks music cleanly without manual volume keyframes. | Used FFmpeg `sidechaincompress` (ratio 6.0, attack 160ms, release 850ms). | Music drops smoothly during speech and rises in pauses. |
| 7 | Two-line ASS subtitles with 32-char wrap fit mobile 9:16 safe zones cleanly. | Set `MarginV=145`, `font_size=44`, `max_chars=32`. | Readable without covering central subjects. |
| 8 | Input-hash filenames prevent unnecessary regeneration when editing one shot. | Added `compute_hash()` keys across Stages 1-5. | Editing one shot invalidates only that shot's cached artifacts. |
| 9 | Separating `.env` config and provider HTTP clients improves testability and security. | Extracted `pipeline/config.py` and `pipeline/providers/`. | Zero hardcoded keys; retries isolated from stage logic. |
| 10 | Failing fast on missing Kaggle/API outputs prevents silent placeholder renders. | Removed dummy sine-wave music and silent fallbacks unless explicitly opted in. | Ensures final renders reflect real model outputs. |
