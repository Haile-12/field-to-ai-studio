"""Stage 4: Moving shots (ingests Wan 2.2 / HunyuanVideo clips, or optional FFmpeg motion fallback)."""

import shutil
import subprocess
import time
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run


def _find_wan2_clip(wan_dir: Path, shot_id: str, aspect: str) -> Path | None:
    candidates = [
        wan_dir / f"{shot_id}_{aspect}.mp4",
        wan_dir / f"clip_{shot_id}_{aspect}.mp4",
        wan_dir / f"wan2_{shot_id}_{aspect}.mp4",
        wan_dir / f"{shot_id}.mp4",
        wan_dir / f"clip_{shot_id}.mp4",
        wan_dir / f"wan2_{shot_id}.mp4",
    ]
    for path in candidates:
        if path.exists() and path.stat().st_size > 10_000:
            return path
    return None


def _disclosure_filter(shot_id: str, duration_sec: float, height: int, aspect: str) -> str:
    if shot_id != "shot_10":
        return ""
    fs = 34 if aspect == "9_16" else 38
    y_pos = height - 145 if aspect == "9_16" else height - 90
    start_t = max(0.5, duration_sec - 2.5)
    return (
        f",drawtext=text='Made with AI  ·  EthioCropAI':fontsize={fs}:fontcolor=0xEEEEEE:"
        f"borderw=3:bordercolor=black:x=(w-text_w)/2:y={y_pos}:enable='gte(t,{start_t})'"
    )


def _adapt_video_clip(ffmpeg_bin: str, src_clip: Path, out_clip: Path, shot_id: str, duration_sec: float, aspect: str) -> None:
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    vf = (
        f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"fps=24,eq=contrast=1.06:saturation=1.10,"
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0.0, duration_sec - 0.35)}:d=0.35"
        + _disclosure_filter(shot_id, duration_sec, h, aspect)
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-stream_loop", "-1",
        "-i", str(src_clip),
        "-t", str(duration_sec),
        "-vf", vf,
        "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "17",
        str(out_clip),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.decode("utf-8", errors="ignore")[-600:])


def _render_ffmpeg_fallback(ffmpeg_bin: str, kf_path: Path, out_clip: Path, shot_id: str, duration_sec: float, aspect: str) -> None:
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    frames = int(duration_sec * 24)
    vf = (
        f"scale={w*2}:{h*2}:flags=lanczos,"
        f"zoompan=z='min(1.0+on*0.0006,1.14)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={w}x{h}:fps=24,"
        f"eq=contrast=1.08:saturation=1.12,"
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0.0, duration_sec - 0.35)}:d=0.35"
        + _disclosure_filter(shot_id, duration_sec, h, aspect)
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1", "-framerate", "24", "-i", str(kf_path),
        "-vf", vf,
        "-t", str(duration_sec),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-preset", "fast", "-crf", "17",
        str(out_clip),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.decode("utf-8", errors="ignore")[-600:])


def generate_moving_shots(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    ensure_dirs(settings.video_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)

    for shot in storyboard["shots"]:
        shot_id = shot["id"]
        duration = float(shot["duration_sec"])

        for aspect in ["9_16", "16_9"]:
            t0 = time.time()
            wan_clip = _find_wan2_clip(settings.wan2_video_dir, shot_id, aspect)

            if wan_clip is not None:
                src_bytes = wan_clip.read_bytes()
                model_name = "wan2.2-ti2v-5b"
                cache_key = compute_hash(shot_id, src_bytes, duration, aspect, model_name)
            elif settings.allow_motion_fallback:
                kf_path = settings.keyframes_dir / aspect / f"{shot_id}.png"
                if not kf_path.exists():
                    raise FileNotFoundError(f"Keyframe missing: {kf_path}")
                src_bytes = kf_path.read_bytes()
                model_name = "ffmpeg-zoompan-fallback"
                cache_key = compute_hash(shot_id, src_bytes, duration, aspect, model_name)
            else:
                raise FileNotFoundError(
                    f"Missing Wan 2.2 video clip for {shot_id} ({aspect}) in {settings.wan2_video_dir}. "
                    "Run notebooks/wan2-1-i2v-kaggle-video.ipynb on Kaggle GPU and place clips there, "
                    "or set ALLOW_MOTION_FALLBACK=true in .env."
                )

            cached = settings.video_dir / f"clip_{shot_id}_{aspect}_{cache_key}.mp4"
            target = settings.video_dir / f"clip_{shot_id}_{aspect}.mp4"

            if cached.exists():
                shutil.copyfile(cached, target)
                log_run("Stage 4: Moving Shots", shot_id, model_name, {"aspect": aspect, "cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
                continue

            if wan_clip is not None:
                _adapt_video_clip(ffmpeg_bin, wan_clip, cached, shot_id, duration, aspect)
            else:
                _render_ffmpeg_fallback(ffmpeg_bin, settings.keyframes_dir / aspect / f"{shot_id}.png", cached, shot_id, duration, aspect)

            shutil.copyfile(cached, target)
            log_run("Stage 4: Moving Shots", shot_id, model_name, {"aspect": aspect, "duration_sec": duration}, latency_ms=(time.time() - t0) * 1000, status="RENDERED")

    print("Stage 4 complete: moving shots ready.")
    return True


if __name__ == "__main__":
    generate_moving_shots()
