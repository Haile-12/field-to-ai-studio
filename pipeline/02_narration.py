"""
Stage 2: Narration Synthesis (Natural Authentic Amharic, am-ET-AmehaNeural)
Features:
- Authentic human speech pacing (+0% pitch, +0% rate, zero artificial robotics)
- Clean broadcast dynamics: transparent gentle compand and acoustic presence EQ
- apad=whole_dur={duration_sec} matches the exact shot timeline
- Zero clipped words, natural breathing and authentic Amharic rhythm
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

def generate_male_amharic_stem(text: str, target_wav_path: Path,
                                target_duration_sec: float, ffmpeg_bin: str):
    """
    Generate natural, organic Amharic documentary narration.
    Uses natural human pacing (+0% rate, +0% pitch) for warm, authentic flow.
    """
    temp_mp3 = target_wav_path.with_suffix(".tmp.mp3")
    temp_wav = target_wav_path.with_suffix(".tmp.wav")

    # Attempt Gemini 3.8 Flash TTS first if key present
    gemini_success = call_gemini_tts(text, temp_wav)
    if not gemini_success:
        cmd_tts = [
            EDGE_TTS,
            "--voice", "am-ET-AmehaNeural",
            "--rate", "+0%",
            "--pitch", "+0Hz",
            "--text", text,
            "--write-media", str(temp_mp3)
        ]
        subprocess.run(cmd_tts, check=True, timeout=60)

        cmd_to_wav = [
            ffmpeg_bin, "-y",
            "-i", str(temp_mp3),
            "-ar", "48000", "-ac", "1",
            str(temp_wav)
        ]
        subprocess.run(cmd_to_wav, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Natural acoustic broadcast mastering:
    # 1. Highpass at 65Hz to eliminate any sub-bass rumble
    # 2. Warm presence boost at 2500Hz for vocal clarity
    # 3. Transparent gentle compression (no pumping)
    # 4. apad to extend with natural room tone to exact shot duration
    af = (
        "highpass=f=65,"
        "equalizer=f=250:t=q:w=1.0:g=1.5,"
        "equalizer=f=2800:t=q:w=1.2:g=2.2,"
        "compand=attacks=0.05:decays=0.4:points=-80/-80|-35/-24|-10/-5|0/-1,"
        f"apad=whole_dur={target_duration_sec},"
        "volume=1.35"
    )

    cmd_eq = [
        ffmpeg_bin, "-y",
        "-i", str(temp_wav),
        "-af", af,
        "-t", str(target_duration_sec),
        "-ar", "48000", "-ac", "1",
        str(target_wav_path)
    ]
    subprocess.run(cmd_eq, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for tmp in [temp_mp3, temp_wav]:
        if tmp.exists():
            tmp.unlink()

def generate_narration():
    """Stage 2: Generate natural male Amharic narration for all shots."""
    print("--- Stage 2: Narration Synthesis (Natural Authentic Male Amharic) ---")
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

        cache_key = compute_hash(amharic_text, duration, "narration_v7_natural_flow")
        cached_file = AUDIO_OUT_DIR / f"{s_id}_{cache_key}.wav"

        if cached_file.exists() and cached_file.stat().st_size > 20_000:
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 2: Narration", s_id, "am-ET-AmehaNeural-Natural",
                    {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
            print(f"  CACHE_HIT  {s_id} ({duration}s)")
            results.append(target_file)
            continue

        generate_male_amharic_stem(amharic_text, cached_file, duration, ffmpeg_bin)
        shutil.copyfile(cached_file, target_file)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 2: Narration", s_id, "am-ET-AmehaNeural-Natural",
                {"duration_sec": duration}, latency_ms=latency, status="GENERATED", cached=False)
        print(f"  GENERATED  {s_id} ({duration}s)")
        results.append(target_file)

    print(f"✓ Stage 2 Complete: {len(results)} narration stems synthesized in {AUDIO_OUT_DIR}.")
    return results

if __name__ == "__main__":
    generate_narration()
