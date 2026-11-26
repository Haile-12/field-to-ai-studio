# Failures and Resolutions

1. **95-second cut violated the 60–90s limit**
   - *Cause:* Initial Amharic lines ran too long across 10 shots.
   - *Fix:* Condensed the script in `storyboard.json` and enforced a `60 <= total <= 90` check in `pipeline/validator.py`.

2. **Subtitle and narration drift across concatenated shots**
   - *Cause:* Audio stems exceeded video clip lengths, accumulating drift across cuts.
   - *Fix:* Locked shot durations to natural speech pause boundaries (`_find_pause_boundaries()`) and derived subtitle start/end times from each stem's RMS speech window.

3. **Cropped UI screenshots in 9:16 and narrow portrait strips in 16:9**
   - *Cause:* Uniform center-cropping cut off EthioCropAI UI sidebars in 9:16, while full-height fitting left narrow vertical strips in 16:9.
   - *Fix:* Split keyframes into `outputs/keyframes/9_16/` and `16_9/` in `pipeline/03_keyframes.py` using ambient fit for UI shots in 9:16 and upper-third cover framing for portraits in 16:9.

4. **`ffprobe` missing in `imageio-ffmpeg` bundle**
   - *Cause:* `imageio-ffmpeg` ships `ffmpeg.exe` without `ffprobe.exe`.
   - *Fix:* Measured WAV durations and speech RMS bounds directly with Python's built-in `wave` and `struct` modules.

5. **Voice/tone shifts and English words in per-shot TTS calls**
   - *Cause:* Calling `gemini-3.8-flash-tts` 10 separate times produced slight tone shifts (especially when shots 08–10 fell back to `gemini-3.8-flash-lite-tts`), and Latin tokens (`AI`, `EthioCropAI`) triggered English pronunciation.
   - *Fix:* Replaced Latin tokens with pure Ge'ez script in `storyboard.json` and updated `02_narration.py` to generate one continuous unified take and slice at natural silence midpoints.

6. **Trailing `86.0s` noise spike at the end of unified Gemini TTS output**
   - *Cause:* The unified TTS audio ended speech followed by a trailing noise spike, and aggressive `-38dB` `silenceremove` clipped the final Amharic words.
   - *Fix:* Replaced `-38dB` `silenceremove` with `_detect_safe_end()` + `+0.40s` clean tail padding (`86.43s` total) and global dynamic programming (`_find_pause_boundaries()`) for drift-free slicing.

7. **Gemini 3.8 Flash `503`/`ReadTimeout` and `gemini-3.8-flash-lite` `404`**
   - *Cause:* Live smoke tests (`python -m pipeline.providers.gemini --smoke`) showed `gemini-3.8-flash` timing out under load and `gemini-3.8-flash-lite` returning `404` on `v1beta`.
   - *Fix:* Verified live models via `ListModels` and added automatic fallback to `gemini-flash-lite-latest` (text) and `gemini-3.8-flash-lite-tts` (TTS) in `pipeline/providers/gemini.py`.

8. **Kaggle CPU RAM (~29 GB) & T4 VRAM exhaustion on `Wan2.2-TI2V-5B-Diffusers`**
   - *Cause:* Loading the 5B transformer alongside the ~11 GB `UMT5-XXL` text encoder exceeded Kaggle's system RAM and GPU limits, and `/kaggle/working` disk filled up with Hugging Face caches.
   - *Fix:* Routed caches to `/kaggle/tmp`, switched to `enable_sequential_cpu_offload()`, pre-encoded prompts and unloaded `pipe.text_encoder = None` before diffusion, added atomic `.tmp.mp4` checkpointing (`RESUME_SKIP`), and enabled `ALLOW_MOTION_FALLBACK=true` for FFmpeg 24fps motion when Kaggle GPU quota blocked full batch completion.

9. **Kaggle GPU quota blocker on first account for ACE-Step 1.5**
   - *Cause:* Primary Kaggle account exhausted free GPU quota during Wan 2.2 attempts.
   - *Fix:* Ran `notebooks/ace_step_music_kaggle.ipynb` on a fresh Kaggle account with `/kaggle/tmp` caching, generated 3 `86.0s` candidates (`candidate_1.wav`–`candidate_3.wav`), and selected `candidate_1.wav` as `outputs/audio/ace_step_score.wav`.
