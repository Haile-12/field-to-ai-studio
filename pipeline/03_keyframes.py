"""Stage 3: Dimension-aware keyframe preparation organized into 9_16/ and 16_9/ folders."""

import shutil
import time
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, load_storyboard
from pipeline.logger import log_run
from pipeline.providers.cloudflare import generate_flux_image

UI_SHOTS = {"shot_06", "shot_07", "shot_08"}


def _cover_crop(img: Image.Image, target_w: int, target_h: int, y_bias: float = 0.35) -> Image.Image:
    """Scale image to fill target_w x target_h cleanly with subject-aware vertical bias."""
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    resized = img.resize((int(src_w * scale), int(src_h * scale)), Image.Resampling.LANCZOS)
    left = max(0, (resized.width - target_w) // 2)
    top = int((resized.height - target_h) * y_bias)
    top = max(0, min(top, resized.height - target_h))
    return resized.crop((left, top, left + target_w, top + target_h))


def _fit_on_ambient(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Fit full image inside target dimensions over a dimmed blurred ambient canvas."""
    src_w, src_h = img.size
    bg = _cover_crop(img, target_w, target_h, y_bias=0.5)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=36))
    bg = ImageEnhance.Brightness(bg).enhance(0.38)

    fg_scale = min(target_w / src_w, target_h / src_h)
    fg = img.resize((int(src_w * fg_scale), int(src_h * fg_scale)), Image.Resampling.LANCZOS)
    bg.paste(fg, ((target_w - fg.width) // 2, (target_h - fg.height) // 2))
    return bg


def _render_dimension_aware(src_path: Path, dest_path: Path, shot_id: str, target_w: int, target_h: int) -> None:
    """
    Dimension-aware framing:
    - Matching orientation (portrait->9:16, landscape->16:9): full-bleed cover crop.
    - UI screenshots in 9:16: full-width ambient fit so no UI text is lost.
    - Portrait photos in 16:9 (or landscape photos in 9:16): full-bleed subject-biased cover
      so there are no narrow vertical strips in 16:9.
    """
    with Image.open(src_path) as orig:
        img = orig.convert("RGB")
        src_aspect = img.width / img.height
        target_aspect = target_w / target_h

        if shot_id in UI_SHOTS and target_aspect < 1.0:
            out = _fit_on_ambient(img, target_w, target_h)
        elif src_aspect < 1.0 and target_aspect > 1.0:
            # Portrait source -> 16:9 widescreen: full-width cover biased toward upper-third subject
            out = _cover_crop(img, target_w, target_h, y_bias=0.28)
        elif src_aspect > 1.0 and target_aspect < 1.0:
            # Landscape source -> 9:16 vertical: full-height cover centered
            out = _cover_crop(img, target_w, target_h, y_bias=0.50)
        else:
            # Same orientation: clean full-bleed cover
            out = _cover_crop(img, target_w, target_h, y_bias=0.35)

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(dest_path, "PNG")


def process_keyframes(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    dir_9_16 = settings.keyframes_dir / "9_16"
    dir_16_9 = settings.keyframes_dir / "16_9"
    ensure_dirs(settings.keyframes_dir, dir_9_16, dir_16_9)
    storyboard = load_storyboard(settings.storyboard_path)

    for shot in storyboard["shots"]:
        shot_id = shot["id"]
        use_flux = bool(shot.get("use_flux", False))
        src_path = settings.project_root / shot["source_asset"]

        if use_flux and settings.has_cloudflare:
            flux_raw = settings.keyframes_dir / f"{shot_id}_flux_raw.png"
            if not flux_raw.exists():
                generate_flux_image(settings, shot["visual_description"], flux_raw, shot_id)
            src_path = flux_raw

        src_bytes = src_path.read_bytes()
        for aspect, out_dir, (w, h) in [
            ("9_16", dir_9_16, (1080, 1920)),
            ("16_9", dir_16_9, (1920, 1080)),
        ]:
            t0 = time.time()
            cache_key = compute_hash(shot_id, src_bytes, aspect, "dim_aware_v2")
            cached = out_dir / f"{shot_id}_{cache_key}.png"
            target = out_dir / f"{shot_id}.png"

            if cached.exists():
                shutil.copyfile(cached, target)
                log_run("Stage 3: Keyframes", shot_id, "pillow-dim-aware", {"aspect": aspect, "cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
                continue

            _render_dimension_aware(src_path, cached, shot_id, w, h)
            shutil.copyfile(cached, target)
            log_run("Stage 3: Keyframes", shot_id, "pillow-dim-aware", {"aspect": aspect, "folder": aspect}, latency_ms=(time.time() - t0) * 1000, status="RENDERED")

    print(f"Stage 3 complete: keyframes saved to {dir_9_16} and {dir_16_9}.")
    return True


if __name__ == "__main__":
    process_keyframes()
