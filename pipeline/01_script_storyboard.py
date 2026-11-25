import time
from pathlib import Path
from pipeline.helpers import PROJECT_ROOT, load_storyboard
from pipeline.logger import log_run

def parse_and_verify_storyboard():
    """Stage 1: Ingest storyboard, verify raw assets exist, and print shot map."""
    start_time = time.time()
    sb = load_storyboard()
    shots = sb.get("shots", [])
    
    print(f"--- Stage 1: Script & Storyboard Manifest ({len(shots)} Shots) ---")
    total_duration = 0
    missing_assets = []
    
    for shot in shots:
        s_id = shot["id"]
        dur = shot["duration_sec"]
        total_duration += dur
        asset_rel = shot["source_asset"]
        asset_path = PROJECT_ROOT / asset_rel
        exists = asset_path.exists()
        if not exists:
            missing_assets.append((s_id, asset_rel))
        print(f"  [{s_id}] {dur}s | {shot['chapter']} | Asset: {asset_rel} (Exists: {exists})")
    
    latency = (time.time() - start_time) * 1000
    if missing_assets:
        print(f"✗ Missing assets: {missing_assets}")
        log_run("Stage 1: Script", "all", "python-manifest", {"missing": len(missing_assets)}, latency_ms=latency, status="MISSING_ASSETS")
        return False

    log_run("Stage 1: Script", "all", "python-manifest", {"total_duration_sec": total_duration, "shots_count": len(shots)}, latency_ms=latency, status="SUCCESS")
    print(f"✓ Storyboard verified: Total duration = {total_duration}s. All assets present.")
    return True

if __name__ == "__main__":
    parse_and_verify_storyboard()
