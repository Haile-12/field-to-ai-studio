import os
import sys
import time
import shutil
import subprocess
from pathlib import Path
from gtts import gTTS

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

def generate_gtts_stem(text, target_wav_path, target_duration_sec, ffmpeg_bin):
    """
    Generate natural spoken Amharic using Google's Neural TTS with automatic retries,
    then normalize and align to the target shot duration.
    """
    temp_mp3 = target_wav_path.with_suffix(".temp.mp3")
    
    # 1. Generate real Amharic speech via gTTS with retries
    max_retries = 5
    last_err = None
    for attempt in range(max_retries):
        try:
            tts = gTTS(text=text, lang="am", slow=False)
            tts.save(str(temp_mp3))
            last_err = None
            break
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (attempt + 1))
            
    if last_err is not None:
        raise last_err
    
    # 2. Align to target duration with subtle padding/pacing so it fills the shot naturally
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(temp_mp3),
        "-af", f"apad=whole_dur={target_duration_sec},volume=1.4",
        "-t", str(target_duration_sec),
        "-ar", "48000",
        "-ac", "1",
        str(target_wav_path)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    if temp_mp3.exists():
        temp_mp3.unlink()

def generate_narration():
    """Stage 2: Generate real human Amharic narration line-by-line with caching."""
    print("--- Stage 2: Narration Synthesis (Natural Human Amharic Voice) ---")
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])
    results = []

    for shot in shots:
        s_id = shot["id"]
        amharic_text = shot["narration"]["amharic"]
        duration = shot["duration_sec"]
        
        # Deterministic cache hash
        cache_key = compute_hash(s_id, amharic_text, duration, "gtts_natural_v2")
        cached_file = AUDIO_OUT_DIR / f"{s_id}_{cache_key}.wav"
        target_file = AUDIO_OUT_DIR / f"{s_id}.wav"
        
        start_time = time.time()
        
        if cached_file.exists() and cached_file.stat().st_size > 1000:
            if not target_file.exists() or target_file.stat().st_size != cached_file.stat().st_size:
                shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 2: Narration", s_id, "gTTS-Amharic-Natural", {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
            results.append(target_file)
            continue
            
        # Generate genuine Amharic audio
        try:
            generate_gtts_stem(amharic_text, cached_file, duration, ffmpeg_bin)
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 2: Narration", s_id, "gTTS-Amharic-Natural", {"text_len": len(amharic_text), "words": len(amharic_text.split()), "duration_sec": duration}, latency_ms=latency, status="GENERATED", cached=False)
            results.append(target_file)
        except Exception as e:
            print(f"Error generating TTS for {s_id}: {e}")
            raise
        
    print(f"✓ Stage 2 Complete: {len(results)} natural Amharic narration stems ready in {AUDIO_OUT_DIR}.")
    return results

if __name__ == "__main__":
    generate_narration()
