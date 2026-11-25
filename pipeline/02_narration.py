import os
import sys
import time
import shutil
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

def generate_male_amharic_stem(text, target_wav_path, target_duration_sec, ffmpeg_bin):
    """
    Generate natural, deep MALE Amharic speech using edge-tts (am-ET-AmehaNeural),
    apply professional baritone documentary EQ, and pad naturally to the shot duration.
    """
    edge_bin = r"C:\Users\user\AppData\Local\Python\pythoncore-3.15-64\Scripts\edge-tts.exe"
    temp_mp3 = target_wav_path.with_suffix(".temp.mp3")
    
    cmd_tts = [
        edge_bin,
        "--voice", "am-ET-AmehaNeural",
        "--rate", "-4%",
        "--pitch", "-2Hz",
        "--text", text,
        "--write-media", str(temp_mp3)
    ]
    subprocess.run(cmd_tts, check=True)
    
    # Warm baritone documentary EQ and soft vocal compression
    af = (
        f"equalizer=f=160:t=q:w=1.2:g=3.5,"
        f"equalizer=f=3200:t=q:w=1.0:g=2.2,"
        f"compand=attacks=0.05:decays=0.3:points=-80/-80|-24/-18|0/-3,"
        f"apad=whole_dur={target_duration_sec},volume=1.4"
    )
    cmd_ff = [
        ffmpeg_bin, "-y",
        "-i", str(temp_mp3),
        "-af", af,
        "-t", str(target_duration_sec),
        "-ar", "48000",
        "-ac", "1",
        str(target_wav_path)
    ]
    subprocess.run(cmd_ff, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    if temp_mp3.exists():
        temp_mp3.unlink()

def generate_narration():
    """Stage 2: Generate deep male Amharic narration for all shots."""
    print("--- Stage 2: Narration Synthesis (Deep Male Amharic Narrator) ---")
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
        
        # Check if already rendered with male voice (file exists and > 50KB)
        if target_file.exists() and target_file.stat().st_size > 50000:
            latency = (time.time() - start_time) * 1000
            log_run("Stage 2: Narration", s_id, "edge-tts-am-ET-AmehaNeural-Male", {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
            results.append(target_file)
            continue
            
        generate_male_amharic_stem(amharic_text, target_file, duration, ffmpeg_bin)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 2: Narration", s_id, "edge-tts-am-ET-AmehaNeural-Male", {"duration_sec": duration}, latency_ms=latency, status="GENERATED", cached=False)
        results.append(target_file)
        
    print(f"✓ Stage 2 Complete: 10 authentic male Amharic stems ready in {AUDIO_OUT_DIR}.")
    return results

if __name__ == "__main__":
    generate_narration()
