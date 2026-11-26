"""Stage 2: Amharic narration synthesis (Gemini Flash TTS primary, optional Edge TTS fallback)."""

import shutil
import subprocess
import sys
import time
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run
from pipeline.providers.gemini import synthesize_tts


def _edge_tts_synthesize(text: str, out_mp3: Path) -> None:
    edge_bin = Path(sys.executable).parent / "edge-tts.exe"
    cmd_base = [str(edge_bin)] if edge_bin.exists() else [sys.executable, "-m", "edge_tts"]
    cmd = cmd_base + [
        "--voice", "am-ET-AmehaNeural",
        "--rate", "+0%",
        "--pitch", "+0Hz",
        "--text", text,
        "--write-media", str(out_mp3),
    ]
    subprocess.run(cmd, check=True, timeout=60)


def _master_stem(ffmpeg_bin: str, raw_audio: Path, out_wav: Path, duration_sec: float) -> None:
    af = (
        "highpass=f=65,"
        "equalizer=f=250:t=q:w=1.0:g=1.5,"
        "equalizer=f=2800:t=q:w=1.2:g=2.2,"
        "compand=attacks=0.05:decays=0.4:points=-80/-80|-35/-24|-10/-5|0/-1,"
        f"apad=whole_dur={duration_sec},"
        "volume=1.35"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(raw_audio),
        "-af", af,
        "-t", str(duration_sec),
        "-ar", "48000", "-ac", "1",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def generate_narration(settings: Settings | None = None) -> list[Path]:
    settings = settings or load_settings()
    ensure_dirs(settings.audio_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)

    if not settings.has_gemini and not settings.allow_tts_fallback:
        raise RuntimeError(
            "GEMINI_API_KEY is missing in .env. Provide GEMINI_API_KEY for Gemini Flash TTS "
            "(or set ALLOW_TTS_FALLBACK=true for Edge TTS fallback)."
        )

    outputs: list[Path] = []
    for shot in storyboard["shots"]:
        shot_id = shot["id"]
        text = shot["narration"]["amharic"]
        duration = float(shot["duration_sec"])
        provider_tag = settings.gemini_tts_model if settings.has_gemini else "edge-tts/am-ET-AmehaNeural"
        cache_key = compute_hash(text, duration, provider_tag, settings.gemini_tts_voice)

        cached_wav = settings.audio_dir / f"{shot_id}_{cache_key}.wav"
        target_wav = settings.audio_dir / f"{shot_id}.wav"

        t0 = time.time()
        if cached_wav.exists() and cached_wav.stat().st_size > 10_000:
            shutil.copyfile(cached_wav, target_wav)
            log_run("Stage 2: Narration", shot_id, provider_tag, {"cached": True}, latency_ms=(time.time() - t0) * 1000, status="CACHE_HIT", cached=True)
            outputs.append(target_wav)
            continue

        raw_tmp = settings.audio_dir / f"{shot_id}.raw.tmp.wav"
        mp3_tmp = settings.audio_dir / f"{shot_id}.raw.tmp.mp3"
        try:
            if settings.has_gemini:
                synthesize_tts(settings, text, raw_tmp, shot_id)
                _master_stem(ffmpeg_bin, raw_tmp, cached_wav, duration)
            else:
                _edge_tts_synthesize(text, mp3_tmp)
                _master_stem(ffmpeg_bin, mp3_tmp, cached_wav, duration)
                log_run("Stage 2: Narration", shot_id, "edge-tts/am-ET-AmehaNeural", {"duration_sec": duration}, latency_ms=(time.time() - t0) * 1000, status="GENERATED")
        finally:
            raw_tmp.unlink(missing_ok=True)
            mp3_tmp.unlink(missing_ok=True)

        shutil.copyfile(cached_wav, target_wav)
        outputs.append(target_wav)

    print(f"Stage 2 complete: {len(outputs)} narration stems ready.")
    return outputs


if __name__ == "__main__":
    generate_narration()
