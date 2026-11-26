# Costs and Runtime

## Zero-Cost Stack Usage

| Stage | Model / Tool | Host | Out-of-Pocket Cost |
|---|---|---|---|
| Script & translation review | `gemini-3.8-flash` / `gemini-flash-lite-latest` | Gemini API (free tier) | $0.00 |
| Amharic narration | `gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts` | Gemini API (free tier) | $0.00 |
| Keyframe framing | Pillow (`pillow-dim-aware`) / FLUX option | Local CPU / Cloudflare AI | $0.00 |
| Original score | **ACE-Step 1.5** (3 candidates generated) | Kaggle GPU (`T4 x2`) | $0.00 |
| Moving shots | FFmpeg 24fps motion (`ALLOW_MOTION_FALLBACK=true`; Wan 2.2 hit Kaggle RAM/quota) | Local CPU | $0.00 |
| Final assembly & UI | FFmpeg (`sidechaincompress`, `-14 LUFS`, ASS) + Gradio | Local CPU | $0.00 |
| **Total** | | | **$0.00** |

## Observed Run Latencies (`runs.jsonl` & Kaggle)

| Stage | Scope | Observed Latency |
|---|---|---|
| Stage 0: Validation | 10 shots, 85.6s -> 86.43s check | 15.0 ms |
| Stage 1: Script & translation | `gemini-flash-lite-latest` (after `gemini-3.8-flash` timeout) | 4.99 s + 4.60 s |
| Stage 2: Narration | Unified `gemini-3.8-flash-lite-tts` (`86.43s`, after `gemini-3.8-flash-tts` 429) | 31.51 s |
| Stage 3: Keyframes | 20 PNGs (`9_16/` + `16_9/`) | ~185 ms / image (~3.7 s total) |
| Stage 4: Moving shots | 20 clips (`9:16` + `16:9`, 24fps) | ~1.96 s / clip (~39.2 s total) |
| Stage 5: Music | ACE-Step 1.5 (`candidate_1.wav`, 86s) mastered with FFmpeg | 1.52 s local mastering |
| Stage 6: Final assembly | `heritage_9_16.mp4` (50.26 s) + `heritage_16_9.mp4` (36.69 s) | 86.95 s total |
| **Full Cold Run** | **All 7 stages end-to-end** | **214.60 s** |

## Commercial Equivalent Estimate (86.43s Film)

| Stage | Commercial Equivalent | Estimated Rate | Equivalent Cost |
|---|---|---|---|
| Script & review | Commercial LLM API | ~$5.00 / 1M tokens | ~$0.04 |
| Narration | Multilingual Neural TTS | ~$0.30 / 1k chars | ~$0.35 |
| Music generation | Commercial AI Music (3 tracks) | ~$0.10 / track | ~$0.30 |
| Video generation (if cloud I2V) | Commercial I2V API (10 clips) | ~$0.40 / clip | ~$4.00 |
| **Total** | | | **~$4.69 / render** |
