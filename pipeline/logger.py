import json
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_ROOT / "runs.jsonl"

def log_run(stage, shot_id, model, params, seed=42, latency_ms=0, cost=0.0, status="SUCCESS", cached=False):
    """Append a structured log record to runs.jsonl."""
    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "stage": stage,
        "shot_id": shot_id,
        "model": model,
        "parameters": params,
        "seed": seed,
        "latency_ms": round(latency_ms, 2),
        "cost_usd": cost,
        "status": status,
        "cached": cached
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[{stage}] {shot_id}: {status} (cached={cached}, latency={latency_ms:.1f}ms, cost=${cost:.4f})")
