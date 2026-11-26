"""Stage 5: Original music ingestion and mastering from ACE-Step 1.5 output."""

import shutil
import subprocess
import time
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run


def generate_music(settings: Settings | None = None) -> Path:
    settings = settings or load_settings()
    ensure_dirs(settings.audio_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)
    total_dur = sum(float(s["duration_sec"]) for s in storyboard["shots"])

    src_score = settings.acestep_audio_path
    if not src_score.exists():
        raise FileNotFoundError(
            f"Missing ACE-Step 1.5 score at {src_score}. "
            "Run notebooks/ace_step_music_kaggle.ipynb on Kaggle/Colab and save the generated WAV/MP3 there."
        )

    t0 = time.time()
    src_bytes = src_score.read_bytes()
    cache_key = compute_hash(src_bytes, total_dur, "ace-step-1.5")
    cached = settings.audio_dir / f"score_{cache_key}.wav"
    target = settings.audio_dir / "score_soundtrack.wav"

    if cached.exists():
        shutil.copyfile(cached, target)
        log_run("Stage 5: Music", "score_full", "ace-step-1.5", {"cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
        return target

    fade_out_start = max(0.0, total_dur - 2.5)
    af = (
        f"afade=t=in:st=0:d=1.5,"
        f"afade=t=out:st={fade_out_start}:d=2.5,"
        "loudnorm=I=-18:TP=-2.0:LRA=10"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-stream_loop", "-1",
        "-i", str(src_score),
        "-t", str(total_dur),
        "-af", af,
        "-ar", "48000", "-ac", "2",
        str(cached),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copyfile(cached, target)

    log_run("Stage 5: Music", "score_full", "ace-step-1.5", {"duration_sec": round(total_dur, 2)}, latency_ms=(time.time() - t0) * 1000, status="MASTERED")
    print(f"Stage 5 complete: ACE-Step 1.5 score mastered to {target.name}.")
    return target


if __name__ == "__main__":
    generate_music()
