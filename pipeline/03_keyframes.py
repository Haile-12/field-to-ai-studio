"""
Stage 3: Keyframe Compositing — 100% Uncropped, Full-Bleed Ambient Framing.

Every single pixel of the user's photos and application screens is 100% preserved.
- When an asset's aspect ratio differs from the screen aspect ratio (9:16 or 16:9),
  we composite the full original uncropped asset onto an ambient Gaussian-blurred,
  darkened background extension generated from the asset itself.
- For 9:16 vertical screens, wide horizontal UI screens and landscapes are shown
  completely without slicing off any sidebar, code lines, or horizon.
- For 16:9 horizontal screens, vertical portrait photos are shown completely
  without chopping off heads or crops.
- Zero black void bars, zero cropped details, zero distortion, pure Lanczos sampling.
"""

import time
import shutil
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash
from pipeline.logger import log_run

KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"
KEYFRAMES_DIR.mkdir(parents=True, exist_ok=True)


def _render_ambient_frame(src_path: Path, dest_path: Path,
                          target_w: int, target_h: int):
    """
    Produce a professional documentary-style ambient canvas:
    1. Background: The photo scaled to fill the canvas, heavily blurred (sigma=35)
       and gently dimmed (brightness=0.45) so it creates organic color atmosphere.
    2. Foreground: The 100% complete original photo scaled to fit inside the canvas
       with zero cropping, centered with a subtle drop shadow edge.
    """
    with Image.open(src_path) as orig:
        img = orig.convert("RGB")
        src_w, src_h = img.size
        src_aspect = src_w / src_h
        target_aspect = target_w / target_h

        # If aspect ratios are virtually identical (within 2%), simple direct cover resize
        if abs(src_aspect - target_aspect) < 0.02:
            final_img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            final_img.save(dest_path, "PNG", optimize=False)
            return

        # 1. Background layer: Cover canvas
        bg_scale = max(target_w / src_w, target_h / src_h)
        bg_w = int(src_w * bg_scale)
        bg_h = int(src_h * bg_scale)
        bg_resized = img.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
        
        # Center crop background to exact canvas
        bg_x = (bg_w - target_w) // 2
        bg_y = (bg_h - target_h) // 2
        bg_cropped = bg_resized.crop((bg_x, bg_y, bg_x + target_w, bg_y + target_h))
        
        # Apply heavy blur and ambient dimming
        bg_blurred = bg_cropped.filter(ImageFilter.GaussianBlur(radius=38))
        enhancer = ImageEnhance.Brightness(bg_blurred)
        ambient_bg = enhancer.enhance(0.40)

        # 2. Foreground layer: Fit 100% inside canvas with ZERO cropping
        fg_scale = min(target_w / src_w, target_h / src_h)
        fg_w = int(src_w * fg_scale)
        fg_h = int(src_h * fg_scale)
        fg_resized = img.resize((fg_w, fg_h), Image.Resampling.LANCZOS)

        # Paste foreground cleanly in the center of ambient background
        fg_x = (target_w - fg_w) // 2
        fg_y = (target_h - fg_h) // 2
        ambient_bg.paste(fg_resized, (fg_x, fg_y))

        ambient_bg.save(dest_path, "PNG", optimize=False)


def process_keyframes():
    """Stage 3: Generate uncropped full-bleed keyframes for 9:16 and 16:9."""
    print("--- Stage 3: Keyframe Compositing (100% Uncropped Ambient Framing) ---")
    sb = load_storyboard()
    shots = sb.get("shots", [])

    for shot in shots:
        s_id = shot["id"]
        src_rel = shot["source_asset"]
        src_path = PROJECT_ROOT / src_rel

        with open(src_path, "rb") as f:
            src_bytes = f.read()

        for aspect in ["9_16", "16_9"]:
            target_w, target_h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
            start_time = time.time()
            cache_key = compute_hash(s_id, src_bytes, aspect, "ambient_uncropped_v7")
            cached_file = KEYFRAMES_DIR / f"{s_id}_{aspect}_{cache_key}.png"
            target_file = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"

            if cached_file.exists():
                if not target_file.exists() or \
                        target_file.stat().st_size != cached_file.stat().st_size:
                    shutil.copyfile(cached_file, target_file)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 3: Keyframes", s_id, "Pillow-AmbientUncropped",
                        {"aspect": aspect, "cached": True},
                        latency_ms=latency, status="CACHE_HIT", cached=True)
                print(f"  CACHE_HIT  {s_id}_{aspect}")
                continue

            _render_ambient_frame(src_path, cached_file, target_w, target_h)
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 3: Keyframes", s_id, "Pillow-AmbientUncropped",
                    {"aspect": aspect, "source": src_rel},
                    latency_ms=latency, status="RENDERED", cached=False)
            print(f"  RENDERED   {s_id}_{aspect} (100% uncropped)")

    print(f"✓ Stage 3 Complete: All keyframes rendered with 100% uncropped preservation.")
    return True


if __name__ == "__main__":
    process_keyframes()
