# Failures and Resolutions

1. **Kaggle GPU session timeouts, disconnects, and free-tier limits on Wan 2.2 / ACE-Step 1.5**
   - _Cause:_ Generating 10+ Wan 2.2 TI2V-5B clips on Kaggle `2x T4` hits session timeouts, VRAM pressure, or account GPU quota mid-batch, and `/kaggle/working` disk fills up if Hugging Face caches are stored there.
   - _Fix:_ Routed all Hugging Face, Torch, and pip caches to `/kaggle/tmp`, enabtell me led `enable_model_cpu_offload()` + VAE tiling/slicing + `torch.cuda.empty_cache()` after every clip, wrote outputs atomically via `.tmp.mp4` -> `os.replace` so crashes never leave corrupt files, and added `find_existing_checkpoint()` + `detect_keyframes_dir()` in `notebooks/wan2-1-i2v-kaggle-video.ipynb` (and `RESUME_SKIP` in `notebooks/ace_step_music_kaggle.ipynb`) so re-running or continuing on a fresh Kaggle account resumes from the exact point of failure.

2. **Gemini 3.8 Flash `503`/`ReadTimeout` and `gemini-3.8-flash-tts` `429` quota + trailing audio spike**
   - _Cause:_ Live smoke tests showed `gemini-3.8-flash` timing out (`ReadTimeout`) and `gemini-3.8-flash-lite` returning `404` on `v1beta`; `gemini-3.8-flash-tts` also hit `429` under rapid batching and produced a brief `9211.6` RMS noise spike at `86.0s` after speech ended.
   - _Fix:_ Added automatic fallback to `gemini-flash-lite-latest` for text and `gemini-3.8-flash-lite-tts` for TTS in `pipeline/providers/gemini.py`, removed English tokens from Amharic narration lines in `storyboard.json` to prevent accent switching, and trimmed the trailing noise spike cleanly at `85.80s` with a `0.15s` fade-out.

3. **Kaggle CPU RAM & GPU VRAM exhaustion loading `Wan2.2-TI2V-5B-Diffusers`**
   - _Cause:_ Loading the 5B diffusion transformer alongside the UMT5-XXL text encoder (~11 GB) and 3D VAE exceeded Kaggle's ~29 GB system RAM and 15 GB T4 VRAM under `enable_model_cpu_offload()`.
   - _Fix:_ Switched to `enable_sequential_cpu_offload()` in `notebooks/wan2-1-i2v-kaggle-video.ipynb`, pre-encoded all 10 `SHOT_PROMPTS` into CPU tensors, unloaded `pipe.text_encoder = None` + `gc.collect()` before diffusion to reclaim ~11 GB of CPU RAM, and tuned generation to `21` frames / `18` steps.
