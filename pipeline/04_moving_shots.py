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
    return ""


def _adapt_video_clip(ffmpeg_bin: str, src_clip: Path, out_clip: Path, shot_id: str, duration_sec: float, aspect: str) -> None:
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    fade_parts = []
    if shot_id == "shot_01":
        fade_parts.append("fade=t=in:st=0:d=0.45")
    if shot_id == "shot_10":
        fade_parts.append(f"fade=t=out:st={max(0.0, duration_sec - 0.50):.2f}:d=0.50")
    fade_filter = ("," + ",".join(fade_parts)) if fade_parts else ""
    vf = (
        f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"fps=24,eq=contrast=1.06:saturation=1.10"
        + fade_filter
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


def _motion_expr(shot_id: str, frames: int) -> tuple[str, str, str]:
    """Return varied cinematic Ken Burns (z, x, y) expressions per shot."""
    n = max(1, frames - 1)
    idx = int(shot_id.split("_")[-1]) if "_" in shot_id else 1
    mode = idx % 5
    if mode == 1:
        # Smooth push-in toward upper-center
        return (
            f"1.0+0.20*on/{n}",
            "iw/2-(iw/zoom/2)",
            f"ih*0.42-(ih/zoom*0.42)",
        )
    if mode == 2:
        # Horizontal pan left-to-right at 1.18x
        return (
            "1.18",
            f"(iw-iw/zoom)*on/{n}",
            "ih/2-(ih/zoom/2)",
        )
    if mode == 3:
        # Gentle pull-back reveal from 1.22x to 1.00x
        return (
            f"1.22-0.22*on/{n}",
            "iw/2-(iw/zoom/2)",
            "ih/2-(ih/zoom/2)",
        )
    if mode == 4:
        # Horizontal pan right-to-left with slight zoom-in
        return (
            f"1.12+0.08*on/{n}",
            f"(iw-iw/zoom)*(1.0-on/{n})",
            "ih*0.45-(ih/zoom*0.45)",
        )
    # mode == 0: diagonal drift + push-in
    return (
        f"1.04+0.18*on/{n}",
        f"(iw-iw/zoom)*0.25+(iw-iw/zoom)*0.50*on/{n}",
        f"(ih-ih/zoom)*0.60-(ih-ih/zoom)*0.30*on/{n}",
    )


def _render_ffmpeg_fallback(ffmpeg_bin: str, kf_path: Path, out_clip: Path, shot_id: str, duration_sec: float, aspect: str) -> None:
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    frames = max(1, round(duration_sec * 24))
    z_expr, x_expr, y_expr = _motion_expr(shot_id, frames)
    fade_parts = []
    if shot_id == "shot_01":
        fade_parts.append("fade=t=in:st=0:d=0.45")
    if shot_id == "shot_10":
        fade_parts.append(f"fade=t=out:st={max(0.0, duration_sec - 0.50):.2f}:d=0.50")
    fade_filter = ("," + ",".join(fade_parts)) if fade_parts else ""
    vf = (
        f"scale={w*2}:{h*2}:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':"
        f"d={frames}:s={w}x{h}:fps=24,"
        "eq=contrast=1.10:brightness=0.01:saturation=1.16,"
        "vignette=angle=0.22"
        + fade_filter
        + _disclosure_filter(shot_id, duration_sec, h, aspect)
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1", "-framerate", "24", "-i", str(kf_path),
        "-vf", vf,
        "-t", str(duration_sec),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-preset", "fast", "-crf", "15",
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

    for i, shot in enumerate(storyboard["shots"]):
        shot_id = shot["id"]
        # Add 0.36s overlap tail on shots 1..9 for seamless xfade cross-dissolves in Stage 6
        xfade_pad = 0.36 if i < len(storyboard["shots"]) - 1 else 0.0
        duration = round(float(shot["duration_sec"]) + xfade_pad, 3)

        for aspect in ["9_16", "16_9"]:
            t0 = time.time()
            wan_clip = _find_wan2_clip(settings.wan2_video_dir, shot_id, aspect)

            if wan_clip is not None:
                src_bytes = wan_clip.read_bytes()
                model_name = "wan2.2-ti2v-5b"
                cache_key = compute_hash(shot_id, src_bytes, duration, aspect, model_name, "v5_xfade_smooth")
            elif settings.allow_motion_fallback:
                kf_path = settings.keyframes_dir / aspect / f"{shot_id}.png"
                if not kf_path.exists():
                    raise FileNotFoundError(f"Keyframe missing: {kf_path}")
                src_bytes = kf_path.read_bytes()
                model_name = "ffmpeg-zoompan-fallback"
                cache_key = compute_hash(shot_id, src_bytes, duration, aspect, model_name, "v5_xfade_smooth")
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
