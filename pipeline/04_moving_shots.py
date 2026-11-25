"""
Stage 4: Moving Shots — 24fps Cinematic Camera Motion.
Features:
- Oversampled 2× canvas eliminate sub-pixel jitter and flickering
- Smooth directional camera drift tailored to narrative beats
- Graded with documentary warmth, gentle film contrast, and subtle grain
- Shot 10 includes the elegant "Made with AI · EthioCropAI" disclosure overlay
"""

import time
import shutil
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

VIDEO_DIR = PROJECT_ROOT / "outputs" / "video"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"

def _build_motion_filter(shot_id: str, duration_sec: float,
                          width: int, height: int, aspect: str) -> str:
    fps = 24
    total_frames = int(duration_sec * fps)

    if shot_id == "shot_01":
        # Slow drone push-in across valley
        motion = (
            f"zoompan=z='min(1+on*0.00035,1.08)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.14,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_02":
        # Smooth horizontal track left-to-right across village
        motion = (
            f"zoompan=z='1.06':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.24,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_03":
        # Slow push-in toward laptop screen
        motion = (
            f"zoompan=z='min(1+on*0.00045,1.10)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.06,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_04":
        # Slow intimate push-in on profile at window
        motion = (
            f"zoompan=z='min(1+on*0.00040,1.09)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_05":
        # Pull-back revealing dual screens
        motion = (
            f"zoompan=z='max(1.10-on*0.00035,1.01)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id in ("shot_06", "shot_07"):
        # UI diagnostic scan: smooth slow pan across telemetry
        motion = (
            f"zoompan=z='min(1+on*0.00028,1.07)':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.18,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_08":
        # Command center: slow right-to-left pan
        motion = (
            f"zoompan=z='1.06':"
            f"x='max(iw-iw/zoom-(on*0.20),iw/2-(iw/zoom/2))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_09":
        # Deep emotional push-in on hands holding crop leaf
        motion = (
            f"zoompan=z='min(1+on*0.00050,1.11)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.04,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    else:
        # Shot 10: triumphant pull-back to mountains
        motion = (
            f"zoompan=z='max(1.08-on*0.00035,1.01)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='max(ih/2-(ih/zoom/2)-on*0.06,0)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )

    # Professional color grading: rich contrast, natural tones
    grade = "eq=contrast=1.08:brightness=0.008:saturation=1.14"
    sharpen = "unsharp=luma_msize_x=3:luma_msize_y=3:luma_amount=0.4"
    vignette = "vignette=angle=0.25:mode=forward"
    grain = "noise=alls=2:allf=t+u"
    fade_in = "fade=t=in:st=0:d=0.4:alpha=0"
    fade_out = f"fade=t=out:st={duration_sec - 0.4}:d=0.4:alpha=0"

    filters = [motion, grade, sharpen, vignette, grain, fade_in, fade_out]

    # In Shot 10, burn in the clean, elegant AI disclosure badge in the final 2.5 seconds
    if shot_id == "shot_10":
        fs = 34 if aspect == "9_16" else 38
        y_pos = height - 140 if aspect == "9_16" else height - 90
        start_badge = max(0.5, duration_sec - 2.5)
        badge_text = "Made with AI  ·  EthioCropAI"
        badge_dt = (
            f"drawtext=text='{badge_text}':fontsize={fs}:fontcolor=0xEEEEEE:"
            f"borderw=3:bordercolor=black:x=(w-text_w)/2:y={y_pos}:"
            f"enable='gte(t,{start_badge})'"
        )
        filters.append(badge_dt)

    return ",".join(filters)

def create_cinematic_clip(ffmpeg_bin: str, image_path: Path, output_path: Path,
                           shot_id: str, duration_sec: float, aspect: str):
    out_w, out_h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    over_w, over_h = out_w * 2, out_h * 2

    prescale = f"scale={over_w}:{over_h}:flags=lanczos"
    motion_grade = _build_motion_filter(shot_id, duration_sec, out_w, out_h, aspect)
    full_filter = f"{prescale},{motion_grade}"

    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1",
        "-framerate", "24",
        "-i", str(image_path),
        "-vf", full_filter,
        "-c:v", "libx264",
        "-t", str(duration_sec),
        "-pix_fmt", "yuv420p",
        "-r", "24",
        "-preset", "fast",
        "-crf", "17",
        str(output_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error on {shot_id}:\n{res.stderr.decode('utf-8', errors='ignore')[-600:]}")

def generate_moving_shots():
    """Stage 4: Generate 24fps motion clips locked to synchronized duration."""
    print("--- Stage 4: Moving Shots (Flicker-Free, Synced 24fps Motion) ---")
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])

    for shot in shots:
        s_id = shot["id"]
        duration = shot["duration_sec"]

        for aspect in ["9_16", "16_9"]:
            kf_path = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"
            if not kf_path.exists():
                raise FileNotFoundError(f"Keyframe missing: {kf_path}")

            with open(kf_path, "rb") as f:
                kf_bytes = f.read()

            start_time = time.time()
            cache_key = compute_hash(s_id, kf_bytes, duration, aspect, "synced_motion_v6")
            cached_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}_{cache_key}.mp4"
            target_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"

            if cached_clip.exists():
                if not target_clip.exists() or target_clip.stat().st_size != cached_clip.stat().st_size:
                    shutil.copyfile(cached_clip, target_clip)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 4: MovingShots", s_id, "FFmpeg-SyncedMotion",
                        {"aspect": aspect, "cached": True},
                        latency_ms=latency, status="CACHE_HIT", cached=True)
                print(f"  CACHE_HIT  {s_id}_{aspect} ({duration}s)")
                continue

            create_cinematic_clip(ffmpeg_bin, kf_path, cached_clip, s_id, duration, aspect)
            shutil.copyfile(cached_clip, target_clip)

            latency = (time.time() - start_time) * 1000
            log_run("Stage 4: MovingShots", s_id, "FFmpeg-SyncedMotion",
                    {"aspect": aspect, "duration_sec": duration},
                    latency_ms=latency, status="SYNTHESIZED", cached=False)
            print(f"  RENDERED   {s_id}_{aspect} ({duration}s)")

    print(f"✓ Stage 4 Complete: All synchronized motion clips ready in {VIDEO_DIR}.")
    return True

if __name__ == "__main__":
    generate_moving_shots()
