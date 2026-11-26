"""Google Gemini API client for text/translation and Gemini Flash TTS."""

import base64
import time
import wave
from pathlib import Path
from typing import Optional
import requests

from pipeline.config import Settings
from pipeline.logger import log_run


def _post_with_retry(url: str, payload: dict, timeout: int = 45, max_retries: int = 3) -> requests.Response:
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                time.sleep(2 ** attempt)
                continue
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Gemini API request failed after {max_retries} attempts: {last_exc}")


def generate_text(
    settings: Settings,
    prompt: str,
    stage: str = "Stage 1: Script",
    shot_id: str = "all",
    model: str | None = None,
    fallback_model: str | None = None,
    temperature: float = 0.4,
) -> str:
    """Call Gemini text model for script review or Amharic/English alignment."""
    if not settings.has_gemini:
        raise RuntimeError("GEMINI_API_KEY is not set in .env.")

    models_to_try = [model or settings.gemini_text_model]
    if fallback_model and fallback_model not in models_to_try:
        models_to_try.append(fallback_model)

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature},
    }

    last_err = ""
    for active_model in models_to_try:
        url = f"{settings.gemini_base_url}/models/{active_model}:generateContent?key={settings.gemini_api_key}"
        t0 = time.time()
        try:
            resp = _post_with_retry(url, payload, timeout=settings.api_timeout_sec, max_retries=settings.api_max_retries)
        except RuntimeError as exc:
            latency_ms = (time.time() - t0) * 1000
            log_run(stage, shot_id, active_model, {"error": "timeout_or_network"}, latency_ms=latency_ms, status="FAILED")
            last_err = str(exc)
            continue
        latency_ms = (time.time() - t0) * 1000

        if resp.status_code == 200:
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            log_run(stage, shot_id, active_model, {"prompt_chars": len(prompt), "response_chars": len(text)}, latency_ms=latency_ms, status="SUCCESS")
            return text

        log_run(stage, shot_id, active_model, {"status_code": resp.status_code}, latency_ms=latency_ms, status="FAILED")
        last_err = f"Gemini text API error ({resp.status_code}) on {active_model}: {resp.text[:300]}"
        if resp.status_code not in (429, 503):
            break

    raise RuntimeError(last_err)


def synthesize_tts(
    settings: Settings,
    text: str,
    output_wav_path: Path,
    shot_id: str,
    is_unified: bool = False,
) -> str:
    """Synthesize pure-Amharic narration audio via Gemini Flash TTS (24 kHz 16-bit PCM -> WAV)."""
    if not settings.has_gemini:
        raise RuntimeError("GEMINI_API_KEY is not set in .env.")

    models_to_try = [settings.gemini_tts_model]
    if settings.gemini_tts_fallback_model and settings.gemini_tts_fallback_model not in models_to_try:
        models_to_try.append(settings.gemini_tts_fallback_model)

    voice = settings.gemini_tts_voice
    instruction = (
        "Speak purely in natural, authentic Ethiopian Amharic (native Addis Ababa documentary narrator pronunciation) "
        "with zero English words, zero foreign accent, and zero background noise. "
        "Deliver this like a heartfelt, inspiring Ethiopian documentary storyteller at a crisp, engaging pace "
        "(under 86 seconds total) with clear syllable articulation and a clean 0.35-second pause between paragraphs:\n\n"
    )
    payload = {
        "contents": [{"parts": [{"text": instruction + text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice}
                }
            },
        },
    }

    last_err = ""
    resp = None
    active_model = models_to_try[0]
    for candidate_model in models_to_try:
        active_model = candidate_model
        url = f"{settings.gemini_base_url}/models/{active_model}:generateContent?key={settings.gemini_api_key}"
        t0 = time.time()
        try:
            resp = _post_with_retry(url, payload, timeout=max(90, settings.api_timeout_sec), max_retries=settings.api_max_retries)
        except RuntimeError as exc:
            latency_ms = (time.time() - t0) * 1000
            log_run("Stage 2: Narration", shot_id, active_model, {"voice": voice, "unified": is_unified}, latency_ms=latency_ms, status="FAILED")
            last_err = str(exc)
            continue
        latency_ms = (time.time() - t0) * 1000
        if resp.status_code == 200:
            break
        log_run("Stage 2: Narration", shot_id, active_model, {"status_code": resp.status_code, "voice": voice, "unified": is_unified}, latency_ms=latency_ms, status="FAILED")
        last_err = f"Gemini TTS API error ({resp.status_code}) on {active_model}: {resp.text[:300]}"
        if resp.status_code not in (429, 503):
            break

    if resp is None or resp.status_code != 200:
        raise RuntimeError(last_err)

    model = active_model

    data = resp.json()
    part = data["candidates"][0]["content"]["parts"][0]
    inline = part.get("inlineData", {})
    audio_b64 = inline.get("data", "")
    if not audio_b64:
        log_run("Stage 2: Narration", shot_id, model, {"voice": voice}, latency_ms=latency_ms, status="EMPTY_AUDIO")
        raise RuntimeError(f"Gemini TTS returned empty audio payload for {shot_id}.")

    raw_bytes = base64.b64decode(audio_b64)
    mime = inline.get("mimeType", "audio/L16;rate=24000")

    output_wav_path.parent.mkdir(parents=True, exist_ok=True)
    if "wav" in mime.lower():
        output_wav_path.write_bytes(raw_bytes)
    else:
        with wave.open(str(output_wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(raw_bytes)

    log_run("Stage 2: Narration", shot_id, model, {"voice": voice, "text_chars": len(text), "mime": mime, "unified": is_unified}, latency_ms=latency_ms, status="GENERATED")
    return model


def list_available_models(settings: Settings) -> list[str]:
    """Return available Gemini model IDs supporting generateContent."""
    if not settings.has_gemini:
        raise RuntimeError("GEMINI_API_KEY is not set in .env.")
    url = f"{settings.gemini_base_url}/models?key={settings.gemini_api_key}&pageSize=100"
    resp = requests.get(url, timeout=settings.api_timeout_sec)
    if resp.status_code != 200:
        raise RuntimeError(f"ListModels error ({resp.status_code}): {resp.text[:300]}")
    models = []
    for m in resp.json().get("models", []):
        methods = m.get("supportedGenerationMethods", [])
        if "generateContent" in methods:
            models.append(m.get("name", "").replace("models/", ""))
    return models


if __name__ == "__main__":
    import sys
    from pipeline.config import load_settings
    s = load_settings()
    if "--unified-test" in sys.argv:
        import json
        sb = json.loads(s.storyboard_path.read_text(encoding="utf-8"))
        full_script = "\n\n".join(x["narration"]["amharic"] for x in sb["shots"])
        out_wav = s.audio_dir / "narration_unified_test.wav"
        raw_wav = s.audio_dir / "narration_unified_raw.tmp.wav"
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        prompt_text = (
            "Speak purely in natural, fluent Ethiopian Amharic with zero English words or background noise. "
            "Deliver this like a heartfelt, inspiring YouTube documentary and motivational storyteller: "
            "warm, expressive human voice with natural rising and falling pitch intonation, meaningful emphasis, "
            "and clean, unhurried pauses between each paragraph:\n\n"
            + full_script
        )
        for m in [s.gemini_tts_model, s.gemini_tts_fallback_model]:
            t0 = time.time()
            r = requests.post(
                f"{s.gemini_base_url}/models/{m}:generateContent?key={s.gemini_api_key}",
                json={
                    "contents": [{"parts": [{"text": prompt_text}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": s.gemini_tts_voice}}},
                    },
                },
                timeout=90,
            )
            ms = (time.time() - t0) * 1000
            if r.status_code == 200:
                import subprocess
                from pipeline.helpers import get_ffmpeg_path

                inline = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                raw = base64.b64decode(inline["data"])
                with wave.open(str(raw_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(raw)

                # Clean studio mastering: remove sub-bass rumble, trim trailing noise/silence, smooth fade-out
                ffmpeg_bin = get_ffmpeg_path()
                af = (
                    "highpass=f=70,"
                    "areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-38dB,areverse,"
                    "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB,"
                    "equalizer=f=240:t=q:w=1.0:g=1.5,"
                    "equalizer=f=2800:t=q:w=1.2:g=2.0"
                )
                subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(raw_wav), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                raw_wav.unlink(missing_ok=True)
                with wave.open(str(out_wav), "rb") as wf_clean:
                    dur = wf_clean.getnframes() / wf_clean.getframerate()
                print(f"Unified TTS ({m}) OK ({ms:.0f}ms) -> {out_wav} ({dur:.2f}s)")
                break
            print(f"Unified TTS ({m}) HTTP {r.status_code} ({ms:.0f}ms): {r.text[:220]}")
    elif "--voice-samples" in sys.argv:
        sample_text = "ከዚህ አፈር ነው የተወለድኩ። ቤተሰቦቼ በላባቸው ወዝ ሲያሳድጉኝ፣ ያ ሜዳና ያ እርሻ የመጀመሪያ ትምህርት ቤቴ ነበር።"
        out_dir = s.outputs_dir / "voice_samples"
        out_dir.mkdir(parents=True, exist_ok=True)
        for v in ["Charon", "Puck", "Fenrir", "Orus", "Zephyr"]:
            out_wav = out_dir / f"sample_{v.lower()}.wav"
            t0 = time.time()
            try:
                r = requests.post(
                    f"{s.gemini_base_url}/models/{s.gemini_tts_model}:generateContent?key={s.gemini_api_key}",
                    json={
                        "contents": [{"parts": [{"text": f"Read naturally in a warm documentary voice:\n{sample_text}"}]}],
                        "generationConfig": {
                            "responseModalities": ["AUDIO"],
                            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}},
                        },
                    },
                    timeout=30,
                )
                ms = (time.time() - t0) * 1000
                if r.status_code == 200:
                    inline = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    raw = base64.b64decode(inline["data"])
                    with wave.open(str(out_wav), "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(24000)
                        wf.writeframes(raw)
                    print(f"  {v:10s} -> OK ({ms:.0f}ms) -> {out_wav}")
                else:
                    print(f"  {v:10s} -> HTTP {r.status_code} ({ms:.0f}ms)")
            except Exception as exc:
                print(f"  {v:10s} -> ERROR: {type(exc).__name__}")
    elif "--smoke" in sys.argv:
        text_candidates = [
            "gemini-3.8-flash",
            "gemini-3.7-flash",
            "gemini-3.5-flash-lite",
            "gemini-flash-lite-latest",
        ]
        print("Text model smoke tests:")
        for m in text_candidates:
            t0 = time.time()
            try:
                r = requests.post(
                    f"{s.gemini_base_url}/models/{m}:generateContent?key={s.gemini_api_key}",
                    json={"contents": [{"parts": [{"text": "Reply with OK"}]}]},
                    timeout=15,
                )
                ms = (time.time() - t0) * 1000
                print(f"  {m:28s} -> HTTP {r.status_code} ({ms:.0f}ms)")
            except Exception as exc:
                ms = (time.time() - t0) * 1000
                print(f"  {m:28s} -> ERROR ({ms:.0f}ms): {type(exc).__name__}")

        tts_candidates = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
        print("TTS model smoke tests:")
        for m in tts_candidates:
            t0 = time.time()
            try:
                r = requests.post(
                    f"{s.gemini_base_url}/models/{m}:generateContent?key={s.gemini_api_key}",
                    json={
                        "contents": [{"parts": [{"text": "ሰላም"}]}],
                        "generationConfig": {
                            "responseModalities": ["AUDIO"],
                            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": s.gemini_tts_voice}}},
                        },
                    },
                    timeout=20,
                )
                ms = (time.time() - t0) * 1000
                print(f"  {m:28s} -> HTTP {r.status_code} ({ms:.0f}ms)")
            except Exception as exc:
                ms = (time.time() - t0) * 1000
                print(f"  {m:28s} -> ERROR ({ms:.0f}ms): {type(exc).__name__}")
    else:
        for name in list_available_models(s):
            if any(k in name for k in ("flash", "tts", "3.", "2.5")):
                print(name)
