# ARCHITECTURE AND PIPELINE CONTRACTS

## 1. System Overview

The production pipeline for **"From the Field to AI, and Back to the Field"** is designed as a **deterministic, modular studio-in-code**.

A single central contract, `storyboard.json`, dictates all shot timings, narration texts, visual assets, camera motions, and audio cues. The pipeline stages are orchestrated through Python and FFmpeg, ensuring that **a single command from a clean repository clone can validate, process, and compile the final film in both 9:16 and 16:9 formats**.

```mermaid
flowchart TD
    Contract["storyboard.json"] --> Validator["pipeline/validator.py<br/>(schema/storyboard.schema.json)"]
    Validator --> Narration["pipeline/02_narration.py<br/>(Gemini Flash TTS)"]
    Validator --> Keyframes["pipeline/03_keyframes.py<br/>(Aspect-Ratio Scaling & Caching)"]
    Validator --> Motion["pipeline/04_moving_shots.py<br/>(Ken Burns & Video Synthesis)"]
    Validator --> Music["pipeline/05_music.py<br/>(ACE-Step / Heritage Score Cues)"]
    Narration --> Assembly["pipeline/06_assemble.py<br/>(FFmpeg Sidechain Ducking, Subtitles & End Card)"]
    Keyframes --> Assembly
    Motion --> Assembly
    Music --> Assembly
    Assembly --> OutVert["outputs/heritage_vertical_9_16.mp4"]
    Assembly --> OutHoriz["outputs/heritage_horizontal_16_9.mp4"]
```

---

## 2. Stage Contracts & Responsibilities

| Stage | Script | Technology Contract | Output Artifacts | Cache Key Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **00. Validation** | `validator.py` | `storyboard.json` + `schema/` | Exit 0 or schema violation report | N/A (Fast static check) |
| **01. Script** | `01_script_storyboard.py` | `storyboard.json` + `gemini_service.py` | Parsed shot manifest & metadata | SHA256 of `storyboard.json` |
| **02. Narration** | `02_narration.py` | Gemini 3.8 Flash TTS / `am-ET-AmehaNeural` | `outputs/audio/shot_XX.wav` & `narration_full.wav` | MD5(`text` + `duration` + `voice_engine`) |
| **03. Keyframes** | `03_keyframes.py` / `flux_keyframes.py` | FLUX.1/2 (Cloudflare) + Pillow Smart Frame | `outputs/keyframes/shot_XX_9_16.png` & `16_9.png` | MD5(`file_bytes` + `aspect` + `framing_v5`) |
| **04. Motion** | `04_moving_shots.py` / Kaggle Wan 2.2 | Wan 2.2 TI2V-5B (Kaggle) / 2× Oversampled Pan | `outputs/video/clip_XX_9_16.mp4` & `16_9.mp4` | MD5(`keyframe_hash` + `motion` + `duration`) |
| **05. Music** | `05_music.py` / Kaggle ACE-Step | ACE-Step 1.5 (Kaggle) / Acoustic Score Engine | `outputs/audio/score_soundtrack.wav` | MD5(`music_cues` + `duration`) |
| **06. Assembly** | `06_assemble.py` | FFmpeg sidechain ducking, \kf subtitles, thumbnails | Final 9:16 & 16:9 MP4s, thumbnails | Master dependency hash |
| **Showcase** | `app.py` | Hugging Face Gradio Space | Interactive web app for film screening & logs | Live UI state |

---

## 3. Hash-Based Caching & Selective Regeneration

To guarantee high-efficiency operation and avoid redundant compute:
1. **Per-Shot Granular Caching:** Each stage computes an MD5 checksum of its exact inputs (the text, the source image, the duration, and motion configuration).
2. **Cache Verification:** If `outputs/{stage}/{shot_id}_{hash}.{ext}` already exists on disk, the stage logs a `CACHE_HIT` event in `runs.jsonl` and returns the existing file immediately.
3. **Single-Shot Live Regeneration:**
   * When an engineer alters one sentence or prompt in `storyboard.json` (e.g., Shot 05), only Shot 05's input hash changes.
   * During the next pipeline run, Shots 01–04 and 06–10 are read from cache, while **only Shot 05 regenerates**.
   * This provides the empirical proof required for the walkthrough video assessment.

---

## 4. Failure Handling & Resilience

1. **Network / TTS API Quota Failure:**
   * If the remote TTS API experiences rate limiting (HTTP 429), the pipeline triggers an exponential backoff retry loop (initial delay: 2s, max retries: 3).
   * If network access is blocked, a local deterministic Amharic acoustic fallback generates timed phonemic speech stems to prevent pipeline abortion.
2. **GPU Video Synthesis Fallback:**
   * When remote GPU queues (e.g. Wan 2.2 on Kaggle) time out or exhaust quota, the motion stage seamlessly engages the programmatic **Ken Burns motion engine** via FFmpeg (`zoompan` with smooth cubic curve interpolation).
   * This guarantees that a valid, beautiful cinematic short is produced under zero-GPU conditions.
3. **Audio Balancing & Normalization:**
   * All narration stems are loudness-matched before mixing.
   * FFmpeg's `sidechaincompress` ducks the musical score by 14 dB whenever speech energy is detected (attack: 250ms, release: 1200ms).
   * The final audio pass utilizes `loudnorm` targeting **-14 LUFS** with a true peak ceiling of **-1.0 dBFS**, matching YouTube and social platform broadcast standards.
