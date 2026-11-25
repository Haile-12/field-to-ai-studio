"""
Stage 5: Original Score Composition — Ethiopian Acoustic Heritage Soundtrack.
Features:
- Pure harmonic acoustic plucks (Krar / Acoustic Guitar) without random white noise
- Warm resonant Washint flute motifs
- Deep acoustic cello drone
- 100% clean sound design: ZERO background hiss, ZERO metallic flutter echo
- Aligned to the 81.2-second synchronized storyboard timeline
"""

import math
import random
import struct
import time
import shutil
import subprocess
import wave
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

AUDIO_DIR = PROJECT_ROOT / "outputs" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 48000

def harmonic_pluck(freq: float, duration_sec: float, sample_rate: int = 48000, decay_rate: float = 3.5) -> list:
    """
    Synthesize pure, crystalline plucked string tone (Krar) without random noise.
    Uses additive harmonic synthesis: fundamental + 2nd harmonic + 3rd harmonic
    with natural exponential decay envelope.
    """
    num_samples = int(duration_sec * sample_rate)
    samples = []
    w0 = 2 * math.pi * freq
    w1 = 2 * math.pi * (freq * 2.01)
    w2 = 2 * math.pi * (freq * 3.02)

    for i in range(num_samples):
        t = i / sample_rate
        # Exponential string decay envelope
        env = math.exp(-decay_rate * t)
        # Gentle attack (5ms) to prevent clicks
        if t < 0.005:
            env *= (t / 0.005)
        # Pure harmonic tone
        tone = (math.sin(w0 * t) * 0.70 +
                math.sin(w1 * t) * 0.22 +
                math.sin(w2 * t) * 0.08)
        samples.append(tone * env)
    return samples

def flute_phrase(start_t: float, end_t: float, freq: float,
                 left_ch: list, right_ch: list, total_dur: float):
    """Lush, gentle washint flute melody swell with zero noise artifacts."""
    dur = end_t - start_t
    if end_t > total_dur:
        return
    n = int(dur * SAMPLE_RATE)
    s_idx = int(start_t * SAMPLE_RATE)
    w0 = 2 * math.pi * freq

    for k in range(n):
        t = k / SAMPLE_RATE
        # Gentle natural vibrato (4.8 Hz, +-4Hz depth)
        vibrato = math.sin(2 * math.pi * 4.8 * t) * 4.0
        f_inst = freq + vibrato
        w_inst = 2 * math.pi * f_inst
        # Pure flute fundamental + soft octave
        tone = math.sin(w_inst * t) * 0.80 + math.sin(w_inst * 2 * t) * 0.20
        # Smooth bell envelope
        env = math.sin(math.pi * (t / dur)) ** 1.5
        val = tone * env * 0.26
        if s_idx + k < len(left_ch):
            left_ch[s_idx + k] += val * 0.60
            right_ch[s_idx + k] += val * 0.60

def synthesize_clean_score(raw_wav_path: Path, total_dur: float):
    """Synthesize clean, noise-free Ethiopian acoustic score."""
    random.seed(888)
    n_total = int(total_dur * SAMPLE_RATE)
    left = [0.0] * n_total
    right = [0.0] * n_total

    # Ethiopian Tizita / Ambassel pentatonic frequencies
    bass = [110.0, 123.47, 138.59, 164.81, 185.0, 220.0]
    mid = [220.0, 246.94, 277.18, 329.63, 369.99, 440.0]
    high = [440.0, 493.88, 554.37, 659.25, 739.99, 880.0]

    # 1. Warm acoustic cello drone (continuous, smooth fade in/out)
    for i in range(n_total):
        t = i / SAMPLE_RATE
        fade = 1.0
        if t < 2.0:
            fade = t / 2.0
        elif t > total_dur - 3.0:
            fade = max(0.0, (total_dur - t) / 3.0)

        d1 = math.sin(2 * math.pi * 110.0 * t) * 0.12
        d2 = math.sin(2 * math.pi * 164.81 * t) * 0.08
        d3 = math.sin(2 * math.pi * 220.0 * t) * 0.05
        ambient = (d1 + d2 + d3) * fade
        left[i] += ambient * 0.70
        right[i] += ambient * 0.70

    # 2. Pure acoustic Krar plucks throughout 5 narrative movements
    rng = random.Random(555)
    t = 0.5
    while t < total_dur - 1.5:
        if t < 17.0:         # Chapter 1: The Roots (pastoral heritage)
            freq = rng.choice(mid[:4])
            dur_note = rng.uniform(2.0, 2.8)
            amp = 0.35
            gap = rng.uniform(1.2, 2.2)
        elif t < 33.0:       # Chapter 2: The Journey (curious, ascending)
            freq = rng.choice(mid)
            dur_note = rng.uniform(1.2, 1.8)
            amp = 0.40
            gap = rng.uniform(0.7, 1.4)
        elif t < 42.0:       # Chapter 3: The Transformation (solemn reflection)
            freq = rng.choice(bass[2:] + mid[:2])
            dur_note = rng.uniform(2.5, 3.2)
            amp = 0.45
            gap = rng.uniform(1.5, 2.4)
        elif t < 66.0:       # Chapter 4: EthioCropAI (rhythmic innovation)
            freq = rng.choice(mid + high[:3])
            dur_note = rng.uniform(0.9, 1.4)
            amp = 0.40
            gap = rng.uniform(0.45, 0.9)
        else:                # Chapter 5: Back to the Field (triumphant homecoming)
            freq = rng.choice(mid[:5])
            dur_note = rng.uniform(2.5, 3.5)
            amp = 0.50
            gap = rng.uniform(1.0, 1.8)

        pluck = harmonic_pluck(freq, dur_note, SAMPLE_RATE, decay_rate=3.0)
        s_idx = int(t * SAMPLE_RATE)
        pan = rng.uniform(0.35, 0.65)
        for k, v in enumerate(pluck):
            if s_idx + k < n_total:
                left[s_idx + k] += v * amp * (1.0 - pan)
                right[s_idx + k] += v * amp * pan
        t += gap

    # 3. Breathy Washint flute motifs at emotional peaks
    flute_phrases = [
        (1.5, 6.5, 440.0),    # Roots opening
        (9.0, 14.5, 493.88),  # Proverb motif
        (33.0, 38.0, 554.37), # Epiphany
        (60.0, 65.0, 369.99), # EthioCropAI bridge
        (68.0, 75.0, 440.0),  # Return to field
        (76.0, 81.0, 329.63), # Final triumphant resolution
    ]
    for fs, fe, freq in flute_phrases:
        flute_phrase(fs, fe, freq, left, right, total_dur)

    # 4. Soft saturation limiter & write 16-bit PCM WAV
    with wave.open(str(raw_wav_path), "w") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        data = bytearray()
        for i in range(n_total):
            lv = max(-32767, min(32767, int(math.tanh(left[i]) * 24000)))
            rv = max(-32767, min(32767, int(math.tanh(right[i]) * 24000)))
            data.extend(struct.pack("<hh", lv, rv))
        wav.writeframes(data)

def generate_music():
    """Stage 5: Generate clean, noise-free Ethiopian acoustic score."""
    print("--- Stage 5: Original Score Composition (Clean Acoustic Krar + Washint) ---")
    start_time = time.time()
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    total_dur = float(sb.get("target_duration_seconds", 81))

    cache_key = compute_hash("clean_score_v6_no_noise", total_dur)
    cached_score = AUDIO_DIR / f"score_{cache_key}.wav"
    target_score = AUDIO_DIR / "score_soundtrack.wav"

    if cached_score.exists():
        if not target_score.exists() or target_score.stat().st_size != cached_score.stat().st_size:
            shutil.copyfile(cached_score, target_score)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 5: Music", "score_full", "Clean-Acoustic-KrarFlute-v6",
                {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
        print(f"✓ Stage 5 Complete (Cached): {target_score}")
        return target_score

    raw_wav = AUDIO_DIR / "score_clean_raw.wav"
    synthesize_clean_score(raw_wav, total_dur)

    # Apply gentle lowpass to ensure warm, noise-free analog presence
    # (No harsh aecho filter)
    filter_chain = "lowpass=f=4200,volume=0.88,loudnorm=I=-18:TP=-2.0:LRA=10"
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(raw_wav),
        "-af", filter_chain,
        "-ar", str(SAMPLE_RATE),
        str(cached_score)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if raw_wav.exists():
        raw_wav.unlink()

    shutil.copyfile(cached_score, target_score)
    latency = (time.time() - start_time) * 1000
    log_run("Stage 5: Music", "score_full", "Clean-Acoustic-KrarFlute-v6",
            {"duration_sec": total_dur}, latency_ms=latency, status="COMPOSED", cached=False)
    print(f"✓ Stage 5 Complete: Pure noise-free acoustic score ready at {target_score}.")
    return target_score

if __name__ == "__main__":
    generate_music()
