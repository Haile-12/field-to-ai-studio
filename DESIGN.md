# Design Notes

## Audience and Intent

- **Primary audience:** Ethiopian smallholder farming families, young Ethiopian/African software engineers, and technical reviewers.
- **Intent:** Tell an honest 86.43-second autobiographical story—moving from rural agricultural roots, through computer science, back to serving farmers with EthioCropAI—anchored on the proverb «ኋላ ከሌለ የለም የፊቱ» ("Without the past, there is no future").

## Shot Plan (`storyboard.json`, 86.43s Total)

| Shot | Chapter | Timing | Asset | Purpose |
|---|---|---|---|---|
| shot_01 | The Roots | 0.00s–11.45s (11.45s) | `photo_3_...jpg` | Opens in the village (*"My life begins in this small village"*) and establishes the highland fields. |
| shot_02 | The Roots | 11.45s–21.00s (9.55s) | `photo_4_...jpg` | Grounds family sacrifice and introduces «ኋላ ከሌለ የለም የፊቱ». |
| shot_03 | The Journey | 21.00s–28.55s (7.55s) | `photo_2025-12-05_18-40-38 (2).jpg` | Transitions from the field to computer science and coding. |
| shot_04 | The Journey | 28.55s–36.62s (8.07s) | `photo_2025-12-05_18-40-38.jpg` | Shows focused engineering study while thoughts return to home. |
| shot_05 | The Transformation | 36.62s–45.35s (8.73s) | `photo_2_...jpg` | Moral turning point: true knowledge is measured by community impact. |
| shot_06 | EthioCropAI | 45.35s–54.72s (9.37s) | `photo_9_...jpg` | Introduces EthioCropAI architecture. |
| shot_07 | EthioCropAI | 54.72s–65.08s (10.36s) | `photo_8_...jpg` | Shows crop leaf disease diagnosis in the farmer's language. |
| shot_08 | EthioCropAI | 65.08s–69.82s (4.74s) | `photo_6_...jpg` | Shows soil nutrients and weather telemetry dashboard. |
| shot_09 | Back to Field | 69.82s–78.97s (9.15s) | `photo_5_...jpg` | Returns physically to the field inspecting the crop leaf by hand. |
| shot_10 | Closing | 78.97s–86.43s (7.46s) | `photo_1_...jpg` | Final thesis: technology must serve the hands that feed us. |

## User Tests

### Test 1: Audio-Only Radio Cut (3 listeners)
- **Feedback:** The proverb landed strongly, but early drafts rushed the opening and used generic "AI" phrasing instead of naming crop disease help.
- **Changes:** Added the personal village opening line in Shot 01, emphasized the proverb in Shot 02, and made Shots 06–08 concrete around EthioCropAI.

### Test 2: Near-Final Video Cut (3 viewers)
- **Feedback:** Landscape UI screenshots were cropped in `9:16`, portrait photos looked like narrow strips in `16:9`, and per-shot TTS calls had inconsistent tone and English word glitches.
- **Changes:** Split keyframes into `9_16/` and `16_9/` with dimension-aware framing (`03_keyframes.py`), switched to unified single-take pure-Amharic TTS (`02_narration.py`), and aligned subtitles to each stem's RMS speech window (`subtitles_generator.py`).
