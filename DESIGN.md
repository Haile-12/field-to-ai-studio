# DESIGN THINKING & AUDIENCE REPORT

## 1. Project Title & Vision

* **Title:** *From the Field to AI, and Back to the Field* (ከእርሻ ወደ AI፤ ከAI ወደ እርሻ)
* **Logline:** A farmer's son journeys from traditional Ethiopian highland agriculture into modern artificial intelligence, discovering that the highest purpose of knowledge is returning to empower the hands that feed the nation.
* **Target Duration:** 78–82 seconds | 10 Shots

---

## 2. Empathize & Define: Audience & Intent

### Target Audience Personas

1. **Persona A: Ethiopian Smallholder Farmers & Rural Families (The Origin)**
   * *Profile:* Hardworking parents and relatives in highland communities (Wollo, Tigray, Gojjam, Oromia) who labor daily with traditional farming practices and sacrifice to educate their children.
   * *Emotional Goal:* Feel deep validation, pride, and assurance that their sacrifices were not forgotten in urban university towers.
2. **Persona B: Young African Tech Developers & University Students (The Peers)**
   * *Profile:* Software developers and machine learning students who often face the dilemma of working on abstract, overseas software versus solving local structural problems.
   * *Emotional Goal:* Inspiration to pivot technical knowledge toward impactful domestic challenges, particularly agriculture and food security.
3. **Persona C: Global Technology Leaders & Evaluators (The Reviewers)**
   * *Profile:* Engineers, program evaluators, and recruiters looking for evidence of software engineering discipline, cultural grounding, and real-world utility.
   * *Emotional Goal:* Respect for a coherent technical pipeline, disciplined architectural contracts, and authentic personal storytelling.

### Core Intent
The viewer must feel a crescendo from humble gratitude to intellectual conviction, culminating in the understanding that:
> **«ኋላ ከሌለ የለም የፊቱ»** — *Real development is not leaving your roots behind; it is strengthening them with the knowledge you acquired.*

---

## 3. Shot-by-Shot Justification Matrix

Every shot in `storyboard.json` exists for a defined psychological and narrative reason:

| Shot | Chapter | Duration | Asset | Stated Narrative & Cinematic Reason |
| :---: | :--- | :---: | :--- | :--- |
| **01** | The Roots | 8s | `photo_3_...jpg` | **Establish Origin:** Immerses the audience in the highland valley and terraced fields. Establishes that the story begins in physical soil, not in a classroom. |
| **02** | The Roots | 8s | `photo_4_...jpg` | **Cultural Anchor:** Highlights the rural village and introduces the central proverb (*"Without the past behind you, there is no future ahead"*). Grounding moral principle. |
| **03** | The Journey | 7s | `photo_2025-12-05_18-40-38 (2).jpg` | **The Transition:** Shifts the frame to computer science, laptop screens, and code, showing the direct outcome of family sacrifice. |
| **04** | The Journey | 8s | `photo_2025-12-05_18-40-38.jpg` | **The Mastery:** Focuses on programming depth and machine learning algorithms, validating the author's technical capability. |
| **05** | The Transformation | 8s | `photo_2_...jpg` | **The Epiphany:** Poses the critical question: *"Who is this knowledge for?"* Articulates that education's true value lies in community impact, not certificates. |
| **06** | EthioCropAI | 8s | `photo_9_...jpg` | **The Innovation:** Introduces *EthioCropAI*, showing the multi-agent multimodal architecture designed specifically for smallholders. |
| **07** | EthioCropAI | 9s | `photo_8_...jpg` | **Practical Utility:** Shows actual leaf disease detection and rapid treatment synthesis in the local language, proving real utility. |
| **08** | EthioCropAI | 8s | `photo_6_...jpg` | **Data Grounding:** Displays the Farmer Command Center (SoilGrids NPK nutrients & climate sync), demonstrating holistic agronomic support. |
| **09** | Back to Field | 10s | `photo_5_...jpg` | **The Climax & Return:** The engineer returns to the field, holding and inspecting the leaf with his own hands. Knowledge returns to the soil. |
| **10** | Disclosure | 8s | `photo_1_...jpg` + End Card | **Resolution & Transparency:** Final moral statement (*"Technology must serve the hands that feed us"*) followed by the programmatic AI disclosure. |

---

## 4. User Testing & Iteration Journal

### Test 1: The Radio Cut (Narration + Temporary Score over Black Screen)
* **Format:** Audio-only animatic played to 3 representative listeners (a family member from an agricultural background, an Ethiopian software developer colleague, and an academic peer).
* **Feedback Recorded:**
  1. *Listener 1 (Family background):* "The Amharic phrase 'ኋላ ከሌለ የለም የፊቱ' gave me chills. It reminded me of my grandfather. But make sure the voice sounds unhurried—like an elder talking, not a radio news presenter."
  2. *Listener 2 (Developer colleague):* "The transition into EthioCropAI was very natural, but earlier drafts mentioned 'AI' too generically. Specifying that it helps farmers detect crop disease on their phones makes the purpose tangible."
  3. *Listener 3 (Academic peer):* "The statement that 'an educated person's debt is to repay the hands that fed them' is the strongest moral center of the film. Give the music a moment to breathe right after that sentence."
* **Story & Contract Changes Made:**
  - Added a 1.5-second audio pause after Shot 05's epiphany line to let the realization settle.
  - Adjusted TTS pacing to a calmer, warmer cadence (~2.0 words/sec).
  - Explicitly integrated the phrase «ኋላ ከሌለ የለም የፊቱ» into Shot 02.

---

### Test 2: Near-Final Cut (Stills, Motion, Narration, Subtitles, Ducked Score)
* **Format:** Near-final 9:16 vertical video rendered with burned-in subtitles and ducked background audio, shown to 3 target viewers.
* **Feedback Recorded:**
  1. *Viewer 1:* "The subtitles in English are clear and well-timed, but in Shot 07 (the disease leaf scan), make sure the text doesn't cover the diseased leaf image."
  2. *Viewer 2:* "The music ducking works very smoothly—the washint flute rises nicely between sentences and drops when the Amharic narration begins."
  3. *Viewer 3:* "The cut back to the field in Shot 09 where you are actually holding the sorghum leaf ties the whole journey together beautifully."
* **Modifications Implemented:**
  - Shifted subtitle safe area margin by 40px upwards in the vertical layout to keep UI screenshots unobstructed.
  - Tuned FFmpeg sidechaincompress release time to 1200ms for a smoother, natural audio swell.
