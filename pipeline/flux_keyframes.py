"""
Cloudflare Workers AI - FLUX Image / Keyframe Generator
Implements FLUX.2 klein / FLUX.1 schnell via Cloudflare Workers AI REST API.
Model endpoints:
- @cf/black-forest-labs/flux-1-schnell
- @cf/black-forest-labs/flux-2-klein (when available)
Provides prompt conditioning, seed control, and logging to runs.jsonl.
"""

import os
import time
import requests
from pathlib import Path
from pipeline.helpers import PROJECT_ROOT
from pipeline.logger import log_run

CF_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
CF_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")

def generate_flux_keyframe(prompt: str, output_path: Path, seed: int = 42,
                           model: str = "@cf/black-forest-labs/flux-1-schnell",
                           num_steps: int = 4) -> bool:
    """
    Generate keyframe image using Cloudflare Workers AI FLUX model.
    Returns True if generation succeeds, False if offline/fallback needed.
    """
    start_time = time.time()
    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        # Offline or unconfigured
        latency = (time.time() - start_time) * 1000
        log_run("Stage 3: FLUX-Keyframes", output_path.stem, model,
                {"prompt": prompt, "seed": seed, "status": "UNCONFIGURED_FALLBACK"},
                latency_ms=latency, status="FALLBACK")
        return False

    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {CF_API_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "prompt": prompt,
        "seed": seed,
        "num_steps": num_steps
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        latency = (time.time() - start_time) * 1000
        if resp.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(resp.content)
            log_run("Stage 3: FLUX-Keyframes", output_path.stem, model,
                    {"prompt": prompt, "seed": seed, "steps": num_steps},
                    latency_ms=latency, status="GENERATED")
            return True
        else:
            log_run("Stage 3: FLUX-Keyframes", output_path.stem, model,
                    {"error": resp.text}, latency_ms=latency, status="FAILED")
            return False
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        log_run("Stage 3: FLUX-Keyframes", output_path.stem, model,
                {"error": str(e)}, latency_ms=latency, status="ERROR")
        return False

if __name__ == "__main__":
    test_out = PROJECT_ROOT / "outputs" / "keyframes" / "test_flux.png"
    prompt = "Ethiopian highland agricultural farm terraces, golden hour, 35mm film photography"
    success = generate_flux_keyframe(prompt, test_out)
    print(f"FLUX generation test: {'Success' if success else 'Fallback (no credentials)'}")
