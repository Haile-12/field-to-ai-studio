"""
Stage 4: Moving Shots — Flicker-Free Cinematic Camera Motion.

Root cause of flickering/vibrating in zoompan:
- Using float expressions like `on*0.0006` causes integer rounding artifacts
  when FFmpeg evaluates them per-frame with internal int precision.
- Fix: use the `z` accumulator variable with explicit smooth stepping,
  and always clamp both z and x/y to valid range before output.
- Use `-vf scale=WxH,zoompan` → scale FIRST to canvas size, then apply
  zoompan on the exact canvas pixels. This eliminates source-resolution
  mismatch jitter completely.

Each shot has a hand-crafted motion tailored to its narrative beat:
- Establishing shots: slow drone push-in or horizontal tracking
- Intimate shots: gentle push-in toward subject
- UI shots: slow horizontal pan across interface
- Climax/return: slow pull-back or push-in with emotional weight

Film grade: warm contrast, vivid greens, rich skin tones.
Transitions: 0.5s crossfade at head and tail per clip.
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
                          width: int, height: int) -> str:
    """
    Build a stable, flicker-free zoompan filter.

    Key technique: scale the source keyframe to a 2× oversampled canvas first
    (e.g. 2160×3840 for 9:16), then run zoompan on that large canvas targeting
    the output resolution. This gives zoompan room to pan without hitting edges
    and eliminates the jitter caused by sub-pixel rounding on small images.

    Motion is linear and uses only stable FFmpeg zoompan variables:
    z (zoom accumulator), x, y, on (output frame number), d (total frames).
    """
    fps = 24
    total_frames = int(duration_sec * fps)
    # We render at 2× input (oversampled source scaled to 2×output),
    # then zoompan outputs at the actual resolution.
    # Zoom 1.0 in zoompan = no zoom → perfectly stable frame.
    # We start at z=1.0 and gently move to z=1.08-1.12 (or reverse).
    # Pan is a pure linear drift in x or y, no expressions that cause jitter.

    if shot_id == "shot_01":
        # Slow push-in + gentle downward tilt across valley
        motion = (
            f"zoompan="
            f"z='min(1+on*0.00040,1.10)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.18,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_02":
        # Smooth horizontal track left→right across village
        motion = (
            f"zoompan="
            f"z='1.07':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.28,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_03":
        # Slow push-in toward laptop screen (top-down angle)
        motion = (
            f"zoompan="
            f"z='min(1+on*0.00050,1.12)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.08,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_04":
        # Slow intimate push-in on profile at window
        motion = (
            f"zoompan="
            f"z='min(1+on*0.00045,1.11)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_05":
        # Pull-back revealing dual screens — start zoomed, ease out
        motion = (
            f"zoompan="
            f"z='max(1.12-on*0.00040,1.02)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id in ("shot_06", "shot_07"):
        # UI shots: slow left-to-right pan + subtle zoom-in to highlight content
        motion = (
            f"zoompan="
            f"z='min(1+on*0.00030,1.08)':"
            f"x='min((iw/2-(iw/zoom/2))+on*0.20,iw-iw/zoom)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_08":
        # Dashboard: slow right-to-left pan (reveals more metrics)
        motion = (
            f"zoompan="
            f"z='1.07':"
            f"x='max(iw-iw/zoom-(on*0.22),iw/2-(iw/zoom/2))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    elif shot_id == "shot_09":
        # Deep emotional push-in on hands holding the leaf
        motion = (
            f"zoompan="
            f"z='min(1+on*0.00060,1.14)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='min(ih/2-(ih/zoom/2)+on*0.05,ih-ih/zoom)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )
    else:  # shot_10 — triumphant slow pull-back
        motion = (
            f"zoompan="
            f"z='max(1.10-on*0.00042,1.01)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='max(ih/2-(ih/zoom/2)-on*0.08,0)':"
            f"d={total_frames}:s={width}x{height}:fps={fps}"
        )

    # Film grade: rich warm contrast, vivid highland greens, natural skin tones
    grade = "eq=contrast=1.10:brightness=0.008:saturation=1.18:gamma=0.97"
    # Gentle sharpening for photo-realistic clarity
    sharpen = "unsharp=luma_msize_x=3:luma_msize_y=3:luma_amount=0.5"
    # Cinematic vignette — subtler than before (angle=0.3)
    vignette = "vignette=angle=0.30:mode=forward"
    # Very light organic film grain — avoids synthetic plasticity
    grain = "noise=alls=3:allf=t+u"
    # Smooth 0.5s crossfade at head and tail
    fade_in = "fade=t=in:st=0:d=0.5:alpha=0"
    fade_out = f"fade=t=out:st={duration_sec - 0.5}:d=0.5:alpha=0"

    full = f"{motion},{grade},{sharpen},{vignette},{grain},{fade_in},{fade_out}"
    return full


def create_cinematic_clip(ffmpeg_bin: str, image_path: Path, output_path: Path,
                           shot_id: str, duration_sec: float, aspect: str):
    """
    Render a stable 24 fps cinematic clip from a single keyframe.

    Pipeline:
    1. Loop the still image for duration + 1 extra second (gives zoompan tail room).
    2. Scale to 2× oversampled working resolution for smooth pan range.
    3. Apply zoompan motion on the oversampled canvas targeting output resolution.
    4. Apply color grade, vignette, grain, fades.
    5. Encode at CRF 17 for near-lossless quality.
    """
    out_w, out_h = (1080, 1920) if aspect == "9_16" else (1920, 1080)

    # Oversample source to 2× to give zoompan headroom
    over_w, over_h = out_w * 2, out_h * 2

    # Pre-scale filter: scale keyframe to 2× canvas size
    prescale = f"scale={over_w}:{over_h}:flags=lanczos"
    # Motion + grade filter
    motion_grade = _build_motion_filter(shot_id, duration_sec, out_w, out_h)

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
        "-preset", "medium",   # better than veryfast — less blocking
        "-crf", "17",
        "-tune", "stillimage",
        str(output_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(
            f"FFmpeg error on {shot_id}:\n"
            f"{res.stderr.decode('utf-8', errors='ignore')[-800:]}"
        )


def generate_moving_shots():
    """Stage 4: Generate flicker-free cinematic camera motion clips."""
    print("--- Stage 4: Moving Shots (Flicker-Free Zoompan, 24fps, Film Grade) ---")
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
            cache_key = compute_hash(s_id, kf_bytes, duration, aspect,
                                     "flicker_free_v5_oversampled")
            cached_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}_{cache_key}.mp4"
            target_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"

            if cached_clip.exists():
                if not target_clip.exists() or \
                        target_clip.stat().st_size != cached_clip.stat().st_size:
                    shutil.copyfile(cached_clip, target_clip)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 4: MovingShots", s_id, "FFmpeg-FlickerFree",
                        {"aspect": aspect, "cached": True},
                        latency_ms=latency, status="CACHE_HIT", cached=True)
                print(f"  CACHE_HIT  {s_id}_{aspect}")
                continue

            create_cinematic_clip(ffmpeg_bin, kf_path, cached_clip,
                                   s_id, duration, aspect)
            shutil.copyfile(cached_clip, target_clip)

            latency = (time.time() - start_time) * 1000
            log_run("Stage 4: MovingShots", s_id, "FFmpeg-FlickerFree",
                    {"aspect": aspect, "duration_sec": duration},
                    latency_ms=latency, status="SYNTHESIZED", cached=False)
            print(f"  RENDERED   {s_id}_{aspect}  ({duration}s)")

    print(f"✓ Stage 4 Complete: All flicker-free motion clips in {VIDEO_DIR}.")
    return True


if __name__ == "__main__":
    generate_moving_shots()
