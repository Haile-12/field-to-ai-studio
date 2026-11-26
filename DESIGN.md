# Design Notes

## Audience and Intent

- **Primary audience:** Ethiopian smallholder farming families, young Ethiopian/African software engineers, and technical reviewers.
- **Intent:** Tell an honest 81.2-second autobiographical story—moving from agricultural roots, through computer science, back to serving farmers with EthioCropAI—grounded in the proverb «ኋላ ከሌለ የለም የፊቱ» ("Without the past, there is no future").

## Shot Plan (`storyboard.json`)

| Shot | Chapter | Duration | Asset | Purpose |
|---|---|---|---|---|
| shot_01 | The Roots | 7.7s | `photo_3_...jpg` | Establish the highland fields as the starting point. |
| shot_02 | The Roots | 9.0s | `photo_4_...jpg` | Ground the family sacrifice and introduce the proverb. |
| shot_03 | The Journey | 8.1s | `photo_2025-12-05_18-40-38 (2).jpg` | Transition to studying computer science. |
| shot_04 | The Journey | 7.9s | `photo_2025-12-05_18-40-38.jpg` | Show the shift into software and AI engineering. |
| shot_05 | The Transformation | 8.9s | `photo_2_...jpg` | Pose the turning point: who is this knowledge for? |
| shot_06 | EthioCropAI | 8.9s | `photo_9_...jpg` | Introduce the EthioCropAI system architecture. |
| shot_07 | EthioCropAI | 7.9s | `photo_8_...jpg` | Show crop leaf disease detection in action. |
| shot_08 | EthioCropAI | 7.9s | `photo_6_...jpg` | Show soil and climate agronomic guidance. |
| shot_09 | Back to Field | 8.1s | `photo_5_...jpg` | Return to the field inspecting crops directly. |
| shot_10 | Closing & Disclosure | 6.8s | `photo_1_...jpg` | Closing line and AI disclosure overlay. |

## User Tests

### Test 1: Audio-Only Radio Cut (3 listeners)
- **Feedback:** Proverb landed strongly, but initial pacing felt rushed and the transition to EthioCropAI needed concrete detail (crop disease detection rather than generic "AI").
- **Changes:** Slowed phrasing around Shot 05, kept the proverb in Shot 02, and tightened Amharic lines to fit comfortably under 90s.

### Test 2: Video Cut (3 viewers)
- **Feedback:** Landscape UI screenshots were cropped in 9:16 and subtitles drifted behind the voice on later shots.
- **Changes:** Switched to uncropped ambient framing (`pipeline/03_keyframes.py`), aligned shot durations to measured speech, and timed ASS subtitles directly from each stem's RMS speech window (`pipeline/subtitles_generator.py`).
