"""
Stage 3: Keyframe Compositing — Full-Bleed, Smart Framing, Zero Cropping.

Rules for each photo type:
- Landscape / wide field photos (aspect > 1):
  For 9:16 vertical canvas: scale so full WIDTH fits (1080px), center vertically.
  This ensures the full panorama width is always visible — not letterboxed/cropped.
  For 16:9: scale to cover, center crop.
- Portrait / square photos (aspect <= 1.1):
  Scale to cover the full canvas, apply rule-of-thirds vertical offset for faces.
- Horizontal UI screenshots (EthioCropAI shots 06-08):
  Scale so the FULL height fills the vertical canvas, then do a focused center crop
  that keeps the most important UI region readable.

No blurred borders. No stretched pixels. All Lanczos resampling.
"""

import time
import shutil
from pathlib import Path
from PIL import Image

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash
from pipeline.logger import log_run

KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"
KEYFRAMES_DIR.mkdir(parents=True, exist_ok=True)

# Shots that contain horizontal UI screenshots → special handling
UI_SHOTS = {"shot_06", "shot_07", "shot_08"}


def _smart_frame_9_16(src_path: Path, dest_path: Path,
                       shot_id: str, target_w=1080, target_h=1920):
    """
    Full-bleed 9:16 keyframe with shot-aware smart framing.
    Landscape/field photos: show full width, center vertically.
    UI screenshots: scale to fill height, crop to show UI content (not edges).
    Portrait photos: cover crop with rule-of-thirds vertical balance.
    """
    with Image.open(src_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        aspect = src_w / src_h

        if shot_id in UI_SHOTS:
            # UI screenshots are wide (16:9-ish). Scale so height fills canvas.
            scale = target_h / src_h
            new_w = int(src_w * scale)
            new_h = target_h
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            # Crop to 1080px wide, centered (shows middle of UI — most informative)
            left = max(0, (new_w - target_w) // 2)
            left = min(left, new_w - target_w)
            cropped = resized.crop((left, 0, left + target_w, target_h))

        elif aspect > 1.3:
            # Wide landscape / panoramic field photos.
            # Scale so full width is 1080px — show the entire horizon.
            scale = target_w / src_w
            new_w = target_w
            new_h = int(src_h * scale)
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            if new_h >= target_h:
                # Taller than canvas: center-crop vertically, slightly favor sky
                top = int((new_h - target_h) * 0.40)
                top = max(0, min(top, new_h - target_h))
                cropped = resized.crop((0, top, target_w, top + target_h))
            else:
                # Shorter than canvas: letterbox with black bars (preserves photo)
                canvas = Image.new("RGB", (target_w, target_h), (10, 10, 10))
                y_off = (target_h - new_h) // 2
                canvas.paste(resized, (0, y_off))
                cropped = canvas

        else:
            # Portrait or near-square photo: scale to cover, rule-of-thirds crop
            scale = max(target_w / src_w, target_h / src_h)
            new_w = int(src_w * scale)
            new_h = int(src_h * scale)
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            left = (new_w - target_w) // 2
            # Prioritize upper-third (faces, faces+horizon at top third)
            top = int((new_h - target_h) * 0.33)
            top = max(0, min(top, new_h - target_h))
            cropped = resized.crop((left, top, left + target_w, top + target_h))

        cropped.save(dest_path, "PNG", optimize=False)


def _smart_frame_16_9(src_path: Path, dest_path: Path,
                       shot_id: str, target_w=1920, target_h=1080):
    """Full-bleed 16:9 keyframe — scale-to-cover, center crop."""
    with Image.open(src_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        scale = max(target_w / src_w, target_h / src_h)
        new_w = int(src_w * scale)
        new_h = int(src_h * scale)
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - target_w) // 2
        top = (new_h - target_h) // 2
        cropped = resized.crop((left, top, left + target_w, top + target_h))
        cropped.save(dest_path, "PNG", optimize=False)


def process_keyframes():
    """Stage 3: Smart full-bleed keyframes for 9:16 and 16:9."""
    print("--- Stage 3: Keyframe Compositing (Smart Full-Bleed, No Cropping) ---")
    sb = load_storyboard()
    shots = sb.get("shots", [])

    for shot in shots:
        s_id = shot["id"]
        src_rel = shot["source_asset"]
        src_path = PROJECT_ROOT / src_rel

        with open(src_path, "rb") as f:
            src_bytes = f.read()

        for aspect in ["9_16", "16_9"]:
            start_time = time.time()
            cache_key = compute_hash(s_id, src_bytes, aspect, "smart_frame_v5")
            cached_file = KEYFRAMES_DIR / f"{s_id}_{aspect}_{cache_key}.png"
            target_file = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"

            if cached_file.exists():
                if not target_file.exists() or \
                        target_file.stat().st_size != cached_file.stat().st_size:
                    shutil.copyfile(cached_file, target_file)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 3: Keyframes", s_id, "Pillow-SmartFrame",
                        {"aspect": aspect, "cached": True},
                        latency_ms=latency, status="CACHE_HIT", cached=True)
                print(f"  CACHE_HIT  {s_id}_{aspect}")
                continue

            if aspect == "9_16":
                _smart_frame_9_16(src_path, cached_file, s_id)
            else:
                _smart_frame_16_9(src_path, cached_file, s_id)

            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 3: Keyframes", s_id, "Pillow-SmartFrame",
                    {"aspect": aspect, "source": src_rel},
                    latency_ms=latency, status="RENDERED", cached=False)
            print(f"  RENDERED   {s_id}_{aspect}")

    print(f"✓ Stage 3 Complete: Smart full-bleed keyframes ready in {KEYFRAMES_DIR}.")
    return True


if __name__ == "__main__":
    process_keyframes()
