import time
import shutil
from pathlib import Path
from PIL import Image, ImageFilter

from pipeline.helpers import PROJECT_ROOT, load_storyboard, compute_hash
from pipeline.logger import log_run

KEYFRAMES_DIR = PROJECT_ROOT / "outputs" / "keyframes"
KEYFRAMES_DIR.mkdir(parents=True, exist_ok=True)

def render_vertical_keyframe(src_img_path, dest_path, target_size=(1080, 1920)):
    """
    Render 9:16 vertical keyframe.
    If source is horizontal (e.g. EthioCropAI desktop screenshots), use blurred background fill.
    If source is vertical, scale and center-crop cleanly.
    """
    with Image.open(src_img_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        aspect = src_w / src_h
        target_aspect = target_size[0] / target_size[1]
        
        if aspect > 1.0:
            # Horizontal image on vertical canvas: Cinematic blurred background + sharp centered UI
            # 1. Background: scale and blur
            bg_scale = max(target_size[0] / src_w, target_size[1] / src_h)
            bg_w, bg_h = int(src_w * bg_scale), int(src_h * bg_scale)
            bg = img.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
            bg = bg.filter(ImageFilter.GaussianBlur(radius=28))
            # Crop bg to target_size
            left = (bg_w - target_size[0]) // 2
            top = (bg_h - target_size[1]) // 2
            bg = bg.crop((left, top, left + target_size[0], top + target_size[1]))
            
            # 2. Foreground: fit width with gentle margin
            fg_w = int(target_size[0] * 0.94)
            fg_h = int(src_h * (fg_w / src_w))
            fg = img.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
            
            # Paste centered
            paste_x = (target_size[0] - fg_w) // 2
            paste_y = (target_size[1] - fg_h) // 2
            bg.paste(fg, (paste_x, paste_y))
            bg.save(dest_path, "PNG", quality=95)
        else:
            # Vertical image: Scale and center crop
            scale = max(target_size[0] / src_w, target_size[1] / src_h)
            new_w, new_h = int(src_w * scale), int(src_h * scale)
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            left = (new_w - target_size[0]) // 2
            top = (new_h - target_size[1]) // 2
            cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
            cropped.save(dest_path, "PNG", quality=95)

def render_horizontal_keyframe(src_img_path, dest_path, target_size=(1920, 1080)):
    """Render 16:9 horizontal keyframe."""
    with Image.open(src_img_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        scale = max(target_size[0] / src_w, target_size[1] / src_h)
        new_w, new_h = int(src_w * scale), int(src_h * scale)
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - target_size[0]) // 2
        top = (new_h - target_size[1]) // 2
        cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
        cropped.save(dest_path, "PNG", quality=95)

def process_keyframes():
    """Stage 3: Prepare keyframes for 9:16 and 16:9 with hash-based caching."""
    print("--- Stage 3: Keyframe Compositing & Aspect-Ratio Scaling ---")
    sb = load_storyboard()
    shots = sb.get("shots", [])
    
    for shot in shots:
        s_id = shot["id"]
        src_rel = shot["source_asset"]
        src_path = PROJECT_ROOT / src_rel
        
        # Read source file bytes for hash
        with open(src_path, "rb") as f:
            src_bytes = f.read()
            
        for aspect in ["9_16", "16_9"]:
            start_time = time.time()
            cache_key = compute_hash(s_id, src_bytes, aspect, "v1")
            cached_file = KEYFRAMES_DIR / f"{s_id}_{aspect}_{cache_key}.png"
            target_file = KEYFRAMES_DIR / f"{s_id}_{aspect}.png"
            
            if cached_file.exists():
                if not target_file.exists() or target_file.stat().st_size != cached_file.stat().st_size:
                    shutil.copyfile(cached_file, target_file)
                latency = (time.time() - start_time) * 1000
                log_run("Stage 3: Keyframes", s_id, "Pillow-Compositor", {"aspect": aspect, "cached": True}, latency_ms=latency, status="CACHE_HIT", cached=True)
                continue
                
            # Render
            if aspect == "9_16":
                render_vertical_keyframe(src_path, cached_file, target_size=(1080, 1920))
            else:
                render_horizontal_keyframe(src_path, cached_file, target_size=(1920, 1080))
                
            shutil.copyfile(cached_file, target_file)
            latency = (time.time() - start_time) * 1000
            log_run("Stage 3: Keyframes", s_id, "Pillow-Compositor", {"aspect": aspect, "source": src_rel}, latency_ms=latency, status="RENDERED", cached=False)

    print(f"✓ Stage 3 Complete: Keyframes ready in {KEYFRAMES_DIR}.")
    return True

if __name__ == "__main__":
    process_keyframes()
