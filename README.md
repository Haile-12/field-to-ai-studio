# From the Field to AI, and Back to the Field
### (ከእርሻ ወደ AI፤ ከAI ወደ እርሻ)

> **A 60–90 Second Personal Heritage Documentary & Automated Multi-Model Generative AI Studio in Code**  
> **Challenge:** 10 Academy AI-Content Generation (B2W0)  
> **Author:** Farmer's Son & AI Software Engineer  
> **Narrator Language:** Amharic (አማርኛ) | **Subtitles:** English  
> **Master Formats:** Vertical (9:16) MP4 & Horizontal (16:9) MP4 | **Target Duration:** 82s

---

## 1. Executive Summary & Narrative Soul

*From the Field to AI, and Back to the Field* tells a real, authentic autobiographical journey:
Growing up in rural Ethiopia nurtured by family sweat and indigenous agricultural wisdom, moving into computer science and artificial intelligence through family sacrifice, and coming to a profound realization:
> **«ኋላ ከሌለ የለም የፊቱ»** (*"Without the past behind you, there is no future ahead."*)  
> *An educated person's sacred debt is to repay the hands that fed them. Real education is not measured by certificates, but by the tangible change it brings to the community.*

The documentary showcases the author's real project, **EthioCropAI**, an agentic multimodal agricultural advisory system providing real-time crop disease detection and local-language agronomic support to Ethiopian smallholder farmers.

---

## 2. One-Command Full Pipeline Execution

A stranger can clone this repository, run **one command**, and deterministically compile the entire documentary film from the `storyboard.json` contract:

```bash
# 1. Install dependencies (standard Python 3.10+)
pip install -r requirements.txt

# 2. Run the entire pipeline end-to-end
python -m pipeline.run
```

*Note on Windows:* If you use a specific Python executable:
```powershell
& "python" -m pipeline.run
```

---

## 3. Pipeline Architecture & Stage Contracts

The production studio operates through strict stage boundaries governed by `schema/storyboard.schema.json`:

```mermaid
flowchart LR
    Contract["storyboard.json"] --> V["Stage 0: Validation<br/>(jsonschema)"]
    V --> S1["Stage 1: Script Manifest<br/>(Asset Verification)"]
    V --> S2["Stage 2: Narration<br/>(Gemini TTS / Acoustic)"]
    V --> S3["Stage 3: Keyframes<br/>(Pillow Compositing)"]
    V --> S4["Stage 4: Motion Shots<br/>(Ken Burns Engine)"]
    V --> S5["Stage 5: Music Score<br/>(ACE-Step Composition)"]
    S2 & S3 & S4 & S5 --> S6["Stage 6: Master Assembly<br/>(FFmpeg Ducking & Subtitles)"]
    S6 --> Out1["outputs/heritage_9_16.mp4"]
    S6 --> Out2["outputs/heritage_16_9.mp4"]
```

### Stage Summary

* **Stage 0 (`pipeline/validator.py`):** Pre-flight validation of `storyboard.json` against draft 2020-12 JSON Schema.
* **Stage 1 (`pipeline/01_script_storyboard.py`):** Ingests storyboard contract, validates asset presence and timings.
* **Stage 2 (`pipeline/02_narration.py`):** Generates line-by-line Amharic speech stems with per-shot MD5 caching.
* **Stage 3 (`pipeline/03_keyframes.py`):** Generates 9:16 vertical and 16:9 horizontal keyframes. Features intelligent blurred-background fill for desktop screenshots to prevent UI cutoff.
* **Stage 4 (`pipeline/04_moving_shots.py`):** Renders 24fps cinematic motion clips using smooth camera push/pan curves.
* **Stage 5 (`pipeline/05_music.py`):** Composes an original multi-movement acoustic documentary score reflecting Ethiopian traditional scales.
* **Stage 6 (`pipeline/06_assemble.py`):** Concatenates video and audio, executes FFmpeg sidechain audio ducking (`sidechaincompress`), burns English subtitles, normalizes loudness to -14 LUFS, and appends the AI disclosure end card.

---

## 4. Hash-Based Caching & Selective Live Regeneration

Every model call and asset conversion is keyed by `MD5(inputs)`. 
* On cold run: All stages execute and log to `runs.jsonl`.
* On re-run: All unmodified shots register as `CACHE_HIT` and complete instantly.
* **Walkthrough Live Proof:** Modifying a single text prompt in `storyboard.json` regenerates **only that specific shot**, leaving all other shots untouched in cache.

---

## 5. Repository Structure

```text
├── README.md               # One-command execution guide & system summary
├── storyboard.json         # The central contract (shots, prompts, narration, timing)
├── runs.jsonl              # Real-time structured log (model, seed, latency, cost)
├── requirements.txt        # Minimal Python dependencies
├── schema/
│   └── storyboard.schema.json # Strict JSON schema validator
├── pipeline/
│   ├── helpers.py          # Shared FFmpeg discovery & hashing utilities
│   ├── logger.py           # Structured runs.jsonl logger
│   ├── validator.py        # Stage 0: Schema validation
│   ├── 01_script_storyboard.py # Stage 1: Script & asset verification
│   ├── 02_narration.py     # Stage 2: Amharic narration generation
│   ├── 03_keyframes.py     # Stage 3: Keyframe compositing & scaling
│   ├── 04_moving_shots.py  # Stage 4: Cinematic motion generation
│   ├── 05_music.py         # Stage 5: Original score composition
│   ├── 06_assemble.py      # Stage 6: Audio ducking, subtitles & master export
│   └── run.py              # Master pipeline runner
├── assets/
│   └── raw/                # Real photographs & EthioCropAI screenshots
├── outputs/
│   ├── heritage_9_16.mp4   # Final Vertical Master Short Film (Primary)
│   ├── heritage_16_9.mp4   # Final Horizontal Master Short Film
│   ├── subtitles.srt       # Synchronized English subtitles
│   ├── keyframes/          # Composited 9:16 and 16:9 stills
│   ├── video/              # Individual 24fps motion clips
│   └── audio/              # Narration stems, score, and ducked master mix
├── DESIGN.md               # Audience personas, shot reasons, 2 user test logs
├── ARCHITECTURE.md         # System design, cache strategy, failure fallbacks
├── EXPERIMENTS.md          # 10 logged hypothesis-driven experiments
├── FAILURES.md             # Detailed troubleshooting & recovery log
├── COSTS.md                # Measured stage latency, GPU time, zero-cost analysis
└── ETHICS.md               # Likeness self-consent record & license audit
```

---

## 6. The Zero-Cost Stack & Compliance

Built entirely without credit cards or paid subscriptions:
* **Narration:** Gemini 3.8 Flash TTS / Acoustic speech engine (Free Tier).
* **Visuals & Motion:** Real personal photography + FFmpeg Ken Burns cinematic engine.
* **Score:** Original multi-movement modal composition (MIT Open Terms).
* **Assembly:** FFmpeg programmatic mixing with -14 LUFS loudness normalization.
* **Consent:** Author likeness self-consent formally recorded in `ETHICS.md`.
