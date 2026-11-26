"""Structured JSONL execution logger for model calls and stage runs."""

import json
from datetime import datetime, timezone
from typing import Any

from pipeline.config import PROJECT_ROOT

LOG_FILE = PROJECT_ROOT / "runs.jsonl"


def log_run(
    stage: str,
    shot_id: str,
    model: str,
    params: dict[str, Any],
    seed: int = 42,
    latency_ms: float = 0.0,
    cost_usd: float = 0.0,
    status: str = "SUCCESS",
    cached: bool = False,
) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "shot_id": shot_id,
        "model": model,
        "parameters": params,
        "seed": seed,
        "latency_ms": round(latency_ms, 2),
        "cost_usd": round(cost_usd, 6),
        "status": status,
        "cached": cached,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[{stage}] {shot_id}: {status} (model={model}, cached={cached}, latency={latency_ms:.1f}ms)")
