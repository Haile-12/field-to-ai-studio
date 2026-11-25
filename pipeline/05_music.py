import os
import sys
import time
import math
import random
import wave
import struct
import shutil
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

AUDIO_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def karplus_strong_pluck(freq, duration_sec, sample_rate=48000, decay=0.991):
    """
    Karplus-Strong physical modeling of a plucked acoustic string (krar/acoustic guitar).
    Simulates string vibration, finger pluck impulse, and wooden acoustic body decay.
    """
    buffer_len = max(2, int(sample_rate / freq))
    # Initialize with burst of noise (finger pluck)
    buffer = [random.uniform(-1.0, 1.0) for _ in range(buffer_len)]
    num_samples = int(duration_sec * sample_rate)
    samples = []
    
    idx = 0
    prev = 0.0
    for _ in range(num_samples):
        # Average filter simulating string damping and acoustic loss
        new_val = 0.5 * (buffer[idx] + prev) * decay
        prev = buffer[idx]
        buffer[idx] = new_val
        samples.append(new_val)
        idx = (idx + 1) % buffer_len
        
    return samples

def synthesize_rich_documentary_score(raw_wav_path, total_duration_sec, sample_rate=48000):
    """
    Synthesize an authentic Ethiopian heritage documentary score:
    - Traditional Tizita / Bati pentatonic acoustic plucking (krar / harp)
    - Resonant breathy washint flute motifs
    - Warm deep acoustic cello / bass drone
    - 5 emotional movements corresponding to the story chapters
    """
    random.seed(42)
    num_samples = int(total_duration_sec * sample_rate)
    left_channel = [0.0] * num_samples
    right_channel = [0.0] * num_samples
    
    # Ethiopian Tizita/Ambassel modal scale frequencies (Hz)
    # Low octave (bass/drone), Mid octave (krar plucks), High octave (flute/leads)
    bass_scale = [110.0, 123.47, 138.59, 164.81, 185.0, 220.0]
    mid_scale = [220.0, 246.94, 277.18, 329.63, 369.99, 440.0]
    flute_scale = [440.0, 493.88, 554.37, 659.25, 739.99, 880.0]
    
    # 1. Warm Acoustic Drone / Ambient String Pad throughout
    for i in range(num_samples):
        t = i / sample_rate
        # Slow breathing volume envelope
        fade = 1.0
        if t < 3.0:
            fade = t / 3.0
        elif t > total_duration_sec - 4.0:
            fade = max(0.0, (total_duration_sec - t) / 4.0)
            
        # Drone chord (Roots in D / A with warm 5th harmonics)
        drone1 = math.sin(2 * math.pi * 110.0 * t) * 0.18
        drone2 = math.sin(2 * math.pi * 164.81 * t) * 0.12
        drone3 = math.sin(2 * math.pi * 220.0 * t) * 0.08
        ambient = (drone1 + drone2 + drone3) * fade
        
        left_channel[i] += ambient * 0.8
        right_channel[i] += ambient * 0.8

    # 2. Programmed Acoustic Plucks (Krar / Acoustic Guitar) across Chapters
    # Movement 1: 0 - 16s (Reflective heritage plucking)
    # Movement 2: 16 - 31s (Curious rhythmic pace)
    # Movement 3: 31 - 39s (Solemn deep plucks)
    # Movement 4: 39 - 64s (Rhythmic innovation marimba/plucks)
    # Movement 5: 64 - 82s (Rich triumphant homecoming resolution)
    
    pluck_events = []
    # Generate notes based on musical time
    current_time = 0.5
    while current_time < total_duration_sec - 2.0:
        if current_time < 16.0:
            # Gentle unhurried plucks
            freq = random.choice(mid_scale[:4])
            pluck_events.append((current_time, freq, 2.5, 0.40))
            current_time += random.uniform(1.2, 2.2)
        elif current_time < 31.0:
            # Building cadence
            freq = random.choice(mid_scale)
            pluck_events.append((current_time, freq, 1.8, 0.45))
            current_time += random.uniform(0.7, 1.4)
        elif current_time < 39.0:
            # Solemn, deeper reflection
            freq = random.choice(bass_scale[2:] + mid_scale[:2])
            pluck_events.append((current_time, freq, 3.0, 0.50))
            current_time += random.uniform(1.8, 2.6)
        elif current_time < 64.0:
            # Active, pulsing innovation
            freq = random.choice(mid_scale + flute_scale[:3])
            pluck_events.append((current_time, freq, 1.2, 0.45))
            current_time += random.uniform(0.45, 0.9)
        else:
            # Harmonious resolution
            freq = random.choice(mid_scale[:5])
            pluck_events.append((current_time, freq, 3.5, 0.55))
            current_time += random.uniform(1.0, 2.0)
            
    # Render all pluck events
    for start_t, freq, dur, amp in pluck_events:
        pluck_audio = karplus_strong_pluck(freq, dur, sample_rate)
        start_idx = int(start_t * sample_rate)
        pan = random.uniform(0.3, 0.7)  # Natural stereo panning
        
        for k, val in enumerate(pluck_audio):
            if start_idx + k < num_samples:
                left_channel[start_idx + k] += val * amp * (1.0 - pan)
                right_channel[start_idx + k] += val * amp * pan

    # 3. Washint Flute Motifs (Breathy woodwind swells in Movements 1, 3, and 5)
    flute_phrases = [(2.0, 6.0), (10.0, 15.0), (32.0, 37.0), (66.0, 72.0), (74.0, 80.0)]
    for f_start, f_end in flute_phrases:
        if f_end > total_duration_sec:
            continue
        phrase_dur = f_end - f_start
        phrase_samples = int(phrase_dur * sample_rate)
        f_start_idx = int(f_start * sample_rate)
        
        note_freq = random.choice(flute_scale[:4])
        for k in range(phrase_samples):
            t_loc = k / sample_rate
            # Flute breath and vibrato
            vibrato = math.sin(2 * math.pi * 5.0 * t_loc) * 6.0
            flute_f0 = note_freq + vibrato
            # Flute waveform: fundamental + soft 2nd harmonic + filtered breath
            flute_tone = math.sin(2 * math.pi * flute_f0 * t_loc) * 0.7 + math.sin(2 * math.pi * (flute_f0 * 2) * t_loc) * 0.25
            # Phrase envelope (slow swell and gentle release)
            phrase_env = math.sin(math.pi * (t_loc / phrase_dur)) ** 1.5
            val = flute_tone * phrase_env * 0.28
            
            if f_start_idx + k < num_samples:
                left_channel[f_start_idx + k] += val * 0.6
                right_channel[f_start_idx + k] += val * 0.6

    # 4. Master Limiting & Write PCM WAV
    with wave.open(str(raw_wav_path), "w") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        
        data = bytearray()
        for i in range(num_samples):
            # Soft saturation limiter
            l_val = math.tanh(left_channel[i]) * 24000.0
            r_val = math.tanh(right_channel[i]) * 24000.0
            
            l_val = max(-32767, min(32767, int(l_val)))
            r_val = max(-32767, min(32767, int(r_val)))
            data.extend(struct.pack("<hh", l_val, r_val))
            
        wav_file.writeframes(data)

def generate_music():
    """Stage 5: Generate authentic acoustic heritage documentary score with hall reverb."""
    print("--- Stage 5: Original Score Composition (Acoustic Heritage Physical Modeling) ---")
    start_time = time.time()
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    total_dur = sb.get("target_duration_seconds", 82)
    
    cache_key = compute_hash("acoustic_heritage_score_v3", total_dur)
    cached_score = AUDIO_DIR / f"score_{cache_key}.wav"
    target_score = AUDIO_DIR / "score_soundtrack.wav"
    
    if cached_score.exists():
        if not target_score.exists() or target_score.stat().st_size != cached_score.stat().st_size:
            shutil.copyfile(cached_score, target_score)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 5: Music", "score_full", "Acoustic-Heritage-KrarFlute", {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
        print(f"✓ Stage 5 Complete (Cached): {target_score}")
        return target_score

    # 1. Synthesize physical modeling audio
    raw_synth_wav = AUDIO_DIR / "synth_score_raw.wav"
    synthesize_rich_documentary_score(raw_synth_wav, total_dur)
    
    # 2. Apply rich acoustic hall reverberation & warm EQ via FFmpeg
    # aecho + lowpass warm filter creates an organic live recording room presence
    reverb_filter = "aecho=0.8:0.88:45|90:0.35|0.25,lowpass=f=4200,volume=1.3"
    cmd_reverb = [
        ffmpeg_bin, "-y",
        "-i", str(raw_synth_wav),
        "-af", reverb_filter,
        "-ar", "48000",
        str(cached_score)
    ]
    subprocess.run(cmd_reverb, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    if raw_synth_wav.exists():
        raw_synth_wav.unlink()
        
    shutil.copyfile(cached_score, target_score)
    latency = (time.time() - start_time) * 1000
    log_run("Stage 5: Music", "score_full", "Acoustic-Heritage-KrarFlute", {"duration_sec": total_dur}, latency_ms=latency, status="COMPOSED", cached=False)
    print(f"✓ Stage 5 Complete: Lush acoustic documentary score ready at {target_score}.")
    return target_score

if __name__ == "__main__":
    generate_music()
