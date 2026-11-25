import time
import shutil
from pathlib import Path
from PIL import Image

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash
from pipeline.logger import log_run

KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"
KEYFRAMES_DIR.mkdir(parents=True, exist_ok=True)

def render_vertical_keyframe(src_img_path, dest_path, target_size=(1080, 1920)):
    """
    Render full-bleed 9:16 vertical keyframe without ugly blurred borders.
    For wide desktop screenshots, scale so height fills canvas and allows full-resolution cinematic pan.
    For vertical photos, scale and center-crop with optimal rule-of-thirds headroom.
    """
    with Image.open(src_img_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        aspect = src_w / src_h
        
        if aspect > 1.0:
            # Horizontal desktop screenshot (EthioCropAI):
            # Scale so height fills vertical screen (or width fits with high-res zoom canvas)
            # Create a 1080x1920 canvas filled with high-res crop focused on main content
            scale = target_size[1] / src_h
            new_w, new_h = int(src_w * scale), target_size[1]
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            # Crop center/left-aligned for UI readability
            left = min(int(new_w * 0.15), max(0, new_w - target_size[0]))
            cropped = resized.crop((left, 0, left + target_size[0], target_size[1]))
            cropped.save(dest_path, "PNG", quality=98)
        else:
            # Vertical photo: Scale to cover full 1080x1920 with balanced headroom
            scale = max(target_size[0] / src_w, target_size[1] / src_h)
            new_w, new_h = int(src_w * scale), int(src_h * scale)
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            left = (new_w - target_size[0]) // 2
            # Prioritize upper-middle composition (faces and horizons)
            top = int((new_h - target_size[1]) * 0.35)
            top = max(0, min(top, new_h - target_size[1]))
            cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
            cropped.save(dest_path, "PNG", quality=98)

def render_horizontal_keyframe(src_img_path, dest_path, target_size=(1920, 1080)):
    """Render full-bleed 16:9 horizontal keyframe."""
    with Image.open(src_img_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        scale = max(target_size[0] / src_w, target_size[1] / src_h)
        new_w, new_h = int(src_w * scale), int(src_h * scale)
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - target_size[0]) // 2
        top = (new_h - target_size[1]) // 2
        cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
        cropped.save(dest_path, "PNG", quality=98)

def process_keyframes():
    """Stage 3: Prepare full-bleed keyframes for 9:16 and 16:9."""
    print("--- Stage 3: Keyframe Compositing & Full-Bleed Framing ---")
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
            cache_key = compute_hash(s_id, src_bytes, aspect, "full_bleed_v3")
            cached_file = KEYFRAMES_DIR / f"{s_id}_{aspect}_{cache_key}.png"
            target_file = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"
            
            if cached_file.exists():
                if not target_file.exists() or target_file.stat().st_size != cached_file.stat().st_size:
                    shutil.copyfile(cached_file, target_file)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 3: Keyframes", s_id, "Pillow-FullBleed", {"aspect": aspect, "cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
                continue
                
            if aspect == "9_16":
                render_vertical_keyframe(src_path, cached_file, target_size=(1080, 1920))
            else:
                render_horizontal_keyframe(src_path, cached_file, target_size=(1920, 1080))
                
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 3: Keyframes", s_id, "Pillow-FullBleed", {"aspect": aspect, "source": src_rel}, latency_ms=latency, status="RENDERED", cached=False)

    print(f"✓ Stage 3 Complete: Full-bleed keyframes ready in {KEYFRAMES_DIR}.")
    return True

if __name__ == "__main__":
    process_keyframes()
