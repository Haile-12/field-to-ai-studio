"""End-to-end pipeline orchestrator."""

import importlib
import sys
import time

from pipeline.config import load_settings
from pipeline.validator import validate_storyboard


def main() -> None:
    t0 = time.time()
    settings = load_settings()

    validate_storyboard(settings)
    importlib.import_module("pipeline.01_script_storyboard").run_script_stage(settings)
    importlib.import_module("pipeline.02_narration").generate_narration(settings)
    importlib.import_module("pipeline.03_keyframes").process_keyframes(settings)
    importlib.import_module("pipeline.04_moving_shots").generate_moving_shots(settings)
    importlib.import_module("pipeline.05_music").generate_music(settings)
    importlib.import_module("pipeline.06_assemble").assemble_film(settings)

    elapsed = time.time() - t0
    print(f"Pipeline finished in {elapsed:.2f}s. Outputs: outputs/heritage_9_16.mp4, outputs/heritage_16_9.mp4")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Pipeline halted: {exc}", file=sys.stderr)
        sys.exit(1)
