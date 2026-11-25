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

def create_motion_clip(ffmpeg_bin, image_path, output_path, duration_sec, aspect, motion_type="ken_burns"):
    """
    Generate a 24fps H.264 motion clip using FFmpeg zoompan / scale filters.
    """
    total_frames = int(duration_sec * 24)
    if aspect == "9_16":
        width, height = 1080, 1920
        # Gentle push-in zoompan on vertical canvas
        vf = f"zoompan=z='min(zoom+0.0006,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"
    else:
        width, height = 1920, 1080
        # Gentle cinematic drift on horizontal canvas
        vf = f"zoompan=z='min(zoom+0.0005,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps=24"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-t", str(duration_sec),
        "-pix_fmt", "yuv420p",
        "-r", "24",
        "-preset", "ultrafast",
        str(output_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error rendering motion clip:\n{res.stderr.decode('utf-8', errors='ignore')}")

def generate_moving_shots():
    """Stage 4: Generate moving video shots for all storyboard entries."""
    print("--- Stage 4: Moving Shots Synthesis (Ken Burns & Motion Engine) ---")
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])

    for shot in shots:
        s_id = shot["id"]
        duration = shot["duration_sec"]
        motion_desc = shot.get("camera_motion", "ken_burns")
        
        for aspect in ["9_16", "16_9"]:
            kf_path = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"
            if not kf_path.exists():
                raise FileNotFoundError(f"Keyframe missing: {kf_path}")
                
            with open(kf_path, "rb") as f:
                kf_bytes = f.read()
                
            start_time = time.time()
            cache_key = compute_hash(s_id, kf_bytes, duration, aspect, motion_desc, "v1")
            cached_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}_{cache_key}.mp4"
            target_clip = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"
            
            if cached_clip.exists():
                if not target_clip.exists() or target_clip.stat().st_size != cached_clip.stat().st_size:
                    shutil.copyfile(cached_clip, target_clip)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 4: MovingShots", s_id, "FFmpeg-KenBurns", {"aspect": aspect, "cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
                continue
                
            # Render video clip
            create_motion_clip(ffmpeg_bin, kf_path, cached_clip, duration, aspect, motion_desc)
            shutil.copyfile(cached_clip, target_clip)
            
            latency = (time.time() - start_time) * 1000
            log_run("Stage 4: MovingShots", s_id, "FFmpeg-KenBurns", {"aspect": aspect, "duration_sec": duration, "motion": motion_desc}, latency_ms=latency, status="SYNTHESIZED", cached=False)

    print(f"✓ Stage 4 Complete: All moving shots generated in {VIDEO_DIR}.")
    return True

if __name__ == "__main__":
    generate_moving_shots()
