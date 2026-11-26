# Project Report: The Heritage Short

## Overview

This project builds an automated pipeline (`pipeline/`) around a single JSON contract (`storyboard.json`) to produce an 81.2-second autobiographical documentary ("From the Field to AI, and Back to the Field") in 9:16 and 16:9 formats.

## Audience and Story

Intended for Ethiopian smallholder families, local developers, and technical reviewers. The narrative connects rural agricultural roots to computer science and back to practical crop-disease tooling (EthioCropAI).

## Engineering Choices

- **Contract-first validation:** `pipeline/validator.py` enforces `schema/storyboard.schema.json`, asset existence, and the 60-90s duration limit before any API call runs.
- **Modular providers & `.env` isolation:** API keys and model names live in `.env` (`pipeline/config.py`), isolated from `pipeline/providers/gemini.py` and `pipeline/providers/cloudflare.py`.
- **Granular caching:** Every stage hashes its exact inputs so modifying one shot in `storyboard.json` only regenerates that shot.
- **Honest execution:** Stages require real Gemini API keys and Kaggle Wan 2.2 / ACE-Step 1.5 outputs by default rather than silently substituting placeholder outputs.

## What Changed From Audience Feedback

1. Tightened the Amharic narration to 81.2s and placed the proverb «ኋላ ከሌለ የለም የፊቱ» as the anchor in Shot 02.
2. Replaced cropped vertical frames with uncropped ambient compositing so EthioCropAI screenshots remain fully legible.
3. Synchronized English subtitles directly to each narration stem's measured speech window.

## Suggested Practices Tested

- **Helped:** Defining `storyboard.json` + JSON Schema before rendering saved repeated full-video rebuilds when adjusting timing.
- **Did not help:** Relying on silent local fallbacks hid missing API/GPU steps and degraded audio/visual quality; explicit fail-fast validation proved much cleaner.
