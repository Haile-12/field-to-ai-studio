import os
import sys
import time
import shutil
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash, get_ffmpeg_path
from pipeline.logger import log_run

VIDEO_DIR = PROJECT_ROOT / "outputs" / "video"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"

def build_cinematic_motion_filter(shot_id, duration_sec, aspect, width, height):
    """
    Construct high-production cinematic documentary motion:
    - Directional camera movement (zoompan) tailored to narrative beat
    - Subtle vignette focusing subject
    - Warm documentary color grade (highland greenery, rich earth, radiant skin tones)
    - Organic film texture & seamless 0.5s dissolve transitions
    """
    total_frames = int(duration_sec * 24)
    
    # 1. Continuous camera motion tailored to each scene
    if shot_id == "shot_01":
        # Slow drone-like push and downward tilt across valley
        motion = f"zoompan=z='min(zoom+0.0006,1.10)':x='iw/2-(iw/zoom/2)':y='min(ih/2-(ih/zoom/2)+on*0.15,ih-ih/zoom)':d={total_frames}:s={width}x{height}:fps=24"
    elif shot_id == "shot_02":
        # Horizontal cinematic tracking across village & tree
        motion = f"zoompan=z='1.06':x='min((iw/2-(iw/zoom/2))+on*0.30,iw-iw/zoom)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    elif shot_id in ["shot_03", "shot_04"]:
        # Slow intimate push-in on concentration and coding
        motion = f"zoompan=z='min(zoom+0.0008,1.14)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    elif shot_id == "shot_05":
        # Smooth pull-back revealing dual screens
        motion = f"zoompan=z='max(1.12-on*0.0006,1.01)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    elif shot_id in ["shot_06", "shot_07", "shot_08"]:
        # Smooth scanning motion across the EthioCropAI interface and diagnostic telemetry
        motion = f"zoompan=z='min(zoom+0.0005,1.09)':x='min((iw/2-(iw/zoom/2))+on*0.22,iw-iw/zoom)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    elif shot_id == "shot_09":
        # Deep emotional push-in on hands holding the crop leaf in the field
        motion = f"zoompan=z='min(zoom+0.0009,1.16)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    else:
        # Triumphant horizon pull-out to sunset
        motion = f"zoompan=z='max(1.09-on*0.0005,1.01)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"

    # 2. Cinematic aesthetic enhancements:
    # Soft dissolves at head/tail
    fade_in = "fade=t=in:st=0:d=0.5"
    fade_out = f"fade=t=out:st={duration_sec - 0.5}:d=0.5"
    # Documentary color grading: Rich contrast, warm highlights, vivid green foliage
    grade = "eq=contrast=1.08:brightness=0.01:saturation=1.16,unsharp=3:3:0.6:3:3:0.0"
    # Subtle cinematic vignette
    vignette = "vignette=angle=0.4"
    # Organic film texture
    grain = "noise=alls=4:allf=t+u"
    
    full_filter = f"{motion},{fade_in},{fade_out},{grade},{vignette},{grain}"
    return full_filter

def create_cinematic_clip(ffmpeg_bin, image_path, output_path, shot_id, duration_sec, aspect):
    """Render 24fps motion clip with dynamic camera motion, grading, and organic film texture."""
    width, height = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    vf = build_cinematic_motion_filter(shot_id, duration_sec, aspect, width, height)

    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-t", str(duration_sec),
        "-pix_fmt", "yuv420p",
        "-r", "24",
        "-preset", "veryfast",
        "-crf", "18",
        str(output_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error rendering motion clip for {shot_id}:\n{res.stderr.decode('utf-8', errors='ignore')}")

def generate_moving_shots():
    """Stage 4: Generate cinematic moving video shots."""
    print("--- Stage 4: Moving Shots Synthesis (Cinematic Camera Motion & Film Grading) ---")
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
            cache_key = compute_hash(s_id, kf_bytes, duration, aspect, "cinema_grade_v4")
            cached_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}_{cache_key}.mp4"
            target_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"
            
            if cached_clip.exists():
                if not target_clip.exists() or target_clip.stat().st_size != cached_clip.stat().st_size:
                    shutil.copyfile(cached_clip, target_clip)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 4: MovingShots", s_id, "FFmpeg-CinematicMotion", {"aspect": aspect, "cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
                continue
                
            create_cinematic_clip(ffmpeg_bin, kf_path, cached_clip, s_id, duration, aspect)
            shutil.copyfile(cached_clip, target_clip)
            
            latency = (time.time() - start_time) * 1000
            log_run("Stage 4: MovingShots", s_id, "FFmpeg-CinematicMotion", {"aspect": aspect, "duration_sec": duration}, latency_ms=latency, status="SYNTHESIZED", cached=False)

    print(f"✓ Stage 4 Complete: All cinematic motion clips ready in {VIDEO_DIR}.")
    return True

if __name__ == "__main__":
    generate_moving_shots()
