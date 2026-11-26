"""Centralized configuration loaded from environment variables (.env)."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _as_bool(value: str, default: bool = False) -> bool:
    if not value:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(value: str, default: int) -> int:
    try:
        return int(value.strip())
    except (ValueError, AttributeError):
        return default


@dataclass(frozen=True)
class Settings:
    project_root: Path
    outputs_dir: Path
    keyframes_dir: Path
    video_dir: Path
    audio_dir: Path
    wan2_video_dir: Path
    acestep_audio_path: Path
    storyboard_path: Path
    schema_path: Path
    runs_log_path: Path

    gemini_api_key: str
    gemini_base_url: str
    gemini_text_model: str
    gemini_translate_model: str
    gemini_tts_model: str
    gemini_tts_fallback_model: str
    gemini_tts_voice: str

    cloudflare_base_url: str
    cloudflare_account_id: str
    cloudflare_api_token: str
    cloudflare_flux_model: str

    api_timeout_sec: int
    api_max_retries: int
    gradio_share: bool

    allow_tts_fallback: bool
    allow_motion_fallback: bool
    allow_music_fallback: bool

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def has_cloudflare(self) -> bool:
        return bool(self.cloudflare_account_id.strip() and self.cloudflare_api_token.strip())


def load_settings() -> Settings:
    outputs_dir = PROJECT_ROOT / "outputs"
    wan2_rel = os.getenv("WAN2_VIDEO_DIR", "outputs/wan2_clips")
    acestep_rel = os.getenv("ACESTEP_AUDIO_PATH", "outputs/audio/ace_step_score.wav")

    return Settings(
        project_root=PROJECT_ROOT,
        outputs_dir=outputs_dir,
        keyframes_dir=outputs_dir / "keyframes",
        video_dir=outputs_dir / "video",
        audio_dir=outputs_dir / "audio",
        wan2_video_dir=PROJECT_ROOT / wan2_rel,
        acestep_audio_path=PROJECT_ROOT / acestep_rel,
        storyboard_path=PROJECT_ROOT / "storyboard.json",
        schema_path=PROJECT_ROOT / "schema" / "storyboard.schema.json",
        runs_log_path=PROJECT_ROOT / "runs.jsonl",
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_base_url=os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/"),
        gemini_text_model=os.getenv("GEMINI_TEXT_MODEL", "gemini-3.8-flash"),
        gemini_translate_model=os.getenv("GEMINI_TRANSLATE_MODEL", "gemini-flash-lite-latest"),
        gemini_tts_model=os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts"),
        gemini_tts_fallback_model=os.getenv("GEMINI_TTS_FALLBACK_MODEL", "gemini-3.8-flash-lite-tts"),
        gemini_tts_voice=os.getenv("GEMINI_TTS_VOICE", "Charon"),
        cloudflare_base_url=os.getenv("CLOUDFLARE_BASE_URL", "https://api.cloudflare.com/client/v4").rstrip("/"),
        cloudflare_account_id=os.getenv("CLOUDFLARE_ACCOUNT_ID", ""),
        cloudflare_api_token=os.getenv("CLOUDFLARE_API_TOKEN", ""),
        cloudflare_flux_model=os.getenv("CLOUDFLARE_FLUX_MODEL", "@cf/black-forest-labs/flux-1-schnell"),
        api_timeout_sec=_as_int(os.getenv("API_TIMEOUT_SEC", "60"), 60),
        api_max_retries=_as_int(os.getenv("API_MAX_RETRIES", "3"), 3),
        gradio_share=_as_bool(os.getenv("GRADIO_SHARE", "true"), True),
        allow_tts_fallback=_as_bool(os.getenv("ALLOW_TTS_FALLBACK", "false")),
        allow_motion_fallback=_as_bool(os.getenv("ALLOW_MOTION_FALLBACK", "false")),
        allow_music_fallback=_as_bool(os.getenv("ALLOW_MUSIC_FALLBACK", "false")),
    )
