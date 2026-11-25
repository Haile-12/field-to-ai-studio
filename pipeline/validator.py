import json
import sys
import time
from pathlib import Path
from jsonschema import validate, ValidationError

from pipeline.helpers import PROJECT_ROOT
from pipeline.logger import log_run

def validate_storyboard():
    """Validate storyboard.json against schema/storyboard.schema.json."""
    start_time = time.time()
    schema_path = PROJECT_ROOT / "schema" / "storyboard.schema.json"
    storyboard_path = PROJECT_ROOT / "storyboard.json"

    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    if not storyboard_path.exists():
        raise FileNotFoundError(f"Storyboard not found: {storyboard_path}")

    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)
    with open(storyboard_path, "r", encoding="utf-8") as f:
        storyboard = json.load(f)

    try:
        validate(instance=storyboard, schema=schema)
        latency = (time.time() - start_time) * 1000
        log_run("Stage 0: Validation", "all", "jsonschema-validator", {"schema_version": schema.get("$schema")}, latency_ms=latency, status="VALID")
        print("✓ Storyboard contract validation: PASSED (Schema conforms strictly).")
        return True
    except ValidationError as err:
        latency = (time.time() - start_time) * 1000
        log_run("Stage 0: Validation", "all", "jsonschema-validator", {}, latency_ms=latency, status="INVALID")
        print(f"✗ Storyboard validation error: {err.message}")
        sys.exit(1)

if __name__ == "__main__":
    validate_storyboard()
