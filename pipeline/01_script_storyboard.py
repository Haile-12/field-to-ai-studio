"""Stage 1: Script verification and Amharic translation check via Gemini 3.8 Flash / Flash-Lite."""

import json
import time

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, load_storyboard
from pipeline.logger import log_run
from pipeline.providers.gemini import generate_text


def run_script_stage(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    ensure_dirs(settings.outputs_dir)
    storyboard = load_storyboard(settings.storyboard_path)
    shots = storyboard["shots"]

    if not settings.has_gemini:
        raise RuntimeError(
            "GEMINI_API_KEY is missing in .env. Set GEMINI_API_KEY to run Stage 1 (Gemini script & Amharic translation)."
        )

    cache_key = compute_hash(
        json.dumps(shots, ensure_ascii=False),
        settings.gemini_text_model,
        settings.gemini_translate_model,
    )
    review_path = settings.outputs_dir / f"script_review_{cache_key}.json"

    t0 = time.time()
    if review_path.exists():
        latency_ms = (time.time() - t0) * 1000
        log_run("Stage 1: Script", "all", settings.gemini_text_model, {"cached": True}, latency_ms=latency_ms, status="CACHE_HIT", cached=True)
        print(f"Stage 1 cached: {review_path.name}")
        return True

    script_lines = [
        f"{s['id']} ({s['duration_sec']}s) [{s['chapter']}]: {s['visual_description']}"
        for s in shots
    ]
    script_review = generate_text(
        settings,
        "Check pacing and narrative flow for this 81.2s documentary storyboard. Return brief JSON.\n\n" + "\n".join(script_lines),
        stage="Stage 1: Script",
        shot_id="all",
        model=settings.gemini_text_model,
        fallback_model=settings.gemini_translate_model,
    )

    trans_lines = [
        f"{s['id']}: AM='{s['narration']['amharic']}' | EN='{s['narration']['english_subtitle']}'"
        for s in shots
    ]
    translation_review = generate_text(
        settings,
        "Verify each Amharic narration line matches its English subtitle accurately. Return brief JSON.\n\n" + "\n".join(trans_lines),
        stage="Stage 1: Translation",
        shot_id="all",
        model=settings.gemini_translate_model,
    )

    review_path.write_text(
        json.dumps({"script_review": script_review, "translation_review": translation_review}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Stage 1 complete: Gemini script & translation review saved to {review_path.name}")
    return True


if __name__ == "__main__":
    run_script_stage()
