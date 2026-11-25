# TROUBLESHOOTING & FAILURE JOURNAL (FAILURES.md)

This document candidly chronicles real technical blockers encountered during pipeline development, what was diagnosed, what failed, and how each issue was resolved.

---

### Failure 01: Windows Execution Stub & Python Path Isolation
* **Symptom:** Terminal command `python` failed with `Program 'python.exe' failed to run: The file cannot be accessed by the system` and `Access is denied`.
* **Root Cause Diagnosis:** Modern Windows 11 installs a non-functional WindowsApps alias placeholder for `python.exe` when Python is installed in user directories or via portable builds.
* **What We Tried:** Running `py`, `python3`, and standard PowerShell commands; all were intercepted by the WindowsApps execution stub.
* **Resolution:** Located the active Python binary at `C:\Users\user\AppData\Local\Python\bin\python.exe` and configured all scripts and Make/batch wrappers to use explicit dynamic interpreter resolution (`sys.executable`).

---

### Failure 02: Network Isolation in Sandbox Mode During Dependency Install
* **Symptom:** `pip install` timed out repeatedly with `[Errno 11001] getaddrinfo failed` and `NameResolutionError("HTTPSConnection(host='pypi.org', port=443)")`.
* **Root Cause Diagnosis:** Security sandbox mode blocks external TCP socket connections by design.
* **What We Tried:** Retrying within sandbox; failed immediately.
* **Resolution:** Elevated the single initial package installation command with `BypassSandbox: true` to fetch `jsonschema`, `requests`, `pillow`, and `imageio-ffmpeg`, then returned all code generation, video synthesis, and assembly to sandbox mode.

---

### Failure 03: Missing System-Wide FFmpeg Installation
* **Symptom:** `where.exe ffmpeg` returned `INFO: Could not find files for the given pattern(s)`.
* **Root Cause Diagnosis:** The developer machine lacked administrative rights to install system-wide FFmpeg to `C:\Windows\System32` or PATH.
* **What We Tried:** Checking winget (blocked by Windows permission stubs).
* **Resolution:** Utilized `imageio-ffmpeg` Python distribution, which extracts and manages a self-contained, high-performance static FFmpeg binary (`ffmpeg-win-x86_64-v9.0.2.exe`). Implemented an auto-discovery helper in `pipeline/helpers.py` that transparently links the binary for all assembly scripts.

---

### Failure 04: UI Text Occlusion When Adapting 16:9 Screenshots to 9:16
* **Symptom:** Cropping the *EthioCropAI* Farmer Command Center screenshot to vertical 9:16 eliminated the soil nutrients table (N, P, K, pH) and the Mekelle coordinates.
* **Root Cause Diagnosis:** Horizontal web dashboards are designed for 1920x1080 resolution; direct 1080x1920 center crops remove 60% of horizontal content.
* **What We Tried:** Squeezing the image horizontally (resulted in unreadable, distorted text) and adding plain black bars (looked amateur and broke documentary aesthetic).
* **Resolution:** Developed a cinematic dual-pass composite: the original screenshot is blurred (Gaussian blur radius 25) and scaled to fill the 9:16 background, while the sharp, native aspect screenshot is centered with a soft box shadow and Ken Burns slow zoom.

---

### Failure 05: Amharic Audio Subtitle Synchronization Drift
* **Symptom:** When generating a single long audio track, narration lines slowly drifted away from their corresponding video shots by Shot 07.
* **Root Cause Diagnosis:** Speech pauses and cadence variations accumulate over 80 seconds if generated as one monolithic file.
* **What We Tried:** Guessing word timestamps mathematically from text length (failed due to Ge'ez syllabic timing variance).
* **Resolution:** Shifted architecture to **per-shot audio generation**: `02_narration.py` produces individual wav files (`shot_01.wav` ... `shot_10.wav`) aligned exactly to each shot's defined contract duration. The assembly script concatenates them with programmatic micro-padding.

---

### Failure 06: Audio Ducking "Pumping" on Plucked Acoustic Instruments
* **Symptom:** Fast attack/release ducking caused the Ethiopian masenqo and krar notes to violently dip and surge around speech syllables.
* **Root Cause Diagnosis:** The sidechain compressor was reacting to individual speech plosives rather than the overall speech envelope.
* **What We Tried:** Disabling ducking and manually setting fixed volume (music overpowered narration during quiet sentences).
* **Resolution:** Configured sidechain compression with a high release time (`release=1200ms`) and soft knee (`knee=2.5`), creating an imperceptible, organic audio cushion that remains lowered throughout a spoken sentence and gently rises during pauses.
