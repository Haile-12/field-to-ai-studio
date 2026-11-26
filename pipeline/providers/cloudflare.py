"""Cloudflare Workers AI client for FLUX keyframe generation."""

import base64
import time
from pathlib import Path
from typing import Optional
import requests

from pipeline.config import Settings
from pipeline.logger import log_run


def generate_flux_image(
    settings: Settings,
    prompt: str,
    output_path: Path,
    shot_id: str,
    seed: int = 42,
    num_steps: int = 4,
    max_retries: int = 3,
) -> Path:
    """Generate a keyframe image using Cloudflare Workers AI FLUX."""
    if not settings.has_cloudflare:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN must be set in .env.")

    model = settings.cloudflare_flux_model
    url = f"{settings.cloudflare_base_url}/accounts/{settings.cloudflare_account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {settings.cloudflare_api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "seed": seed,
        "num_steps": num_steps,
    }

    t0 = time.time()
    last_exc: Optional[Exception] = None
    resp: Optional[requests.Response] = None

    retries = max(1, settings.api_max_retries)
    for attempt in range(retries):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=settings.api_timeout_sec)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            break
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    if resp is None:
        raise RuntimeError(f"Cloudflare FLUX request failed: {last_exc}")

    latency_ms = (time.time() - t0) * 1000
    if resp.status_code != 200:
        log_run("Stage 3: Keyframes", shot_id, model, {"status_code": resp.status_code, "seed": seed}, seed=seed, latency_ms=latency_ms, status="FAILED")
        raise RuntimeError(f"Cloudflare FLUX API error ({resp.status_code}): {resp.text[:300]}")

    content_type = resp.headers.get("Content-Type", "")
    if "application/json" in content_type:
        body = resp.json()
        img_b64 = body.get("result", {}).get("image", "")
        if not img_b64:
            raise RuntimeError(f"Cloudflare FLUX returned JSON without image data for {shot_id}.")
        img_bytes = base64.b64decode(img_b64)
    else:
        img_bytes = resp.content

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(img_bytes)
    log_run("Stage 3: Keyframes", shot_id, model, {"seed": seed, "steps": num_steps}, seed=seed, latency_ms=latency_ms, status="GENERATED")
    return output_path
