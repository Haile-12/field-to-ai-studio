---
title: The Heritage Short Studio
emoji: 🌱
colorFrom: green
colorTo: yellow
sdk: gradio
sdk_version: 6.32.0
app_file: app.py
pinned: false
---

# The Heritage Short: From the Field to AI, and Back to the Field

Automated pipeline turning `storyboard.json` and personal photos into an 86.43s documentary (`9:16` and `16:9`) with Amharic narration, speech-synced English subtitles, and ducked music.

![The Heritage Short Gradio Studio](assets/docs/studio_ui.jpg)

## Stack

| Stage                | Tool                                                 | Where                 |
| -------------------- | ---------------------------------------------------- | --------------------- |
| Script & translation | Gemini 3.8 Flash / `gemini-flash-lite-latest`        | Gemini API            |
| Narration            | `gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts` | Gemini API            |
| Keyframes            | FLUX (`use_flux: true`) / Pillow (real photos)       | Cloudflare AI / Local |
| Moving shots         | Wan 2.2 TI2V-5B (or FFmpeg fallback)                 | Kaggle GPU / Local    |
| Music                | ACE-Step 1.5                                         | Kaggle / Colab        |
| Assembly & UI        | FFmpeg + Gradio                                      | Local / HF Spaces     |

---

## 1. Setup

```powershell
git clone https://github.com/Haile-12/field-to-ai-studio.git
cd field-to-ai-studio
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your `GEMINI_API_KEY` (and optional `CLOUDFLARE_ACCOUNT_ID` / `CLOUDFLARE_API_TOKEN`) to `.env`.

### Fallback Flags in `.env`

| Variable                | Set `false` (Default / Strict)                                | Set `true` (Fallback Mode)                                             |
| ----------------------- | ------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `ALLOW_TTS_FALLBACK`    | Require `GEMINI_API_KEY` for Gemini 3.8 TTS                   | Use local Edge TTS (`am-ET-AmehaNeural`) if Gemini TTS is unavailable  |
| `ALLOW_MOTION_FALLBACK` | Require Wan 2.2 `.mp4` clips in `outputs/wan2_clips/`         | Use FFmpeg 24fps pan-and-zoom if Kaggle GPU fails or hits quota        |
| `ALLOW_MUSIC_FALLBACK`  | Require ACE-Step `.wav` at `outputs/audio/ace_step_score.wav` | Use clean local acoustic underscore if Kaggle/Colab GPU is unavailable |

---

## 2. Step-by-Step Run

### Step 1: Validate & Smoke Test API

```powershell
python -m pipeline.validator
python -m pipeline.providers.gemini --smoke
```

### Step 2: Generate Script Review, Narration & Keyframes

```powershell
python -m pipeline.01_script_storyboard
python -m pipeline.02_narration
python -m pipeline.03_keyframes
```

Outputs `outputs/keyframes/9_16/` and `outputs/keyframes/16_9/` (`10` PNGs each).

### Step 3: Kaggle GPU (Video & Music)

1. **Package keyframes:**
   ```powershell
   python -c "import zipfile, pathlib; zf=zipfile.ZipFile('outputs/heritage_keyframes.zip','w',zipfile.ZIP_DEFLATED); [zf.write(p, f'{r}/{p.name}') for r in ('9_16','16_9') for i in range(1,11) if (p:=pathlib.Path('outputs/keyframes')/r/f'shot_{i:02d}.png').exists()]; zf.close()"
   ```
2. **Video (`notebooks/wan2-1-i2v-kaggle-video.ipynb`):** Upload `outputs/heritage_keyframes.zip` as Kaggle dataset **`heritage-keyframes`**, set **GPU T4 x2** + **Internet On**, run **Save & Run All**, and copy `.mp4` clips into `outputs/wan2_clips/` (or set `ALLOW_MOTION_FALLBACK=true` in `.env`).
3. **Music (`notebooks/ace_step_music_kaggle.ipynb`):** Import notebook on Kaggle/Colab (**GPU T4 x2** + **Internet On**, no dataset needed), run all, and save your chosen `candidate_*.wav` as `outputs/audio/ace_step_score.wav`.

### Step 4: Assemble Both Master Films

```powershell
python -m pipeline.run
```

Exports `outputs/heritage_9_16.mp4`, `outputs/heritage_16_9.mp4`, thumbnails, and `runs.jsonl`.

### Step 5: Preview & Clean

```powershell
python app.py              # Launch Gradio showcase (local + public share link)
python -m pipeline.clean   # Clear generated outputs & runs.jsonl (keeps Kaggle inputs)
python -m pipeline.clean --all  # Clear all generated output(use this to re-generate new and fresh videos)
```

(Pass `--all` to `pipeline.clean` to wipe `outputs/` completely.)\_

---

## Project Layout

```text
.
├── assets/raw/                  # Personal photos and EthioCropAI screenshots
├── notebooks/                   # Kaggle/Colab notebooks (Wan 2.2 & ACE-Step 1.5)
├── pipeline/
│   ├── config.py                # .env loader and Settings dataclass
│   ├── helpers.py               # FFmpeg lookup, hashing, file utilities
│   ├── logger.py                # Structured JSONL logger (runs.jsonl)
│   ├── providers/
│   │   ├── gemini.py            # Gemini API client (retries, fallback, smoke test)
│   │   └── cloudflare.py        # Cloudflare Workers AI FLUX client
│   ├── validator.py             # Stage 0: Schema + 60-90s invariant check
│   ├── 01_script_storyboard.py  # Stage 1: Gemini script & translation check
│   ├── 02_narration.py          # Stage 2: Gemini Flash TTS narration stems
│   ├── 03_keyframes.py          # Stage 3: FLUX / uncropped ambient framing
│   ├── 04_moving_shots.py       # Stage 4: Wan 2.2 clip ingestion & grading
│   ├── 05_music.py              # Stage 5: ACE-Step 1.5 score mastering
│   ├── subtitles_generator.py   # RMS speech-aligned ASS subtitle generator
│   ├── 06_assemble.py           # Stage 6: Ducking, -14 LUFS, 9:16 & 16:9 export
│   └── run.py                   # Pipeline orchestrator
├── schema/storyboard.schema.json
├── storyboard.json              # Central contract for shots, timing, and text
├── .env.example
├── requirements.txt
└── app.py                       # Gradio showcase app

```

```

```
