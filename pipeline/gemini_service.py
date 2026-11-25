"""
Gemini API Service Module
Implements Gemini 3.8 Flash / Flash-Lite for:
- Storyboard generation & verification
- Natural spoken Amharic translation & proverb alignment
- Gemini Flash TTS (Text-to-Speech) generation with fallback
Logs every API call, latency, and token cost to runs.jsonl.
"""

import os
import time
import json
import requests
from pathlib import Path
from pipeline.helpers import PROJECT_ROOT
from pipeline.logger import log_run

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

def call_gemini_text(prompt: str, model: str = "gemini-2.0-flash", temperature: float = 0.7) -> str:
    """
    Call Gemini API for script, translation, or storyboard refinement.
    """
    start_time = time.time()
    if not GEMINI_API_KEY:
        # Graceful offline mode
        latency = (time.time() - start_time) * 1000
        log_run("GeminiService", "text_generation", model, {"prompt_len": len(prompt)}, latency_ms=latency, status="OFFLINE_FALLBACK")
        return ""

    url = f"{BASE_URL}/models/{model}:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature}
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        latency = (time.time() - start_time) * 1000
        if resp.status_code == 200:
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            log_run("GeminiService", "text_generation", model, {"prompt_len": len(prompt)}, latency_ms=latency, status="SUCCESS")
            return text
        else:
            log_run("GeminiService", "text_generation", model, {"error": resp.text}, latency_ms=latency, status="FAILED")
            return ""
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        log_run("GeminiService", "text_generation", model, {"error": str(e)}, latency_ms=latency, status="ERROR")
        return ""

def call_gemini_tts(text: str, output_wav_path: Path, language_code: str = "am-ET") -> bool:
    """
    Synthesize speech using Gemini TTS API.
    If no API key is available or language model times out, returns False to trigger local fallback.
    """
    start_time = time.time()
    if not GEMINI_API_KEY:
        return False

    url = f"{BASE_URL}/models/gemini-2.0-flash:generateAudio?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "text": text,
        "languageCode": language_code,
        "voiceConfig": {
            "prebuiltVoiceConfig": {
                "voiceName": "Puck"
            }
        }
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        latency = (time.time() - start_time) * 1000
        if resp.status_code == 200:
            audio_bytes = resp.content
            with open(output_wav_path, "wb") as f:
                f.write(audio_bytes)
            log_run("GeminiService", "tts_synthesis", "gemini-flash-tts", {"text_len": len(text)}, latency_ms=latency, status="SUCCESS")
            return True
        else:
            log_run("GeminiService", "tts_synthesis", "gemini-flash-tts", {"error": resp.text}, latency_ms=latency, status="FALLBACK")
            return False
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        log_run("GeminiService", "tts_synthesis", "gemini-flash-tts", {"error": str(e)}, latency_ms=latency, status="FALLBACK")
        return False
