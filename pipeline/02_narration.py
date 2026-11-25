"""
Stage 2: Narration Synthesis
Generates deep MALE Amharic narration using edge-tts (am-ET-AmehaNeural).
- NO hard duration crop: audio is generated at natural speech length, padded with silence
  only if shorter than shot duration. If speech is longer it is NOT cut mid-sentence.
- EQ tuned for warm documentary baritone (160 Hz bass boost, 3200 Hz presence lift).
- Sidechain-ready mono stems, 48 kHz PCM WAV.
"""

import os
import time
import shutil
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run
from pipeline.gemini_service import call_gemini_tts

AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE_TTS = r"C:\Users\user\AppData\Local\Python\pythoncore-3.15-64\Scripts\edge-tts.exe"


def _get_audio_duration(ffmpeg_bin: str, wav_path: Path) -> float:
    """Return audio duration in seconds using ffprobe."""
    ffprobe = Path(ffmpeg_bin).parent / "ffprobe.exe"
    if not ffprobe.exists():
        ffprobe = Path(ffmpeg_bin).with_name("ffprobe.exe")
    cmd = [
        str(ffprobe), "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(wav_path)
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return float(result.stdout.strip())
    except Exception:
        return 0.0


def generate_male_amharic_stem(text: str, target_wav_path: Path,
                                target_duration_sec: float, ffmpeg_bin: str):
    """
    Generate natural deep MALE Amharic documentary narration.

    Strategy:
    1. Run edge-tts to get the raw MP3 at natural speech pace.
    2. Measure actual speech duration.
    3. If speech < shot duration → pad tail with silence (apad).
    4. If speech > shot duration → allow it to run naturally (do NOT cut);
       assembly stage handles timing via -shortest flag per shot.
    5. Apply warm baritone EQ + gentle vocal compression.
    """
    temp_mp3 = target_wav_path.with_suffix(".tmp.mp3")
    temp_wav = target_wav_path.with_suffix(".tmp.wav")

    # Step 1: Attempt Gemini 3.8 Flash TTS first (as specified in assignment table)
    gemini_success = call_gemini_tts(text, temp_wav)
    if not gemini_success:
        # Fallback to high-fidelity deep male Amharic AmehaNeural
        cmd_tts = [
            EDGE_TTS,
            "--voice", "am-ET-AmehaNeural",
            "--rate", "-6%",        # slightly slower = documentary gravitas
            "--pitch", "-4Hz",      # deeper, more authoritative
            "--text", text,
            "--write-media", str(temp_mp3)
        ]
        subprocess.run(cmd_tts, check=True, timeout=60)

        # Step 2: Convert to mono 48 kHz WAV first so we can measure duration
        cmd_to_wav = [
            ffmpeg_bin, "-y",
            "-i", str(temp_mp3),
            "-ar", "48000", "-ac", "1",
            str(temp_wav)
        ]
        subprocess.run(cmd_to_wav, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    actual_dur = _get_audio_duration(ffmpeg_bin, temp_wav)

    # Step 3 & 4: Pad if needed but NEVER hard-cut narration
    pad_dur = max(target_duration_sec, actual_dur + 0.3)  # +0.3s natural tail silence

    # Warm baritone documentary EQ + gentle compression
    af = (
        "equalizer=f=160:t=q:w=1.2:g=4.0,"        # warm bass body
        "equalizer=f=400:t=q:w=0.8:g=-1.5,"        # reduce boxiness
        "equalizer=f=3200:t=q:w=1.0:g=2.5,"        # presence and clarity
        "equalizer=f=8000:t=q:w=1.0:g=-1.0,"       # tame harshness
        "compand=attacks=0.03:decays=0.4:"
        "points=-80/-80|-30/-20|-12/-10|0/-3,"     # gentle vocal dynamics
        f"apad=whole_dur={pad_dur},"
        "volume=1.5"
    )

    cmd_eq = [
        ffmpeg_bin, "-y",
        "-i", str(temp_wav),
        "-af", af,
        "-ar", "48000", "-ac", "1",
        str(target_wav_path)
    ]
    subprocess.run(cmd_eq, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for tmp in [temp_mp3, temp_wav]:
        if tmp.exists():
            tmp.unlink()


def generate_narration():
    """Stage 2: Generate deep male Amharic narration for all shots."""
    print("--- Stage 2: Narration Synthesis (Deep Male Amharic, am-ET-AmehaNeural) ---")
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])
    results = []

    for shot in shots:
        s_id = shot["id"]
        amharic_text = shot["narration"]["amharic"]
        duration = shot["duration_sec"]

        target_file = AUDIO_OUT_DIR / f"{s_id}.wav"
        start_time = time.time()

        # Cache key includes text hash — always regenerate if text changed
        text_hash = compute_hash(amharic_text, duration, "narration_v5_male_deep")
        cached_file = AUDIO_OUT_DIR / f"{s_id}_{text_hash}.wav"

        if cached_file.exists() and cached_file.stat().st_size > 20_000:
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 2: Narration", s_id, "edge-tts-am-ET-AmehaNeural",
                    {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
            print(f"  CACHE_HIT  {s_id}")
            results.append(target_file)
            continue

        generate_male_amharic_stem(amharic_text, cached_file, duration, ffmpeg_bin)
        shutil.copyfile(cached_file, target_file)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 2: Narration", s_id, "edge-tts-am-ET-AmehaNeural",
                {"duration_sec": duration}, latency_ms=latency, status="GENERATED", cached=False)
        print(f"  GENERATED  {s_id}  ({duration}s shot)")
        results.append(target_file)

    print(f"✓ Stage 2 Complete: {len(results)} male Amharic narration stems in {AUDIO_OUT_DIR}.")
    return results


if __name__ == "__main__":
    generate_narration()
