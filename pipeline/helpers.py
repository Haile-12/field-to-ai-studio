import os
import sys
import json
import hashlib
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

def get_ffmpeg_path():
    """Locate ffmpeg binary via imageio_ffmpeg or system path."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    import shutil
    sys_path = shutil.which("ffmpeg")
    if sys_path:
        return sys_path
    # Fallback to local imageio static location if installed
    local_candidate = Path(r"C:\Users\user\AppData\Local\Python\pythoncore-3.15-64\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe")
    if local_candidate.exists():
        return str(local_candidate)
    return "ffmpeg"

def load_storyboard():
    """Load and return storyboard.json."""
    sb_path = PROJECT_ROOT / "storyboard.json"
    with open(sb_path, "r", encoding="utf-8") as f:
        return json.load(f)

def compute_hash(*args):
    """Compute deterministic MD5 hash of input strings or bytes."""
    hasher = hashlib.md5()
    for arg in args:
        if isinstance(arg, str):
            hasher.update(arg.encode("utf-8"))
        elif isinstance(arg, bytes):
            hasher.update(arg)
        elif isinstance(arg, (int, float)):
            hasher.update(str(arg).encode("utf-8"))
    return hasher.hexdigest()
