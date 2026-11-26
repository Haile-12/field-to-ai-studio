"""Stage 5: Original music ingestion from ACE-Step 1.5, or explicit local acoustic fallback."""

import math
import random
import shutil
import struct
import subprocess
import time
import wave
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run

SAMPLE_RATE = 48000


def _harmonic_pluck(freq: float, dur: float, decay: float = 3.2) -> list[float]:
    n = int(dur * SAMPLE_RATE)
    w0, w1, w2 = 2 * math.pi * freq, 2 * math.pi * freq * 2.01, 2 * math.pi * freq * 3.02
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-decay * t) * (min(1.0, t / 0.005))
        out.append((0.70 * math.sin(w0 * t) + 0.22 * math.sin(w1 * t) + 0.08 * math.sin(w2 * t)) * env)
    return out


def _synthesize_clean_acoustic(out_wav: Path, total_dur: float, ffmpeg_bin: str) -> None:
    """Clean, noise-free Ethiopian pentatonic Krar + Washint harmonic underscore."""
    n_total = int(total_dur * SAMPLE_RATE)
    left = [0.0] * n_total
    right = [0.0] * n_total

    mid = [220.0, 246.94, 277.18, 329.63, 369.99, 440.0]
    for i in range(n_total):
        t = i / SAMPLE_RATE
        fade = min(1.0, t / 2.0) * min(1.0, max(0.0, (total_dur - t) / 3.0))
        drone = (0.11 * math.sin(2 * math.pi * 110.0 * t) + 0.07 * math.sin(2 * math.pi * 164.81 * t)) * fade
        left[i] += drone
        right[i] += drone

    rng = random.Random(555)
    t = 0.5
    while t < total_dur - 1.5:
        freq = rng.choice(mid[:5])
        pluck = _harmonic_pluck(freq, rng.uniform(1.6, 2.8))
        s_idx = int(t * SAMPLE_RATE)
        pan = rng.uniform(0.35, 0.65)
        for k, v in enumerate(pluck):
            if s_idx + k < n_total:
                left[s_idx + k] += v * 0.38 * (1.0 - pan)
                right[s_idx + k] += v * 0.38 * pan
        t += rng.uniform(0.7, 1.6)

    raw_tmp = out_wav.with_suffix(".raw.tmp.wav")
    try:
        with wave.open(str(raw_tmp), "w") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            buf = bytearray()
            for i in range(n_total):
                lv = max(-32767, min(32767, int(math.tanh(left[i]) * 22000)))
                rv = max(-32767, min(32767, int(math.tanh(right[i]) * 22000)))
                buf.extend(struct.pack("<hh", lv, rv))
            wf.writeframes(buf)

        subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(raw_tmp), "-af", "lowpass=f=4000,loudnorm=I=-18:TP=-2.0:LRA=10", "-ar", str(SAMPLE_RATE), str(out_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        raw_tmp.unlink(missing_ok=True)


def generate_music(settings: Settings | None = None) -> Path:
    settings = settings or load_settings()
    ensure_dirs(settings.audio_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)
    total_dur = sum(float(s["duration_sec"]) for s in storyboard["shots"])

    src_score = settings.acestep_audio_path
    if not src_score.exists():
        fallback_cand = settings.audio_dir / "candidate_1.wav"
        if fallback_cand.exists():
            src_score = fallback_cand
    target = settings.audio_dir / "score_soundtrack.wav"
    t0 = time.time()

    if src_score.exists():
        src_bytes = src_score.read_bytes()
        cache_key = compute_hash(src_bytes, total_dur, "ace-step-1.5")
        cached = settings.audio_dir / f"score_{cache_key}.wav"
        if cached.exists():
            shutil.copyfile(cached, target)
            log_run("Stage 5: Music", "score_full", "ace-step-1.5", {"cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
            return target

        fade_out_start = max(0.0, total_dur - 2.5)
        af = f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out_start}:d=2.5,loudnorm=I=-18:TP=-2.0:LRA=10"
        subprocess.run(
            [ffmpeg_bin, "-y", "-stream_loop", "-1", "-i", str(src_score), "-t", str(total_dur), "-af", af, "-ar", str(SAMPLE_RATE), "-ac", "2", str(cached)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        shutil.copyfile(cached, target)
        log_run("Stage 5: Music", "score_full", "ace-step-1.5", {"duration_sec": round(total_dur, 2)}, latency_ms=(time.time() - t0) * 1000, status="MASTERED")
        print(f"Stage 5 complete: ACE-Step 1.5 score mastered to {target.name}.")
        return target

    if not settings.allow_music_fallback:
        raise FileNotFoundError(
            f"Missing ACE-Step 1.5 score at {src_score}. "
            "Run notebooks/ace_step_music_kaggle.ipynb on Kaggle/Colab, or set ALLOW_MUSIC_FALLBACK=true in .env."
        )

    cache_key = compute_hash(total_dur, "local-acoustic-fallback-v1")
    cached = settings.audio_dir / f"score_{cache_key}.wav"
    if cached.exists():
        shutil.copyfile(cached, target)
        log_run("Stage 5: Music", "score_full", "local-acoustic-fallback", {"cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
        return target

    _synthesize_clean_acoustic(cached, total_dur, ffmpeg_bin)
    shutil.copyfile(cached, target)
    log_run("Stage 5: Music", "score_full", "local-acoustic-fallback", {"duration_sec": round(total_dur, 2)}, latency_ms=(time.time() - t0) * 1000, status="GENERATED")
    print(f"Stage 5 complete: local acoustic fallback score saved to {target.name}.")
    return target


if __name__ == "__main__":
    generate_music()
