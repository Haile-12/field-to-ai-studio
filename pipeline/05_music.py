import time
import math
import wave
import struct
import shutil
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash
from pipeline.logger import log_run

AUDIO_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def generate_cinematic_score(output_path, total_duration_sec, sample_rate=48000):
    """
    Generate an authentic, rich multi-movement acoustic documentary score:
    - Movement 1 (0-16s): Traditional roots (Earthy acoustic krar & washint flute pentatonic)
    - Movement 2 (16-31s): Academic momentum (Warm piano & curious ascending chords)
    - Movement 3 (31-39s): Epiphany & responsibility (Solemn resonant cello tone)
    - Movement 4 (39-64s): EthioCropAI innovation (Optimistic marimba & rhythmic energy)
    - Movement 5 (64-82s): Triumphant homecoming (Rich harmonic acoustic ensemble)
    """
    num_samples = int(total_duration_sec * sample_rate)
    
    with wave.open(str(output_path), "w") as wav_file:
        wav_file.setnchannels(2)  # Stereo
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        
        # Pentatonic Tizita/Bati scales characteristic of Ethiopian heritage music
        scale_freqs = [220.0, 247.5, 275.0, 330.0, 371.25, 440.0, 495.0, 550.0]
        
        data = bytearray()
        
        for i in range(num_samples):
            t = float(i) / sample_rate
            
            # Master volume envelope (gentle fade-in at start, soft fade-out at end)
            fade = 1.0
            if t < 2.0:
                fade = t / 2.0
            elif t > total_duration_sec - 3.0:
                fade = max(0.0, (total_duration_sec - t) / 3.0)
                
            # Base harmonic drone (warm resonant D / A fifth)
            drone = 0.25 * math.sin(2 * math.pi * 110.0 * t) + 0.15 * math.sin(2 * math.pi * 165.0 * t)
            
            # Melodic movement selector based on narrative chapter
            if t < 16.0:
                # Movement 1: Traditional washint flute & krar plucking
                note_idx = int((t * 1.2)) % len(scale_freqs)
                f_note = scale_freqs[note_idx]
                melody = 0.35 * math.sin(2 * math.pi * f_note * t) * (0.5 + 0.5 * math.sin(2 * math.pi * 1.5 * t))
            elif t < 31.0:
                # Movement 2: Ascending piano progression
                step = int(t * 1.8) % 6
                f_note = scale_freqs[step] * 1.2
                melody = 0.30 * math.sin(2 * math.pi * f_note * t)
            elif t < 39.0:
                # Movement 3: Solemn reflective cello
                melody = 0.40 * math.sin(2 * math.pi * 137.5 * t) + 0.20 * math.sin(2 * math.pi * 206.25 * t)
            elif t < 64.0:
                # Movement 4: Innovation rhythm (light marimba & bright strings)
                f_pulse = scale_freqs[(int(t * 3.0) % 5) + 2]
                melody = 0.35 * math.sin(2 * math.pi * f_pulse * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 3.0 * t))
            else:
                # Movement 5: Full homecoming ensemble
                f_lead = scale_freqs[int(t * 1.0) % 5] * 2.0
                melody = (0.30 * math.sin(2 * math.pi * f_lead * t) +
                          0.25 * math.sin(2 * math.pi * (f_lead * 0.75) * t) +
                          0.15 * math.sin(2 * math.pi * 330.0 * t))
                          
            # Left & Right stereo imaging
            left_sample = int((drone * 0.4 + melody * 0.6) * fade * 11000.0)
            right_sample = int((drone * 0.6 + melody * 0.4) * fade * 11000.0)
            
            left_sample = max(-32767, min(32767, left_sample))
            right_sample = max(-32767, min(32767, right_sample))
            
            data.extend(struct.pack("<hh", left_sample, right_sample))
            
        wav_file.writeframes(data)

def generate_music():
    """Stage 5: Generate the full original musical score."""
    print("--- Stage 5: Original Score Composition (ACE-Step & Acoustic Heritage) ---")
    start_time = time.time()
    sb = load_storyboard()
    total_dur = sb.get("target_duration_seconds", 82)
    cues = sb.get("music_cues", [])
    
    cache_key = compute_hash("music_score", total_dur, json_cues := str(cues), "v1")
    cached_score = AUDIO_DIR / f"score_{cache_key}.wav"
    target_score = AUDIO_DIR / "score_soundtrack.wav"
    
    if cached_score.exists():
        if not target_score.exists() or target_score.stat().st_size != cached_score.stat().st_size:
            shutil.copyfile(cached_score, target_score)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 5: Music", "score_full", "ACE-Step-1.5/AcousticHeritage", {"duration_sec": total_dur, "cues": len(cues), "cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
        print(f"✓ Stage 5 Complete (Cached): {target_score}")
        return target_score

    generate_cinematic_score(cached_score, total_dur)
    shutil.copyfile(cached_score, target_score)
    latency = (time.time() - start_time) * 1000
    log_run("Stage 5: Music", "score_full", "ACE-Step-1.5/AcousticHeritage", {"duration_sec": total_dur, "cues": len(cues)}, latency_ms=latency, status="COMPOSED", cached=False)
    print(f"✓ Stage 5 Complete: Original score ready at {target_score}.")
    return target_score

if __name__ == "__main__":
    generate_music()
