"""Shared filesystem, hashing, and media probing utilities."""

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from pipeline.config import PROJECT_ROOT


def get_ffmpeg_path() -> str:
    """Resolve the FFmpeg binary from imageio-ffmpeg or system PATH."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass

    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg

    raise FileNotFoundError("FFmpeg binary not found. Install imageio-ffmpeg or add ffmpeg to PATH.")


def load_storyboard(path: Path | None = None) -> dict[str, Any]:
    target = path or (PROJECT_ROOT / "storyboard.json")
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_hash(*parts: Any) -> str:
    """Compute a deterministic MD5 digest across strings, bytes, and numbers."""
    hasher = hashlib.md5()
    for part in parts:
        if isinstance(part, bytes):
            hasher.update(part)
        elif isinstance(part, (str, int, float)):
            hasher.update(str(part).encode("utf-8"))
        elif isinstance(part, Path):
            hasher.update(str(part).encode("utf-8"))
    return hasher.hexdigest()


def ensure_dirs(*dirs: Path) -> None:
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
