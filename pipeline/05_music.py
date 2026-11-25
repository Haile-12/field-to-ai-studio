"""
Stage 5: Original Score Synthesis — Ethiopian Heritage Documentary Music.

Generates a 95-second original score (90s film + 5s tail) using physical modeling:
- Karplus-Strong plucked strings (krar / acoustic guitar)
- Additive synthesis breathy washint flute with vibrato
- Sub-bass drone pad throughout

NO bird sounds. NO ambient nature FX. Pure music only.

5 emotional movements mapped to the story chapters:
  0-20s   cue_roots       Contemplative, earthy highland nostalgia
  20-38s  cue_journey     Curious ascending intellectual momentum
  38-47s  cue_epiphany    Solemn deep reflection
  47-73s  cue_innovation  Purposeful rhythmic optimism
  73-90s  cue_return      Triumphant emotional homecoming

Applied post-processing via FFmpeg:
- Hall reverb simulation (aecho)
- Warm analog lowpass (8 kHz rolloff)
- Subtle stereo widening
- Final loudnorm to -18 LUFS (leaves headroom for voice mix)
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
TOTAL_DUR = 95  # 90s film + 5s tail fade


def _karplus(freq: float, dur: float, decay=0.993) -> list:
    """Karplus-Strong physical string model — krar / acoustic guitar pluck."""
    buf_len = max(2, int(SAMPLE_RATE / freq))
    rng = random.Random(int(freq * 1000))
    buf = [rng.uniform(-1.0, 1.0) for _ in range(buf_len)]
    n = int(dur * SAMPLE_RATE)
    out = []
    idx = 0
    prev = 0.0
    for _ in range(n):
        new_v = 0.5 * (buf[idx] + prev) * decay
        prev = buf[idx]
        buf[idx] = new_v
        out.append(new_v)
        idx = (idx + 1) % buf_len
    return out


def _flute_phrase(start_t: float, end_t: float, freq: float,
                   left_ch: list, right_ch: list):
    """Additive synthesis breathy washint flute phrase with vibrato envelope."""
    dur = end_t - start_t
    if end_t > TOTAL_DUR:
        return
    n = int(dur * SAMPLE_RATE)
    s_idx = int(start_t * SAMPLE_RATE)
    for k in range(n):
        t = k / SAMPLE_RATE
        vibrato = math.sin(2 * math.pi * 5.2 * t) * 5.5  # 5.2 Hz, ±5.5 Hz depth
        f = freq + vibrato
        # Fundamental + 2nd harmonic + breath noise approximation
        tone = (math.sin(2 * math.pi * f * t) * 0.65 +
                math.sin(2 * math.pi * f * 2 * t) * 0.22 +
                math.sin(2 * math.pi * f * 3 * t) * 0.08)
        # Smooth phrase envelope: slow attack, long sustain, gentle release
        env = math.sin(math.pi * (t / dur)) ** 1.3
        val = tone * env * 0.30
        if s_idx + k < len(left_ch):
            left_ch[s_idx + k] += val * 0.55
            right_ch[s_idx + k] += val * 0.65  # slight stereo spread


def synthesize_score(raw_wav_path: Path):
    """
    Synthesize the full heritage documentary score with no bird sounds.
    Pure music: plucked strings + breathy flute + sub-bass drone.
    """
    random.seed(777)
    n_total = int(TOTAL_DUR * SAMPLE_RATE)
    left = [0.0] * n_total
    right = [0.0] * n_total

    # Ethiopian Tizita / Ambassel pentatonic scale
    bass   = [110.0, 123.47, 138.59, 164.81, 185.0, 220.0]
    mid    = [220.0, 246.94, 277.18, 329.63, 369.99, 440.0]
    high   = [440.0, 493.88, 554.37, 659.25, 739.99, 880.0]

    # --- 1. Continuous sub-bass drone pad (whole film) ---
    for i in range(n_total):
        t = i / SAMPLE_RATE
        fade = 1.0
        if t < 2.5:
            fade = t / 2.5                           # 2.5s fade-in
        elif t > TOTAL_DUR - 5.0:
            fade = max(0.0, (TOTAL_DUR - t) / 5.0)  # 5s fade-out

        d1 = math.sin(2 * math.pi * 110.0 * t) * 0.14
        d2 = math.sin(2 * math.pi * 164.81 * t) * 0.09
        d3 = math.sin(2 * math.pi * 220.0 * t) * 0.06
        ambient = (d1 + d2 + d3) * fade
        left[i] += ambient * 0.75
        right[i] += ambient * 0.75

    # --- 2. Plucked krar notes per chapter movement ---
    rng = random.Random(42)
    t = 0.5
    while t < TOTAL_DUR - 2.0:
        if t < 20.0:          # cue_roots: gentle, unhurried
            freq = rng.choice(mid[:4])
            dur_note = rng.uniform(2.0, 3.0)
            amp = 0.38
            gap = rng.uniform(1.0, 2.0)
        elif t < 38.0:        # cue_journey: building pace
            freq = rng.choice(mid)
            dur_note = rng.uniform(1.4, 2.0)
            amp = 0.42
            gap = rng.uniform(0.6, 1.2)
        elif t < 47.0:        # cue_epiphany: solemn deep
            freq = rng.choice(bass[2:] + mid[:2])
            dur_note = rng.uniform(2.5, 3.5)
            amp = 0.48
            gap = rng.uniform(1.5, 2.5)
        elif t < 73.0:        # cue_innovation: active rhythmic
            freq = rng.choice(mid + high[:3])
            dur_note = rng.uniform(0.8, 1.4)
            amp = 0.44
            gap = rng.uniform(0.35, 0.75)
        else:                 # cue_return: rich triumphant homecoming
            freq = rng.choice(mid[:5])
            dur_note = rng.uniform(2.5, 4.0)
            amp = 0.52
            gap = rng.uniform(0.8, 1.6)

        pluck = _karplus(freq, dur_note)
        s_idx = int(t * SAMPLE_RATE)
        pan = rng.uniform(0.30, 0.70)
        for k, v in enumerate(pluck):
            if s_idx + k < n_total:
                left[s_idx + k] += v * amp * (1.0 - pan)
                right[s_idx + k] += v * amp * pan
        t += gap

    # --- 3. Washint flute phrases at emotional peaks ---
    flute_phrases = [
        (1.5,  7.0,  440.0),   # roots opening phrase
        (11.0, 17.0, 493.88),  # roots second phrase
        (33.0, 38.5, 554.37),  # epiphany
        (68.0, 74.5, 369.99),  # innovation → return bridge
        (75.0, 83.0, 440.0),   # return climax
        (85.0, 90.0, 329.63),  # final resolution
    ]
    for fs, fe, freq in flute_phrases:
        _flute_phrase(fs, fe, freq, left, right)

    # --- 4. Soft saturation limiter + write stereo WAV ---
    with wave.open(str(raw_wav_path), "w") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        data = bytearray()
        for i in range(n_total):
            lv = max(-32767, min(32767, int(math.tanh(left[i]) * 26000)))
            rv = max(-32767, min(32767, int(math.tanh(right[i]) * 26000)))
            data.extend(struct.pack("<hh", lv, rv))
        wav.writeframes(data)


def generate_music():
    """Stage 5: Compose and process the original heritage documentary score."""
    print("--- Stage 5: Original Score (Krar + Washint, No Bird/Ambient FX) ---")
    start_time = time.time()
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    total_dur = sb.get("target_duration_seconds", 90)

    cache_key = compute_hash("heritage_score_v5_no_birds", total_dur, TOTAL_DUR)
    cached_score = AUDIO_DIR / f"score_{cache_key}.wav"
    target_score = AUDIO_DIR / "score_soundtrack.wav"

    if cached_score.exists():
        if not target_score.exists() or \
                target_score.stat().st_size != cached_score.stat().st_size:
            shutil.copyfile(cached_score, target_score)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 5: Music", "score_full", "Acoustic-Heritage-v5",
                {"cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
        print(f"✓ Stage 5 Complete (Cached): {target_score}")
        return target_score

    # Synthesize raw physical model
    raw_wav = AUDIO_DIR / "score_raw_v5.wav"
    print("  Synthesizing krar + washint score (no birds, no ambient FX)...")
    synthesize_score(raw_wav)

    # Post-process: hall reverb + warm analog rolloff + loudnorm
    reverb_af = (
        "aecho=0.75:0.82:50|100:0.30|0.20,"   # natural hall reverb
        "lowpass=f=7500,"                       # warm analog rolloff
        "equalizer=f=200:t=q:w=0.9:g=1.5,"    # warmth boost
        "loudnorm=I=-18:TP=-2.0:LRA=11"        # broadcast-safe loudness
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(raw_wav),
        "-af", reverb_af,
        "-ar", str(SAMPLE_RATE),
        str(cached_score)
    ]
    subprocess.run(cmd, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if raw_wav.exists():
        raw_wav.unlink()

    shutil.copyfile(cached_score, target_score)
    latency = (time.time() - start_time) * 1000
    log_run("Stage 5: Music", "score_full", "Acoustic-Heritage-v5",
            {"duration_sec": TOTAL_DUR}, latency_ms=latency, status="COMPOSED", cached=False)
    print(f"✓ Stage 5 Complete: Score ready at {target_score}")
    return target_score


if __name__ == "__main__":
    generate_music()
