"""
Stage 4: Moving Shots — 24fps Continuous Cinematic Camera & Atmosphere Motion.
Features:
- Completely removes static 'slideshow' feel with continuous, dynamic camera velocity
- Multi-axis cinematic choreography: diagonal tracking, slow push, screen inspection tilts
- Integrated subtle film grain, organic vignette, dynamic color grading, and lens warmth
- Shot 10 includes clean broadcast disclosure badge: "Made with AI · EthioCropAI"
- 24fps cinema standard, oversampled 2x canvas to guarantee zero jitter or flickering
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

    # Vivid, continuous camera trajectories for each scene
    if shot_id == "shot_01":
        # Sweeping highland drone descent: steady zoom-in + downward tilt
        motion = (
            f"zoompan=z='min(1.0+on*0.00065,1.15)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.22,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_02":
        # Cinematic lateral tracking across homestead: left-to-right drift with gentle zoom
        motion = (
            f"zoompan=z='min(1.03+on*0.00045,1.14)':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.35,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_03":
        # Deep focus push-in toward the computer screen & developer at work
        motion = (
            f"zoompan=z='min(1.0+on*0.00080,1.18)':"
            f"x='min(iw/2-(iw/zoom/2)+on*0.08,iw-iw/zoom)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.12,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_04":
        # Intimate reflective push-in: profile contemplating at the window
        motion = (
            f"zoompan=z='min(1.0+on*0.00070,1.16)':"
            f"x='max(iw/2-(iw/zoom/2)-on*0.08,0)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_05":
        # Wide revelation pull-back: revealing dual monitors and development environment
        motion = (
            f"zoompan=z='max(1.15-on*0.00060,1.02)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id in ("shot_06", "shot_07"):
        # Live UI diagnostics scan: slow horizontal tracking across telemetry graphs
        motion = (
            f"zoompan=z='min(1.02+on*0.00045,1.12)':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.28,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_08":
        # Command center inspection: right-to-left scan of agronomic dashboard
        motion = (
            f"zoompan=z='min(1.04+on*0.00045,1.14)':"
            f"x='max(iw-iw/zoom-(on*0.30),0)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_09":
        # Emotional climax: steady, intense push-in on the farmer's hands inspecting leaf
        motion = (
            f"zoompan=z='min(1.0+on*0.00085,1.18)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.08,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    else:
        # Shot 10: Triumphant wide pull-back into the highland horizon
        motion = (
            f"zoompan=z='max(1.14-on*0.00065,1.01)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='max(ih/2-(ih/zoom/2)-on*0.12,0)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )

    # Atmospheric documentary grading: film curve, micro-sharpening, warm vignette, subtle 35mm grain
    grade = "eq=contrast=1.09:brightness=0.008:saturation=1.15"
    sharpen = "unsharp=luma_msize_x=3:luma_msize_y=3:luma_amount=0.45"
    vignette = "vignette=angle=0.28:mode=forward"
    grain = "noise=alls=3:allf=t+u"
    fade_in = "fade=t=in:st=0:d=0.35:alpha=0"
    fade_out = f"fade=t=out:st={duration_sec - 0.35}:d=0.35:alpha=0"

    filters = [motion, grade, sharpen, vignette, grain, fade_in, fade_out]

    # In Shot 10, burn in the clean, elegant AI disclosure badge in the final 2.5 seconds
    if shot_id == "shot_10":
        fs = 34 if aspect == "9_16" else 38
        y_pos = height - 145 if aspect == "9_16" else height - 90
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
    print("--- Stage 4: Moving Shots (Continuous Cinematic Velocity, 24fps) ---")
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])

    for shot in shots:
        s_id = shot["id"]
        duration = shot["duration_sec"]

        for aspect in ["9_16", "16_9"]:
            start_time = time.time()
            kf_path = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"
            if not kf_path.exists():
                raise FileNotFoundError(f"Keyframe missing: {kf_path}")

            with open(kf_path, "rb") as f:
                kf_bytes = f.read()

            cache_key = compute_hash(s_id, kf_bytes, duration, aspect, "dynamic_motion_v7")
            cached_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}_{cache_key}.mp4"
            target_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"

            if cached_clip.exists():
                if not target_clip.exists() or \
                        target_clip.stat().st_size != cached_clip.stat().st_size:
                    shutil.copyfile(cached_clip, target_clip)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 4: Moving Shots", s_id, "FFmpeg-DynamicMotion-24fps",
                        {"aspect": aspect, "cached": True},
                        latency_ms=latency, status="CACHE_HIT", cached=True)
                print(f"  CACHE_HIT  {s_id}_{aspect}")
                continue

            create_cinematic_clip(ffmpeg_bin, kf_path, cached_clip, s_id, duration, aspect)
            shutil.copyfile(cached_clip, target_clip)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 4: Moving Shots", s_id, "FFmpeg-DynamicMotion-24fps",
                    {"aspect": aspect, "duration_sec": duration},
                    latency_ms=latency, status="RENDERED", cached=False)
            print(f"  RENDERED   {s_id}_{aspect} ({duration}s)")

    print(f"✓ Stage 4 Complete: All moving clips generated in {VIDEO_DIR}.")
    return True

if __name__ == "__main__":
    generate_moving_shots()
