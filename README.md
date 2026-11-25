# From the Field to AI, and Back to the Field
### (ከእርሻ ወደ AI፤ ከAI ወደ እርሻ)

> **A 60–90 Second Personal Heritage Documentary & Automated Multi-Model Generative AI Studio in Code**  
> **Challenge:** 10 Academy AI-Content Generation (B2W0)  
> **Author:** Farmer's Son & AI Software Engineer  
> **Narrator Language:** Amharic (አማርኛ) | **Subtitles:** English  
> **Master Formats:** Vertical (9:16) MP4 & Horizontal (16:9) MP4 | **Duration:** ~97s (with animated title & outro)

---

## 1. Executive Summary & Narrative Soul

*From the Field to AI, and Back to the Field* tells a real, authentic autobiographical journey:
Growing up in rural Ethiopia nurtured by family sweat and indigenous agricultural wisdom, moving into computer science and artificial intelligence through family sacrifice, and coming to a profound realization:
> **«ኋላ ከሌለ የለም የፊቱ»** (*"Without the past behind you, there is no future ahead."*)  
> *An educated person's sacred debt is to repay the hands that fed them. Real education is not measured by certificates, but by the tangible change it brings to the community.*

The documentary showcases the author's real project, **EthioCropAI**, an agentic multimodal agricultural advisory system providing real-time crop disease detection and local-language agronomic support to Ethiopian smallholder farmers.

---

## 2. Recommended Technology Stack (Assignment Specification)

The studio pipeline strictly adheres to the technologies specified in the assignment documentation:

| Production Stage | Required / Recommended Technology | Execution Environment | Repository Implementation |
|---|---|---|---|
| **Coding Agent** | Antigravity CLI (`agy`) or OpenCode | Windows Development Environment | Google Antigravity Agentic Studio |
| **Script & Storyboard** | Gemini 3.8 Flash / Flash-Lite | Gemini API (Google AI Studio) | `pipeline/gemini_service.py` & `storyboard.json` |
| **Amharic Translation** | Gemini 3.8 Flash / Flash-Lite | Gemini API (Google AI Studio) | `pipeline/gemini_service.py` |
| **Narration** | Gemini 3.8 Flash TTS | Gemini API (130+ languages incl. Amharic) | `pipeline/02_narration.py` (Gemini Flash TTS + Edge TTS fallback) |
| **Keyframes** | FLUX.2 klein or FLUX.1 schnell | Cloudflare Workers AI | `pipeline/flux_keyframes.py` + `pipeline/03_keyframes.py` |
| **Image-to-Video** | Wan 2.2 TI2V-5B (Image-to-Video) | Kaggle GPU Notebook (2× T4 / A100) | `notebooks/wan2_1_i2v_kaggle.ipynb` |
| **Alternative Video** | HunyuanVideo 1.5 | Kaggle GPU Notebook | Documented in `notebooks/wan2_1_i2v_kaggle.ipynb` |
| **Original Music** | ACE-Step 1.5 | Kaggle or Google Colab | `notebooks/ace_step_music_kaggle.ipynb` + `pipeline/05_music.py` |
| **Assembly & Editing** | FFmpeg (x264, loudnorm, sidechain) | Local Windows Machine | `pipeline/06_assemble.py` |
| **Film Showcase** | Hugging Face Gradio Space | Hugging Face Spaces | `app.py` |

---

## 3. One-Command Full Pipeline Execution

A stranger can clone this repository, run **one command**, and deterministically compile the entire documentary film from the `storyboard.json` contract:

```bash
# 1. Install dependencies (Python 3.10+)
pip install -r requirements.txt

# 2. Run the entire studio pipeline end-to-end
make film
# or:
python -m pipeline.run
```

To run the interactive web showcase locally or deploy to Hugging Face Spaces:
```bash
python app.py
```

---

## 4. Pipeline Architecture & Stage Contracts

The production studio operates through strict stage boundaries governed by `schema/storyboard.schema.json`:

```mermaid
flowchart LR
    Contract["storyboard.json"] --> V["Stage 0: Validation<br/>(jsonschema)"]
    V --> S1["Stage 1: Script Manifest<br/>(Asset Verification)"]
    V --> S2["Stage 2: Narration<br/>(Gemini TTS / AmehaNeural)"]
    V --> S3["Stage 3: Keyframes<br/>(FLUX / Smart Full-Bleed)"]
    V --> S4["Stage 4: Moving Shots<br/>(Wan 2.2 / Flicker-Free Ken Burns)"]
    V --> S5["Stage 5: Music Score<br/>(ACE-Step / Acoustic Krar+Washint)"]
    S2 & S3 & S4 & S5 --> S6["Stage 6: Master Assembly<br/>(FFmpeg Sidechain Ducking, \\kf Subtitles & End Card)"]
    S6 --> Out1["outputs/heritage_9_16.mp4"]
    S6 --> Out2["outputs/heritage_16_9.mp4"]
    S6 --> Thumb1["outputs/thumbnail_9_16.jpg"]
    S6 --> Thumb2["outputs/thumbnail_16_9.jpg"]
```

### Stage Breakdown

* **Stage 0 (`pipeline/validator.py`):** Pre-flight validation of `storyboard.json` against draft 2020-12 JSON Schema.
* **Stage 1 (`pipeline/01_script_storyboard.py`):** Ingests storyboard contract, validates asset presence and mathematical timings.
* **Stage 2 (`pipeline/02_narration.py`):** Generates line-by-line Amharic speech stems using Gemini 3.8 Flash TTS / `am-ET-AmehaNeural` male voice. Never hard-cuts speech mid-sentence.
* **Stage 3 (`pipeline/03_keyframes.py` & `pipeline/flux_keyframes.py`):** Generates 9:16 vertical and 16:9 horizontal keyframes. Features smart full-bleed composition so landscape fields show full width and application screenshots show full diagnostic readouts without cropping.
* **Stage 4 (`pipeline/04_moving_shots.py`):** Renders 24fps cinematic camera motion oversampled at 2× canvas size to eliminate sub-pixel vibration, graded with warm documentary tones and film grain.
* **Stage 5 (`pipeline/05_music.py`):** Composes an original multi-movement acoustic documentary score featuring traditional Ethiopian Krar and Washint flute without ambient noise or bird chirps.
* **Stage 6 (`pipeline/06_assemble.py`):** Concatenates video and audio with 3s intro title card and 4s AI disclosure outro, executes sidechain audio ducking (`sidechaincompress` at -12dB under speech), burns dynamic typewriter subtitles (`\kf` fill sweeps), normalizes loudness to -14 LUFS, and outputs high-impact thumbnails.

---

## 5. Hash-Based Caching & Selective Live Regeneration

Every model call and asset conversion is keyed by `MD5(inputs)`. 
* On cold run: All stages execute and log to `runs.jsonl`.
* On re-run: All unmodified shots register as `CACHE_HIT` and complete in sub-milliseconds.
* **Walkthrough Live Proof:** Modifying a single sentence or prompt in `storyboard.json` regenerates **only that specific shot**, leaving all other shots untouched in cache.

---

## 6. Repository Structure

```text
├── README.md               # One-command execution guide & system summary
├── Makefile                # make film, make validate, make showcase, make clean
├── app.py                  # Hugging Face Gradio Space web showcase
├── storyboard.json         # The central contract (shots, prompts, narration, timing)
├── runs.jsonl              # Real-time structured log (model, seed, latency, cost)
├── requirements.txt        # Python dependencies
├── schema/
│   └── storyboard.schema.json # Strict JSON schema validator
├── pipeline/
│   ├── helpers.py          # Shared FFmpeg discovery & hashing utilities
│   ├── logger.py           # Structured runs.jsonl logger
│   ├── validator.py        # Stage 0: Schema validation
│   ├── gemini_service.py   # Gemini API integration (Text & TTS)
│   ├── flux_keyframes.py   # Cloudflare Workers AI FLUX generator
│   ├── 01_script_storyboard.py # Stage 1: Script & asset verification
│   ├── 02_narration.py     # Stage 2: Amharic narration generation
│   ├── 03_keyframes.py     # Stage 3: Keyframe compositing & scaling
│   ├── 04_moving_shots.py  # Stage 4: Cinematic motion generation
│   ├── 05_music.py         # Stage 5: Original score composition
│   ├── 06_assemble.py      # Stage 6: Assembly, ducking, subtitles & thumbnails
│   ├── subtitles_generator.py # Enhanced \kf typewriter ASS generator
│   └── run.py              # Master pipeline runner
├── notebooks/
│   ├── wan2_1_i2v_kaggle.ipynb     # Wan 2.2 TI2V-5B & HunyuanVideo 1.5 Kaggle notebook
│   └── ace_step_music_kaggle.ipynb # ACE-Step 1.5 music Kaggle/Colab notebook
├── assets/
│   └── raw/                # 11 real authentic personal photographs
├── outputs/
│   ├── heritage_9_16.mp4   # Final 9:16 master cut with burned subtitles
│   ├── heritage_16_9.mp4   # Final 16:9 master cut with burned subtitles
│   ├── thumbnail_9_16.jpg  # Vertical thumbnail
│   ├── thumbnail_16_9.jpg  # Horizontal thumbnail
│   ├── audio/              # Master audio, ducked score, narration stems
│   ├── keyframes/          # Composited full-bleed keyframes
│   └── video/              # 24fps motion clips
├── DESIGN.md               # Audience personas, two user test logs, shot justifications
├── ARCHITECTURE.md         # Stage contracts, hashing strategy, failure fallbacks
├── EXPERIMENTS.md          # 10 hypothesis-driven experiments
├── FAILURES.md             # 6 technical failures, root causes & resolutions
├── COSTS.md                # Zero-cost breakdown, GPU minutes, commercial equivalent
├── ETHICS.md               # Explicit self-consent, AI disclosure, licensing
└── REPORT.md               # Complete written engineering report
```

---

## 7. Rubric & Evaluation Compliance

| Assessment Criterion | Target | Verification Evidence |
|---|---|---|
| **Software Engineering (20 pts)** | Validated schema, stage boundaries, caching, no secrets | `schema/`, `pipeline/`, `storyboard.json`, `runs.jsonl`, `Makefile` |
| **Documentation (10 pts)** | Clear README & comprehensive ARCHITECTURE | `README.md`, `ARCHITECTURE.md` |
| **Design Thinking (10 pts)** | Audience intent & two user test logs with changes | `DESIGN.md` (Radio Cut & Near-Final Cut logs) |
| **Experimentation (10 pts)** | 10 hypothesis-driven experiments | `EXPERIMENTS.md` (10 documented experiments) |
| **Troubleshooting (10 pts)** | Real blockers and workarounds documented | `FAILURES.md` (6 real failure cases & fixes) |
| **Measurement (5 pts)** | Latency, GPU minutes, list-price equivalent | `COSTS.md` (measured across stages) |
| **Consent & Ethics (5 pts)** | Zero-tolerance consent gate, licenses, labeling | `ETHICS.md` (signed self-consent & AI disclosure) |
| **Report (30 pts)** | Reflection, suggested practices, curiosity beyond floor | `REPORT.md` |
| **Assignment 2 (100 pts)** | 60–90s films (9:16 & 16:9), walkthrough video, public post | `outputs/heritage_9_16.mp4`, `outputs/heritage_16_9.mp4` |
