# Project Report: The Heritage Short — *From the Field to AI, and Back to the Field*

**Author:** Haile Tassew  
**Repository:** `https://github.com/Haile-12/field-to-ai-studio`  
**Final Master Runtime:** `86.43s` (10 shots, exported in `9:16` vertical and `16:9` horizontal MP4)  
**Total Out-of-Pocket Spend:** `$0.00`

---

## 1. What We Set Out to Make and For Whom

This project is an **86.43-second autobiographical short documentary** (*«ከእርሻ ወደ AI፤ ከAI ወደ እርሻ»* — *From the Field to AI, and Back to the Field*) built by a software/AI studio pipeline in code rather than by hand in a GUI editor.

### Target Audience & Narrative Intent
- **Primary Audience:**
  1. **Ethiopian smallholder farming families** who sacrificed to educate their children and deserve to see their labor honored.
  2. **Young Ethiopian and African software/AI developers** deciding whether to build generic overseas CRUD apps or apply AI to local challenges like agriculture and food security.
  3. **Technical reviewers** evaluating pipeline reproducibility, schema contracts, caching, failure recovery, and honest measurement.
- **Core Thesis:** Grounded in the Ethiopian proverb **«ኋላ ከሌለ የለም የፊቱ»** (*"Without the past behind you, there is no future ahead"*), the film traces Haile Tassew's real path from rural Ethiopian farmland, through computer science and AI engineering, back to serving farmers with **EthioCropAI** (leaf disease detection and soil/climate agronomic guidance).
- **Authenticity Rule:** Every personal photograph and EthioCropAI interface capture in `assets/raw/` is Haile Tassew's own real work (`ETHICS.md`). No synthetic faces or fabricated deployment claims are used.

---

## 2. System Architecture & Reproducibility

The pipeline is structured around a single central contract (`storyboard.json`) validated before every run against `schema/storyboard.schema.json`:

1. **Configuration & Secret Isolation (`pipeline/config.py`, `.env`, `.env.example`):**
   - All API keys (`GEMINI_API_KEY`, optional `CLOUDFLARE_*`), endpoints (`GEMINI_BASE_URL`, `CLOUDFLARE_BASE_URL`), model IDs, timeouts (`API_TIMEOUT_SEC`, `API_MAX_RETRIES`), and explicit fallback gates (`ALLOW_TTS_FALLBACK`, `ALLOW_MOTION_FALLBACK`, `ALLOW_MUSIC_FALLBACK`) are loaded from `.env` via `python-dotenv`. `.env`, `.venv/`, `outputs/`, and `.gradio/` are excluded in `.gitignore`.
2. **Modular Provider Clients (`pipeline/providers/`):**
   - `pipeline/providers/gemini.py`: Handles Gemini text/translation review, Gemini Flash TTS synthesis, `ListModels` inspection, and live `--smoke` testing with exponential backoff retries (`429`/`5xx`).
   - `pipeline/providers/cloudflare.py`: Handles Cloudflare Workers AI FLUX requests for any shot marked `use_flux: true`.
3. **Seven Isolated Stages (`pipeline/`):**
   - **Stage 0 (`validator.py`):** Validates `storyboard.json` against `schema/storyboard.schema.json`, enforces `60 <= total_duration <= 90`, and verifies every `source_asset` exists on disk (`9.0–15.0 ms`).
   - **Stage 1 (`01_script_storyboard.py`):** Calls Gemini text API (`gemini-3.8-flash` with fallback to `gemini-flash-lite-latest`) to review pacing and verify Amharic-to-English subtitle alignment (`4.99 s + 4.60 s`), caching output by MD5 hash.
   - **Stage 2 (`02_narration.py`):** Synthesizes pure-Amharic narration via `gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts` in a single continuous take (`31.51 s`), trims post-speech noise safely via `_detect_safe_end()`, finds paragraph breaks via global dynamic programming (`_find_pause_boundaries()`), updates `storyboard.json` timestamps (`86.43 s`), and slices into `shot_01.wav`–`shot_10.wav`.
   - **Stage 3 (`03_keyframes.py`):** Renders dimension-aware keyframes into separate `outputs/keyframes/9_16/` (`1080x1920`) and `outputs/keyframes/16_9/` (`1920x1080`) directories (`~185 ms/image`).
   - **Stage 4 (`04_moving_shots.py`):** Ingests Kaggle `Wan 2.2 TI2V-5B` clips from `outputs/wan2_clips/` when present, or runs 24fps FFmpeg motion (`ffmpeg-zoompan-fallback`) when `ALLOW_MOTION_FALLBACK=true` (`~1.96 s/clip`).
   - **Stage 5 (`05_music.py`):** Masters the **ACE-Step 1.5** score (`outputs/audio/ace_step_score.wav`, selected from 3 Kaggle candidates) to `-18 LUFS` stereo with smooth fade-in/fade-out (`1.52 s`).
   - **Stage 6 (`06_assemble.py` & `subtitles_generator.py`):** Generates RMS speech-synchronized `.ass` English subtitles (`_get_speech_window()`), ducks music under narration via FFmpeg `sidechaincompress` (`threshold=0.024`, `ratio=6.0`, `attack=160`, `release=850`), normalizes to `-14 LUFS` EBU R128 (`loudnorm`), and exports `outputs/heritage_9_16.mp4` (`50.26 s`), `outputs/heritage_16_9.mp4` (`36.69 s`), and thumbnails.
4. **One-Command Execution & Clean Reset:**
   - `python -m pipeline.run` (or `make film`) executes Stages 0–6 end-to-end (`214.60 s` cold run) and logs every call to `runs.jsonl`.
   - `python -m pipeline.clean` clears `runs.jsonl` and generated artifacts while preserving Kaggle assets (`ace_step_score.wav`, `candidate_*.wav`, `wan2_clips/`, `heritage_keyframes.zip`).

---

## 3. What We Learned From Audience Testing (`DESIGN.md`)

1. **Test 1 — Audio-Only Radio Cut (3 listeners):**
   - Listeners responded strongly to the proverb «ኋላ ከሌለ የለም የፊቱ», but felt the opening jumped in too quickly and that early drafts described AI too abstractly.
   - **Change made:** Added the personal village opening (*"My life begins in this small village"*) to Shot 01 and grounded Shots 06–08 concretely in EthioCropAI's crop-leaf diagnosis and soil dashboard.
2. **Test 2 — Near-Final Video Cut (3 viewers):**
   - Viewers noticed wide EthioCropAI UI screenshots were cropped in `9:16`, portrait photos appeared as narrow vertical strips in `16:9`, and per-shot TTS calls had noticeable tone shifts and English pronunciation glitches.
   - **Change made:** Split keyframes into `9_16/` and `16_9/` with dimension-aware framing (`03_keyframes.py`), switched Stage 2 to unified single-take pure-Amharic TTS (`02_narration.py`), and aligned `.ass` subtitles directly to each stem's RMS speech window (`subtitles_generator.py`).

---

## 4. Hardest Technical Problems and How We Solved Them

### A. Amharic TTS Voice Drift, English Glitches, and Tail Clipping
- **Problem:** Calling `gemini-3.8-flash-tts` separately per shot produced mismatched tones (especially when shots 08–10 hit `429` and fell back to `gemini-3.8-flash-lite-tts`), Latin tokens (`AI`, `EthioCropAI`) caused English accent switching, aggressive `-38dB` `silenceremove` clipped the final Amharic words, and greedy pause splitting drifted out of sync with subtitles.
- **Solution:**
  1. Rewrote `AI` and `EthioCropAI` in pure Amharic/Ge'ez script (`ኢትዮ ክሮፕ ኤ አይ`, `ዘመናዊ ቴክኖሎጂ`) in `storyboard.json`.
  2. Refactored Stage 2 (`02_narration.py`) to synthesize the entire script in **one continuous take**, replaced `-38dB` `silenceremove` with `_detect_safe_end()` + `+0.40 s` clean tail padding, and implemented global dynamic programming (`_find_pause_boundaries()`) weighting both silence duration and character-share timing.

### B. Kaggle GPU Memory & Quota Exhaustion (`Wan 2.2 TI2V-5B` & `ACE-Step 1.5`)
- **Problem:** On Kaggle `2x T4` (~29 GB system RAM, 15 GB VRAM/GPU), loading `Wan2.2-TI2V-5B-Diffusers` alongside the ~11 GB `UMT5-XXL` text encoder exhausted system RAM/VRAM, and `/kaggle/working` filled with Hugging Face caches.
- **Solution:**
  1. Updated `notebooks/wan2-1-i2v-kaggle-video.ipynb` to cache in `/kaggle/tmp`, use `enable_sequential_cpu_offload()`, pre-encode prompts and unload `pipe.text_encoder = None` before diffusion (~11 GB RAM freed), and write atomically via `.tmp.mp4` -> `os.replace` with `RESUME_SKIP` checkpointing.
  2. When Kaggle GPU quota blocked completing all 20 Wan 2.2 clips, enabled `ALLOW_MOTION_FALLBACK=true` in `.env` so Stage 4 rendered 24fps FFmpeg motion cleanly (explicitly permitted by Page 3 of the brief and logged honestly in `runs.jsonl`).
  3. Ran `notebooks/ace_step_music_kaggle.ipynb` on a fresh Kaggle account, generating 3 `86.0s` candidates (`candidate_1.wav` MD5 `d0fa7f439688`, `candidate_2` `7320ee83c2ad`, `candidate_3` `f83ae4d17cff`) and selecting `candidate_1.wav` (gentlest RMS `17843.6`) as `outputs/audio/ace_step_score.wav`.

### C. `9:16` vs `16:9` Aspect-Ratio Cropping
- **Problem:** A single framing rule either cropped UI sidebars in `9:16` or left narrow portrait strips in `16:9`.
- **Solution:** Separated `outputs/keyframes/9_16/` and `outputs/keyframes/16_9/` in `03_keyframes.py`, applying ambient full-width fit for UI shots in `9:16` and upper-third subject-biased cover framing (`y_bias=0.28`) for portraits in `16:9`.

---

## 5. Suggested Practices Tested Honestly

- **Practice that beat our instinct:** *Schema-first `storyboard.json` + MD5 input-hash caching.* Treating the JSON contract as the single source of truth felt heavy early on, but made it effortless to re-time all 10 shots after unified TTS slicing and regenerate only affected artifacts without touching cached stages.
- **Practice that did not work as expected:** *Generating TTS narration independently per shot.* Although per-shot calls looked cleaner for caching, they broke storytelling prosody and voice consistency across cuts. Generating one unified take and slicing at DP-selected paragraph silences solved both quality and per-shot modularity.

---

## 6. Ceiling Work & What We Would Build Next

- **Ceiling Work Delivered:**
  - **Interactive Gradio 6.0 Studio (`app.py`):** 5-tab showcase and control panel with live KPI status cards, screening layout switcher (`Side-by-Side`, `9:16`, `16:9`), shot-by-shot preview + live `storyboard.json` editor, stem players, and filterable `runs.jsonl` telemetry.
  - **Live Model Probe (`python -m pipeline.providers.gemini --smoke`):** Verified live endpoint availability across `gemini-3.8-flash` (`ReadTimeout`), `gemini-3.7-flash` (`503`), `gemini-flash-lite-latest` (`200 OK`), `gemini-3.8-flash-tts` (`200 OK`), and `gemini-3.8-flash-lite-tts` (`200 OK`).
  - **Crash-Proof Multi-Account Kaggle Notebooks:** Atomic `.tmp` writes, `/kaggle/tmp` cache isolation, and username-agnostic `/kaggle/input` auto-discovery.
- **What We Would Build Next:**
  - Run `Wan 2.2 TI2V-5B` on a higher-RAM GPU (`A100` / `L4`) selectively for scenic nature shots (`shot_01`, `shot_02`, `shot_10`) while keeping crisp FFmpeg motion on EthioCropAI UI screens (`shot_06`–`shot_08`).
  - Add an Afaan Oromo and Tigrinya narration track alongside Amharic to test multilingual TTS prosody across Ethiopian languages.
