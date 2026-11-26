# The Heritage Short: From the Field to AI, and Back to the Field

Automated multi-stage video pipeline that turns a JSON storyboard (`storyboard.json`) and personal source assets into an 81.2-second documentary in `9:16` (vertical) and `16:9` (horizontal) formats, narrated in Amharic with speech-synchronized English subtitles, ducked music, and an AI disclosure overlay.

## Studio Showcase (`app.py`)

![The Heritage Short Gradio Studio](assets/docs/studio_ui.jpg)

## Technology Stack

| Stage                          | Technology                                    | Environment                                              |
| ------------------------------ | --------------------------------------------- | -------------------------------------------------------- |
| Script & storyboard review     | Gemini 3.8 Flash / `gemini-flash-lite-latest` | Gemini API                                               |
| Amharic translation check      | `gemini-flash-lite-latest`                    | Gemini API                                               |
| Narration                      | `gemini-3.8-flash-tts`                        | Gemini API                                               |
| Keyframes (synthetic scenes)   | FLUX.1 schnell / FLUX.2 klein                 | Cloudflare Workers AI                                    |
| Keyframe framing (real photos) | Pillow (uncropped ambient fit)                | Local Python                                             |
| Moving shots                   | Wan 2.2 TI2V-5B / HunyuanVideo 1.5            | Kaggle GPU (`notebooks/wan2-1-i2v-kaggle-video.ipynb`)   |
| Original music                 | ACE-Step 1.5                                  | Kaggle / Colab (`notebooks/ace_step_music_kaggle.ipynb`) |
| Assembly, ducking & export     | FFmpeg                                        | Local Windows / Linux                                    |
| Showcase UI                    | Gradio                                        | `app.py` / Hugging Face Spaces                           |

## Prerequisites

- Python 3.11+
- Git
- Google AI Studio API key (`GEMINI_API_KEY`)
- Kaggle account with phone verification (for `2x T4` GPU notebooks)
- Optional: Cloudflare account (`CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`) for FLUX keyframe generation

## 1. Installation

Clone the repository, create a virtual environment, and install dependencies:

```powershell
git clone <your-repo-url>
cd the-heritage-short
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Configuration (`.env`)

Copy the example environment file and fill in your credentials:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```env
# Google Gemini API (required for Stages 1 and 2)
GEMINI_API_KEY=your_google_ai_studio_key
GEMINI_TEXT_MODEL=gemini-3.8-flash
GEMINI_TRANSLATE_MODEL=gemini-flash-lite-latest
GEMINI_TTS_MODEL=gemini-3.8-flash-tts
GEMINI_TTS_VOICE=Charon

# Cloudflare Workers AI (optional, used only for shots with "use_flux": true)
CLOUDFLARE_ACCOUNT_ID=
CLOUDFLARE_API_TOKEN=
CLOUDFLARE_FLUX_MODEL=@cf/black-forest-labs/flux-1-schnell

# Paths for Kaggle GPU outputs (required for Stages 4 and 5)
WAN2_VIDEO_DIR=outputs/wan2_clips
ACESTEP_AUDIO_PATH=outputs/audio/ace_step_score.wav

# Strict mode by default: fail fast if cloud/GPU outputs are missing
ALLOW_TTS_FALLBACK=false
ALLOW_MOTION_FALLBACK=false
```

Never commit `.env` (it is listed in `.gitignore`).

## 3. Step-by-Step Execution

### Step 1: Validate the Storyboard & Test API Connectivity

Verify `storyboard.json` against `schema/storyboard.schema.json` and test your Gemini API key:

```powershell
python -m pipeline.validator
python -m pipeline.providers.gemini --smoke
```

### Step 2: Generate Script Review, Narration, and Keyframes (Stages 1–3)

```powershell
python -m pipeline.01_script_storyboard
python -m pipeline.02_narration
python -m pipeline.03_keyframes
```

This creates:

- `outputs/audio/shot_01.wav` through `shot_10.wav` (via `gemini-3.8-flash-tts`)
- `outputs/keyframes/shot_01_9_16.png` through `shot_10_16_9.png`

### Step 3: Generate Moving Shots & Music on Kaggle GPU

#### A. What to Prepare and Upload

1. Ensure Stage 3 has generated `outputs/keyframes/9_16/shot_01.png`–`shot_10.png` and `outputs/keyframes/16_9/shot_01.png`–`shot_10.png`, then package them into a single zip preserving both folders (`outputs/heritage_keyframes.zip`):
   ```powershell
   python -c "import zipfile, pathlib; zf=zipfile.ZipFile('outputs/heritage_keyframes.zip','w',zipfile.ZIP_DEFLATED); [zf.write(p, f'{r}/{p.name}') for r in ('9_16','16_9') for i in range(1,11) if (p:=pathlib.Path('outputs/keyframes')/r/f'shot_{i:02d}.png').exists()]; zf.close()"
   ```
2. On Kaggle (requires phone verification for free ~30 GPU hours/week):
   - Go to **Datasets -> New Dataset**, name it **`heritage-keyframes`**, upload **`outputs/heritage_keyframes.zip`**, and click **Create** (Kaggle extracts it while keeping the `9_16/` and `16_9/` folders intact).
   - Go to **Code -> New Notebook -> File -> Import Notebook** and import `notebooks/wan2-1-i2v-kaggle-video.ipynb`.
   - Repeat to import `notebooks/ace_step_music_kaggle.ipynb` into a second notebook (no dataset needed for music).

#### B. Kaggle Notebook Settings (Both Notebooks)

In the right-hand **Notebook Settings** panel:

- **Accelerator:** Select **`GPU T4 x2`** (or `P100` for ACE-Step 1.5).
- **Internet:** Switch **On** (needed for `pip install` and downloading model weights from Hugging Face).
- **Input Data (Wan 2.2 notebook only):** Click **Add Input -> Datasets -> `heritage-keyframes`** so the images mount at `/kaggle/input/heritage-keyframes`.

#### C. Run and Save Outputs on Kaggle

1. Click **Save Version -> Save & Run All (Commit)** (recommended over interactive run so Kaggle keeps running and saves outputs if your browser disconnects).
2. **Wan 2.2 (`wan2_1_i2v_kaggle.ipynb`):**
   - Generates 24 fps clips in `/kaggle/working/clips/` named `clip_shot_01_9_16.mp4` … `clip_shot_10_9_16.mp4`.
   - Open the finished notebook version's **Output** tab and download the `/kaggle/working/clips/` files.
3. **ACE-Step 1.5 (`ace_step_music_kaggle.ipynb`):**
   - Generates 3 score candidates (`candidate_1.wav`, `candidate_2.wav`, `candidate_3.wav`).
   - Open the **Output** tab, listen to all three, and download your favorite.

#### D. Place Kaggle Outputs Into This Project

1. Copy the downloaded Wan 2.2 MP4 clips into:
   ```text
   outputs/wan2_clips/
   ```
   (Keep filenames such as `clip_shot_01_9_16.mp4` or `shot_01_9_16.mp4`.)
2. Copy your chosen ACE-Step 1.5 WAV track to:
   ```text
   outputs/audio/ace_step_score.wav
   ```

_(If you only want to test local assembly before running Kaggle Wan 2.2, set `ALLOW_MOTION_FALLBACK=true` in `.env`.)_

### Step 4: Assemble & Preview in This App

Run the full pipeline from your terminal (cached Stages 0–3 are skipped automatically; Stages 4–6 ingest your Kaggle clips and music, duck audio to `-14 LUFS`, burn subtitles, and export both aspect ratios):

```powershell
python -m pipeline.run
```

Or do it directly inside the Gradio UI:

1. Launch `python app.py` and open the local URL (`http://127.0.0.1:7860`) or the printed `*.gradio.live` public link.
2. Check the **Kaggle GPU Assets** status card at the top (or click **Refresh Studio Status**) to confirm all `10/10 Wan 2.2` clips and `Score OK` are detected.
3. Go to **Pipeline Console & Telemetry**, select **`Run Full Pipeline`**, and click **Execute**.
4. Once finished, click **Refresh Studio Status** and open **Film Screening** to watch `heritage_9_16.mp4` and `heritage_16_9.mp4`.

### Step 5: Launch the Showcase UI

```powershell
python app.py
```

### Makefile Shortcuts

```powershell
make validate   # Validate storyboard.json
make film       # Run python -m pipeline.run via .venv
make showcase   # Launch Gradio showcase
make clean      # Remove outputs/ and runs.jsonl
```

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
