#!/usr/bin/env python3
"""
Orchestrator script for 'From the Field to AI, and Back to the Field'.
Runs the entire multi-model studio pipeline end-to-end with one command:
    python -m pipeline.run
"""

import sys
import time
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import sys
import time
import importlib
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.validator import validate_storyboard

# Import numbered stages via importlib
stage1 = importlib.import_module("pipeline.01_script_storyboard")
stage2 = importlib.import_module("pipeline.02_narration")
stage3 = importlib.import_module("pipeline.03_keyframes")
stage4 = importlib.import_module("pipeline.04_moving_shots")
stage5 = importlib.import_module("pipeline.05_music")
stage6 = importlib.import_module("pipeline.06_assemble")

def run_pipeline():
    start_time = time.time()
    print("================================================================================")
    print("  FROM THE FIELD TO AI, AND BACK TO THE FIELD (ከእርሻ ወደ AI፤ ከAI ወደ እርሻ)")
    print("  Automated AI Studio Pipeline Runner")
    print("================================================================================")
    
    # Stage 0: Schema Validation
    validate_storyboard()
    
    # Stage 1: Script Manifest Verification
    if not stage1.parse_and_verify_storyboard():
        sys.exit(1)
        
    # Stage 2: Narration Synthesis (Amharic)
    stage2.generate_narration()
    
    # Stage 3: Keyframe Compositing & Aspect-Ratio Scaling
    stage3.process_keyframes()
    
    # Stage 4: Moving Shots Synthesis (Ken Burns & Motion Engine)
    stage4.generate_moving_shots()
    
    # Stage 5: Original Score Composition
    stage5.generate_music()
    
    # Stage 6: Master Video & Audio Assembly (Ducking, Subtitles, Export)
    stage6.assemble_film()
    
    total_elapsed = time.time() - start_time
    print("================================================================================")
    print(f"  ✓ PIPELINE EXECUTION COMPLETE ({total_elapsed:.2f} seconds)")
    print("  Outputs:")
    print("    • Vertical (9:16):   outputs/heritage_9_16.mp4")
    print("    • Horizontal (16:9): outputs/heritage_16_9.mp4")
    print("    • Subtitles (SRT):   outputs/subtitles.srt")
    print("    • Execution Log:     runs.jsonl")
    print("================================================================================")

if __name__ == "__main__":
    run_pipeline()
