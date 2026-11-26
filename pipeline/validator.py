"""Stage 0: Validate storyboard.json against schema and timeline invariants."""

import json
import sys
import time
from jsonschema import ValidationError, validate

from pipeline.config import Settings, load_settings
from pipeline.logger import log_run


def validate_storyboard(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    t0 = time.time()

    if not settings.schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {settings.schema_path}")
    if not settings.storyboard_path.exists():
        raise FileNotFoundError(f"Storyboard not found: {settings.storyboard_path}")

    schema = json.loads(settings.schema_path.read_text(encoding="utf-8"))
    storyboard = json.loads(settings.storyboard_path.read_text(encoding="utf-8"))

    try:
        validate(instance=storyboard, schema=schema)
    except ValidationError as err:
        latency_ms = (time.time() - t0) * 1000
        log_run("Stage 0: Validation", "all", "jsonschema", {"error": err.message}, latency_ms=latency_ms, status="INVALID")
        print(f"Storyboard validation failed: {err.message}")
        sys.exit(1)

    shots = storyboard.get("shots", [])
    total_dur = sum(s["duration_sec"] for s in shots)
    if not (60.0 <= total_dur <= 90.0):
        raise ValueError(f"Total shot duration {total_dur:.2f}s violates the 60-90s window.")

    missing = [s["source_asset"] for s in shots if not (settings.project_root / s["source_asset"]).exists()]
    if missing:
        raise FileNotFoundError(f"Missing source assets: {missing}")

    latency_ms = (time.time() - t0) * 1000
    log_run(
        "Stage 0: Validation",
        "all",
        "jsonschema",
        {"shots": len(shots), "total_duration_sec": round(total_dur, 2)},
        latency_ms=latency_ms,
        status="VALID",
    )
    print(f"Stage 0 passed: {len(shots)} shots, {total_dur:.1f}s total.")
    return True


if __name__ == "__main__":
    validate_storyboard()
