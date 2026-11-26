# Costs and Runtime

## Zero-Cost Tier Breakdown

| Stage | Service / Model | Free Tier / Quota | Out-of-Pocket Cost |
|---|---|---|---|
| Script & translation | Gemini Flash (Google AI Studio) | Free API tier | $0.00 |
| Narration | Gemini Flash TTS (Google AI Studio) | Free API tier | $0.00 |
| Keyframes | FLUX.1 schnell (Cloudflare Workers AI) | Daily free neurons | $0.00 |
| Moving shots | Wan 2.2 TI2V-5B (Kaggle 2x T4) | ~30 GPU hours/week | $0.00 |
| Music | ACE-Step 1.5 (Kaggle / Colab) | Free GPU session | $0.00 |
| Assembly | FFmpeg (local Windows) | Open source | $0.00 |

## Commercial Equivalent Estimate (81.2s Film)

| Stage | Commercial Equivalent | Estimated Rate | Equivalent Cost |
|---|---|---|---|
| Script & review | Commercial LLM API | ~$5.00 / 1M tokens | ~$0.04 |
| Narration | ElevenLabs Multilingual | ~$0.30 / 1k chars | ~$0.35 |
| Keyframes | Commercial image API | ~$0.04 / image | ~$0.40 |
| Video generation | Commercial I2V API (10 clips) | ~$0.40 / clip | ~$4.00 |
| Music generation | Commercial music API | ~$0.10 / track | ~$0.10 |
| **Total** | | | **~$4.89 / full render** |

## Measured Run Metrics

Latency and status per stage are recorded automatically in `runs.jsonl` on each execution of `python -m pipeline.run`.
