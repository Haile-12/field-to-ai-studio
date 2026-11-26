"""Clean generated pipeline outputs and runs.jsonl while preserving Kaggle assets."""

import shutil
import sys

from pipeline.config import load_settings


def clean_outputs(remove_all: bool = False) -> None:
    s = load_settings()

    s.runs_log_path.unlink(missing_ok=True)
    shutil.rmtree(s.keyframes_dir, ignore_errors=True)
    shutil.rmtree(s.video_dir, ignore_errors=True)

    for pattern in ("*.mp4", "*.jpg", "*.ass", "*.txt", "script_review_*.json"):
        for p in s.outputs_dir.glob(pattern):
            p.unlink(missing_ok=True)

    if s.audio_dir.exists():
        for pattern in (
            "shot_*.wav",
            "score_*.wav",
            "narration_full.wav",
            "narration_unified_master.wav",
            "master_audio_ducked.wav",
            "*.tmp.*",
        ):
            for p in s.audio_dir.glob(pattern):
                p.unlink(missing_ok=True)

    if remove_all:
        shutil.rmtree(s.outputs_dir / "voice_samples", ignore_errors=True)
        print("Cleaned generated outputs, voice_samples, and runs.jsonl (preserved Kaggle ace_step_score.wav, candidate_*.wav, wan2_clips, heritage_keyframes.zip).")
    else:
        print("Cleaned generated outputs and runs.jsonl (preserved Kaggle assets).")


if __name__ == "__main__":
    clean_outputs(remove_all=("--all" in sys.argv))
