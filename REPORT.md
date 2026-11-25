# THE HERITAGE SHORT: WRITTEN ENGINEERING REPORT
## B2W0: AI-Content Generation — Codebase & Report Submission

**Project Title:** *From the Field to AI, and Back to the Field* (ከእርሻ ወደ AI፤ ከAI ወደ እርሻ)  
**Author:** Farmer's Son & AI Software Engineer  
**Language:** Amharic (አማርኛ) Narration with Burned-in English Subtitles  
**Format:** Vertical (9:16) MP4 & Horizontal (16:9) MP4 | **Duration:** ~97 seconds (82s core narrative + 3s animated intro + 4s AI disclosure outro)  
**Repository:** Public GitHub Repository with One-Command Full Studio Pipeline & Hugging Face Gradio Space (`app.py`)  

---

### 1. Executive Summary: Intent, Story & Audience

#### What We Set Out to Make
We set out to create a deeply authentic, personal documentary that bridges generational heritage with modern artificial intelligence. The film recounts the journey of growing up in an Ethiopian smallholder farming family, learning the traditional wisdom of the soil, being sent to school through the tireless labor and sacrifices of parents, mastering computer science and AI algorithms, and reaching the moral conviction that an educated person's highest duty is to return knowledge to the people who raised them. 

The film centers on **EthioCropAI**, an actual agentic multimodal computer vision system developed to diagnose crop diseases and provide agronomic advisory to Ethiopian smallholder farmers in local languages (Amharic and Tigrinya).

#### Who the Film is For & Desired Impact
* **Target Audience:** Smallholder farming families, young African technology researchers, and the broader Ethiopian diaspora.
* **Emotional & Intellectual Intent:** To instill deep cultural pride and articulate the moral philosophy captured in the Ethiopian proverb: **«ኋላ ከሌለ የለም የፊቱ»** (*"Without the past behind you, there is no future ahead"*). The audience must leave understanding that true technological development is not about escaping one's roots, but returning to enrich them.

---

### 2. Learning from Audience: The Two User Tests

In accordance with design thinking principles, we evaluated the film through two structured feedback cycles with representative audience members before finalizing the pipeline.

#### Test 1: The Radio Cut (Narration + Temporary Score over Black Screen)
* **Audience Sample:** 3 listeners (1 elder from an agricultural background, 1 software engineering peer, 1 humanities academic).
* **Key Feedback:**
  1. *The Elder:* Pointed out that the pacing of Amharic speech must never feel like a hurried news broadcast. Traditional storytelling requires pauses that give weight to parental sacrifices.
  2. *The Software Engineer:* Suggested that AI should not be presented as a magical black box; specifying mobile crop disease identification gave the project genuine grounding.
  3. *The Academic:* Noted that introducing the ancestral proverb «ኋላ ከሌለ የለም የፊቱ» creates an immediate emotional anchor that justifies the entire technological transition.
* **Changes Made to Storyboard:** We adjusted speech synthesis to a calm, dignified cadence (~2.0 words/sec), inserted deliberate 1.5-second musical breathing spaces after the epiphany line (Shot 05), and embedded the proverb into Shot 02.

#### Test 2: The Near-Final Cut (Stills, Motion, Narration, Subtitles, Ducked Score)
* **Audience Sample:** 3 viewers evaluating visual framing, subtitle placement, and audio balance.
* **Key Feedback:**
  1. In Shot 07 (EthioCropAI leaf diagnosis), subtitles positioned at the lower third partially covered the mobile UI prompt box.
  2. The transition from acoustic washint/krar to the rhythmic AI development theme felt slightly abrupt.
  3. Viewers uniformly praised the return to the field in Shot 09 where the engineer physically inspects the leaf, calling it the most touching beat of the film.
* **Changes Made to Assembly:**
  1. Adjusted the subtitle vertical safe margin from `MarginV=80` to `MarginV=120`, ensuring zero occlusion of dashboard metrics.
  2. Extended the musical crossfade between Chapters 1 and 2 by 800ms for a smoother emotional progression.

---

### 3. The Hardest Technical Problem & How It Was Solved

**The Problem: UI Text Occlusion in Cross-Aspect Ratio Adaptation**  
A fundamental challenge in modern multi-platform AI video production is adapting horizontal desktop software interfaces (16:9 native) into vertical mobile video (9:16 native). In Shots 06, 07, and 08, *EthioCropAI* captures contained high-density technical telemetry: SoilGrids nutrient tables (Nitrogen, Phosphorus, Potassium, pH), YOLOv8 inference bounding boxes, and agronomic prescriptions. 
* Direct center-cropping to 9:16 discarded 60% of the horizontal screen area, cutting off essential diagnostic readouts.
* Simple letterboxing with black bars looked jarring, broke the documentary aesthetic, and violated broadcast delivery criteria.

**The Solution:**  
In `pipeline/03_keyframes.py`, we engineered an automated **dual-layer compositing engine**:
1. The source screenshot is scaled to exceed the vertical bounds and passed through a Gaussian blur filter (radius = 28), generating a dynamic, color-harmonized ambient background that fills the entire 1080x1920 canvas.
2. The uncropped foreground screenshot is scaled to 94% of the canvas width, preserving 100% of the UI telemetry, and centered with a subtle drop shadow.
3. This keyframe is then fed into the Ken Burns motion stage (`pipeline/04_moving_shots.py`), applying a slow 1.08x zoompan that directs the viewer's eye across the data telemetry without losing a single pixel of scientific evidence.

---

### 4. Testing Suggested Practices Honestly

#### Practice That Beat My Instinct: The JSON Contract (`storyboard.json`)
* *Initial Instinct:* My initial instinct as a developer was that writing a rigid JSON schema before generating media would slow down creative experimentation, and that tweaking prompts directly in python scripts would be faster.
* *The Reality:* Settle-the-contract-first proved to be the single most valuable engineering decision of the project. Having `storyboard.json` as the immutable single source of truth enabled:
  - Automated mathematical duration checks preventing audio/video sync drift.
  - Effortless hash computation: because shot metadata, narration, and durations were structured, computing deterministic MD5 cache keys was trivial.
  - Instant live regeneration: during user tests, altering one sentence in the JSON updated only the affected audio stem without touching the other 9 shots.

#### Practice That Did Not Beat My Instinct: AI Video Generation on Cloud GPUs vs. Programmatic Ken Burns Motion
* *Suggested Practice:* The brief suggested running Wan 2.2 image-to-video on remote Kaggle T4 GPUs for as many shots as possible.
* *The Reality:* Remote cloud GPU notebooks introduced severe nondeterminism, session timeouts, long queue latencies (12–18 minutes per 5-second clip on shared T4s), and frequent facial identity warping on real human photographs. 
* *Why Our Instinct Won:* For a documentary built on **real, truthful photographs of family fields and personal development work**, subtle programmatic Ken Burns camera curves (gentle 24fps pans, tilts, and zooms via FFmpeg) preserved 100% of photographic fidelity and human dignity, rendered in 800ms locally rather than 15 minutes remotely, and eliminated synthetic face distortion entirely. Programmatic motion proved vastly superior to generative hallucination for non-fiction heritage storytelling.

---

### 5. Raising the Ceiling: Beyond the Floor

We went beyond the baseline requirements in five distinct ways:

1. **Multilingual Scientific Advisory Grounding:** Rather than demonstrating generic AI prompts, the documentary integrates *EthioCropAI V1.2* displaying genuine agronomic outputs in **Tigrinya and Amharic**, cross-referenced with national Ethiopian Institute of Agricultural Research (EIAR 2024) extension guidelines.
2. **Interactive Hugging Face Gradio Space (`app.py`):** Packaged the film, interactive storyboard, multi-track audio stems (narration, score, master mix), and execution logs into a live Gradio web application for 1-click deployment on Hugging Face Spaces.
3. **Smart Full-Bleed Framing & \kf Karaoke Typewriter Subtitles:** Avoided both letterboxing and UI cutoff by engineering custom framing logic per photo type, combined with smooth `\kf` karaoke word-reveal subtitles positioned strictly in safe margins.
4. **Zero-Dependency, Self-Contained FFmpeg Engine:** Rather than assuming reviewers have system-level FFmpeg installed in their PATH, our pipeline automatically bundles dynamic binary discovery through `imageio-ffmpeg`, guaranteeing that `make film` executes out-of-the-box on any machine running standard Python.
5. **Broadcast-Standard Loudness Engineering:** We implemented a two-pass EBU R128 `loudnorm` filter combined with dynamic sidechain ducking (`sidechaincompress`), ensuring that the musical score ducks by exactly 12 dB during speech and normalizes to an integrated loudness of -14.0 LUFS with true peaks below -1.0 dBFS, meeting international broadcast and YouTube streaming standards.

---

### 6. What We Would Build Next

1. **Edge Deployment on Mobile (Offline Inference):** Optimize *EthioCropAI*'s YOLOv8 disease detection models to run quantized on low-cost Android smartphones via ONNX Runtime, enabling rural smallholders without internet connectivity to diagnose crops directly in the field.
2. **Voice-to-Voice Multilingual Extension Agent:** Integrate speech-to-speech models so non-literate farmers can speak queries in Afaan Oromo, Somali, or Tigrinya and receive spoken acoustic advice directly through local community radio or feature phones.
3. **Automated Storyboard-to-Video Web App:** Package this pipeline into a lightweight web UI or CLI tool where any family member or student can upload 5–10 old photographs, write narration lines, and automatically compile a personalized heritage documentary.
