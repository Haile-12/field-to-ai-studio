"""Stage 2: Pure-Amharic narration synthesis (exact per-shot frame-aligned sync + consistent voice)."""

import json
import math
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import compute_hash, ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run
from pipeline.providers.gemini import synthesize_tts


def _edge_tts_synthesize(text: str, out_mp3: Path) -> None:
    edge_bin = Path(sys.executable).parent / "edge-tts.exe"
    cmd_base = [str(edge_bin)] if edge_bin.exists() else [sys.executable, "-m", "edge_tts"]
    cmd = cmd_base + [
        "--voice", "am-ET-AmehaNeural",
        "--rate", "+14%",
        "--pitch", "+0Hz",
        "--text", text,
        "--write-media", str(out_mp3),
    ]
    subprocess.run(cmd, check=True, timeout=60)


def _detect_safe_end(wav_path: Path) -> float:
    """
    Preserve 100% of spoken words while trimming only a post-speech trailing noise spike
    if a clear silence gap (>=0.15s) precedes it in the last 1.5 seconds.
    """
    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)

    samples = struct.unpack(f"<{n}h", raw)
    total_s = n / rate
    step = int(rate * 0.05)  # 50ms
    rms_list = []
    for i in range(0, len(samples), step):
        chunk = samples[i : i + step]
        if chunk:
            rms = (sum(s * s for s in chunk) / len(chunk)) ** 0.5
            rms_list.append((i / rate, rms))

    # Look only in the final 1.5s for a silence gap (>=3 consecutive chunks < 180 RMS) followed by a spike
    tail_start = max(0, len(rms_list) - 30)
    silent_run = 0
    for idx in range(tail_start, len(rms_list)):
        t, rms = rms_list[idx]
        if rms < 180:
            silent_run += 1
            if silent_run >= 3 and idx + 1 < len(rms_list):
                # Check if there is a spike after this silence
                if any(r > 400 for _, r in rms_list[idx + 1 :]):
                    return round(t + 0.05, 2)
        else:
            silent_run = 0
    return round(total_s, 2)


def _master_shot_audio(ffmpeg_bin: str, raw_audio: Path, out_wav: Path) -> float:
    """Master a single shot's raw TTS audio cleanly without clipping end words, snapped to a 24fps frame boundary."""
    wav_for_probe = raw_audio
    tmp_probe_wav: Path | None = None
    if raw_audio.suffix.lower() != ".wav":
        tmp_probe_wav = raw_audio.with_suffix(".probe.wav")
        subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(raw_audio), "-ar", "48000", "-ac", "1", str(tmp_probe_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wav_for_probe = tmp_probe_wav

    try:
        safe_end = _detect_safe_end(wav_for_probe)
    finally:
        if tmp_probe_wav is not None:
            tmp_probe_wav.unlink(missing_ok=True)
    # Snap up to exact 24fps video frame boundary with 0.15s clean breathing room at the end
    tempo_filter = ""
    effective_end = safe_end
    if safe_end > 87.0:
        # Preserve pitch while gently tightening delivery so unified film stays strictly <= 87s (under 90s cap)
        tempo = min(1.18, round(safe_end / 85.5, 4))
        tempo_filter = f"atempo={tempo:.4f},"
        effective_end = safe_end / tempo

    frames = max(24, math.ceil((effective_end + 0.15) * 24))
    exact_dur = round(frames / 24.0, 3)
    fade_st = max(0.0, effective_end - 0.10)

    filters = [
        "highpass=f=85",
        "equalizer=f=220:t=q:w=1.0:g=1.2",
        "equalizer=f=3200:t=q:w=1.1:g=2.5",
        "acompressor=threshold=-18dB:ratio=3.0:attack=15:release=180:makeup=2",
        "loudnorm=I=-16:TP=-1.5:LRA=7",
    ]
    if tempo_filter:
        filters.append(tempo_filter.rstrip(","))
    filters.extend([
        f"afade=t=out:st={fade_st:.3f}:d=0.10",
        f"apad=whole_dur={exact_dur:.3f}",
    ])
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(raw_audio),
        "-t", f"{exact_dur:.3f}",
        "-af", ",".join(filters),
        "-ar", "48000", "-ac", "1",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return exact_dur


def _get_wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        return round(wf.getnframes() / wf.getframerate(), 3)


def _find_pause_boundaries(wav_path: Path, shots: list[dict]) -> list[tuple[float, float]]:
    """
    Select the 9 paragraph breaks using global dynamic programming over detected silences,
    weighting both silence duration (preferring true paragraph pauses) and character-share timing.
    """
    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)

    samples = struct.unpack(f"<{n}h", raw)
    total_dur = n / rate
    step = int(rate * 0.05)

    chunk_rms = []
    for i in range(0, len(samples), step):
        chunk = samples[i : i + step]
        if chunk:
            chunk_rms.append((i / rate, (sum(s * s for s in chunk) / len(chunk)) ** 0.5))

    # Adaptive silence threshold based on the 15th percentile energy so loudnorm never hides real pauses
    sorted_rms = sorted(r for _, r in chunk_rms)
    p15 = sorted_rms[max(0, int(len(sorted_rms) * 0.15))] if sorted_rms else 200.0
    sil_thresh = max(280.0, min(750.0, p15 * 2.2))

    pauses: list[tuple[float, float]] = []  # (midpoint, duration)
    in_sil = False
    sil_start = 0.0
    for t, rms in chunk_rms:
        if rms < sil_thresh:
            if not in_sil:
                in_sil = True
                sil_start = t
        elif in_sil:
            in_sil = False
            dur = t - sil_start
            if dur >= 0.20 and sil_start > 2.0 and t < total_dur - 2.0:
                pauses.append((round((sil_start + t) / 2.0, 2), dur))

    total_chars = max(1, sum(len(s["narration"]["amharic"]) for s in shots))
    expected_durs = [total_dur * (len(s["narration"]["amharic"]) / total_chars) for s in shots]
    expected_ends = []
    cum = 0.0
    for d in expected_durs[:-1]:
        cum += d
        expected_ends.append(cum)

    k = len(expected_ends)  # 9 splits for 10 shots
    if len(pauses) < k:
        splits = [0.0] + [round(e, 2) for e in expected_ends] + [round(total_dur, 2)]
        return [(splits[i], splits[i + 1]) for i in range(len(shots))]

    # DP to choose k strictly increasing pauses with tight per-shot duration bounds
    # so intra-shot sentence pauses can never cause a shot to steal another shot's audio.
    m = len(pauses)
    INF = 1e9
    dp = [[INF] * m for _ in range(k)]
    parent = [[-1] * m for _ in range(k)]

    for j in range(m):
        mid, dur = pauses[j]
        if 0.65 * expected_durs[0] <= mid <= 1.45 * expected_durs[0]:
            dp[0][j] = abs(mid - expected_ends[0]) - min(dur, 1.5) * 2.0

    for i in range(1, k):
        min_d = max(3.5, 0.65 * expected_durs[i])
        max_d = 1.45 * expected_durs[i]
        for j in range(i, m):
            mid_j, dur_j = pauses[j]
            if abs(mid_j - expected_ends[i]) > 6.5:
                continue
            cost_j = abs(mid_j - expected_ends[i]) - min(dur_j, 1.5) * 2.0
            for prev in range(i - 1, j):
                seg_d = mid_j - pauses[prev][0]
                if not (min_d <= seg_d <= max_d):
                    continue
                cand = dp[i - 1][prev] + cost_j
                if cand < dp[i][j]:
                    dp[i][j] = cand
                    parent[i][j] = prev

    best_last = min(
        range(k - 1, m),
        key=lambda j: dp[k - 1][j] if (0.65 * expected_durs[-1] <= total_dur - pauses[j][0] <= 1.45 * expected_durs[-1]) else INF,
    )
    if dp[k - 1][best_last] >= INF / 2:
        splits = [0.0] + [round(e, 2) for e in expected_ends] + [round(total_dur, 2)]
        return [(splits[i], splits[i + 1]) for i in range(len(shots))]

    chosen_idx = []
    cur = best_last
    for i in range(k - 1, -1, -1):
        chosen_idx.append(cur)
        cur = parent[i][cur]
    chosen_idx.reverse()

    splits = [0.0] + [pauses[idx][0] for idx in chosen_idx] + [round(total_dur, 2)]
    return [(splits[i], splits[i + 1]) for i in range(len(shots))]


def generate_narration(settings: Settings | None = None) -> list[Path]:
    settings = settings or load_settings()
    ensure_dirs(settings.audio_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)
    shots = storyboard["shots"]

    if not settings.has_gemini and not settings.allow_tts_fallback:
        raise RuntimeError(
            "GEMINI_API_KEY is missing in .env. Provide GEMINI_API_KEY for Gemini Flash TTS "
            "(or set ALLOW_TTS_FALLBACK=true for Edge TTS fallback)."
        )

    provider_tag = settings.gemini_tts_model if settings.has_gemini else "edge-tts/am-ET-AmehaNeural"
    full_script = "\n\n".join(s["narration"]["amharic"] for s in shots)
    unified_key = compute_hash(full_script, provider_tag, settings.gemini_tts_voice, "v6_studio_under87s")
    unified_master = settings.audio_dir / f"narration_unified_{unified_key}.wav"

    # 1. Primary path: single unified Gemini TTS take (exact --unified-test documentary voice & prosody)
    #    sliced at strictly bounded paragraph pauses so every shot stays 100% synced and <= 90s.
    if settings.has_gemini:
        try:
            if not unified_master.exists():
                raw_tmp = settings.audio_dir / "narration_unified.raw.tmp.wav"
                try:
                    synthesize_tts(settings, full_script, raw_tmp, "all_unified", is_unified=True)
                    _master_shot_audio(ffmpeg_bin, raw_tmp, unified_master)
                finally:
                    raw_tmp.unlink(missing_ok=True)

            bounds = _find_pause_boundaries(unified_master, shots)
            outputs = []
            cur_start = 0.0
            for s, (st, en) in zip(shots, bounds):
                sid = s["id"]
                raw_dur = max(1.0, en - st)
                frames = max(24, round(raw_dur * 24))
                exact_dur = round(frames / 24.0, 3)
                target_wav = settings.audio_dir / f"{sid}.wav"
                fade_out = max(0.0, exact_dur - 0.08)
                subprocess.run(
                    [
                        ffmpeg_bin, "-y", "-ss", f"{st:.3f}", "-t", f"{raw_dur:.3f}",
                        "-i", str(unified_master),
                        "-af", f"afade=t=in:st=0:d=0.04,afade=t=out:st={fade_out:.3f}:d=0.08,apad=whole_dur={exact_dur:.3f}",
                        "-t", f"{exact_dur:.3f}",
                        "-ar", "48000", "-ac", "1", str(target_wav),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                s["start_sec"] = round(cur_start, 3)
                cur_start = round(cur_start + exact_dur, 3)
                s["end_sec"] = cur_start
                s["duration_sec"] = exact_dur
                outputs.append(target_wav)

            total_dur = round(cur_start, 2)
            storyboard["target_duration_seconds"] = total_dur
            settings.storyboard_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Stage 2 complete: unified documentary Amharic narration ({total_dur:.2f}s) frame-synced into {len(outputs)} stems.")
            return outputs
        except RuntimeError as exc:
            if not settings.allow_tts_fallback:
                raise
            print(f"Stage 2 notice: unified Gemini TTS unavailable ({exc}); using consistent edge-tts/am-ET-AmehaNeural (+14%).")

    # 2. Fallback path: unified single-take edge-tts/am-ET-AmehaNeural (+14% rate, -16 LUFS)
    #    so the narrator's voice, tone, and clarity stay 100% consistent across all 10 shots.
    edge_unified_key = compute_hash(full_script, "edge-tts/am-ET-AmehaNeural", "rate+14_v5_studio_consistent")
    edge_unified_master = settings.audio_dir / f"narration_edge_{edge_unified_key}.wav"
    t0_edge = time.time()
    if not edge_unified_master.exists():
        mp3_tmp = settings.audio_dir / "narration_edge_unified.tmp.mp3"
        try:
            _edge_tts_synthesize(full_script, mp3_tmp)
            _master_shot_audio(ffmpeg_bin, mp3_tmp, edge_unified_master)
            log_run("Stage 2: Narration", "all_unified", "edge-tts/am-ET-AmehaNeural", {"unified": True}, latency_ms=(time.time() - t0_edge) * 1000, status="GENERATED")
        finally:
            mp3_tmp.unlink(missing_ok=True)
    else:
        log_run("Stage 2: Narration", "all_unified", "edge-tts/am-ET-AmehaNeural", {"cached": True, "unified": True}, latency_ms=(time.time() - t0_edge) * 1000, status="CACHE_HIT", cached=True)

    bounds = _find_pause_boundaries(edge_unified_master, shots)
    outputs = []
    cur_start = 0.0
    for s, (st, en) in zip(shots, bounds):
        sid = s["id"]
        raw_dur = max(1.0, en - st)
        frames = max(24, round(raw_dur * 24))
        exact_dur = round(frames / 24.0, 3)
        target_wav = settings.audio_dir / f"{sid}.wav"
        fade_out = max(0.0, exact_dur - 0.08)
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-ss", f"{st:.3f}", "-t", f"{raw_dur:.3f}",
                "-i", str(edge_unified_master),
                "-af", f"afade=t=in:st=0:d=0.04,afade=t=out:st={fade_out:.3f}:d=0.08,apad=whole_dur={exact_dur:.3f}",
                "-t", f"{exact_dur:.3f}",
                "-ar", "48000", "-ac", "1", str(target_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        s["start_sec"] = round(cur_start, 3)
        cur_start = round(cur_start + exact_dur, 3)
        s["end_sec"] = cur_start
        s["duration_sec"] = exact_dur
        outputs.append(target_wav)

    total_dur = round(cur_start, 2)
    storyboard["target_duration_seconds"] = total_dur
    settings.storyboard_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Stage 2 complete: unified edge-tts Amharic narration ({total_dur:.2f}s) frame-synced into {len(outputs)} stems.")
    return outputs


if __name__ == "__main__":
    generate_narration()
