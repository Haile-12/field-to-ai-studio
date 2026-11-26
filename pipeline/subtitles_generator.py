"""Speech-synchronized sentence-level ASS subtitle generator."""

import json
import re
import struct
import wave
from pathlib import Path


def _get_speech_window(wav_path: Path, threshold: int = 480) -> tuple[float, float]:
    if not wav_path.exists():
        return 0.10, 5.50
    try:
        with wave.open(str(wav_path), "r") as wf:
            n_channels = wf.getnchannels()
            rate = wf.getframerate()
            n_frames = wf.getnframes()
            frames = wf.readframes(n_frames)
        samples = struct.unpack(f"<{n_frames * n_channels}h", frames)
        if n_channels == 2:
            samples = samples[0::2]
        chunk_size = int(rate * 0.05)
        first_spk = None
        last_spk = 0.0
        for idx in range(0, len(samples), chunk_size):
            chunk = samples[idx : idx + chunk_size]
            if not chunk:
                continue
            rms = (sum(s * s for s in chunk) / len(chunk)) ** 0.5
            if rms > threshold:
                if first_spk is None:
                    first_spk = max(0.0, (idx / rate) - 0.05)
                last_spk = (idx + chunk_size) / rate
        return first_spk if first_spk is not None else 0.10, last_spk or (n_frames / rate)
    except Exception:
        return 0.10, 5.50


def _get_internal_pauses(wav_path: Path, spk_start: float, spk_end: float, threshold: int = 260) -> list[float]:
    """Find silence midpoints inside [spk_start, spk_end] for sentence-level subtitle alignment."""
    if not wav_path.exists():
        return []
    try:
        with wave.open(str(wav_path), "r") as wf:
            rate = wf.getframerate()
            n_frames = wf.getnframes()
            frames = wf.readframes(n_frames)
        samples = struct.unpack(f"<{n_frames}h", frames)
        chunk_size = int(rate * 0.05)
        pauses: list[float] = []
        in_sil = False
        sil_start = 0.0
        for idx in range(0, len(samples), chunk_size):
            t = idx / rate
            if t < spk_start + 0.6 or t > spk_end - 0.6:
                in_sil = False
                continue
            chunk = samples[idx : idx + chunk_size]
            if not chunk:
                continue
            rms = (sum(s * s for s in chunk) / len(chunk)) ** 0.5
            if rms < threshold:
                if not in_sil:
                    in_sil = True
                    sil_start = t
            elif in_sil:
                in_sil = False
                if t - sil_start >= 0.20:
                    pauses.append(round((sil_start + t) / 2.0, 2))
        return pauses
    except Exception:
        return []


def _split_clauses(text: str) -> list[str]:
    """Split a subtitle into readable film sentences/clauses."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?—;])\s+", text.strip()) if p.strip()]
    return parts if parts else [text.strip()]


def _wrap(text: str, max_chars: int) -> list[str]:
    lines, current, cur_len = [], [], 0
    for word in text.split():
        if cur_len + len(word) + 1 > max_chars and current:
            lines.append(" ".join(current))
            current = [word]
            cur_len = len(word)
        else:
            current.append(word)
            cur_len += len(word) + 1
    if current:
        lines.append(" ".join(current))
    return lines


def _ass_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"


def generate_typewriter_ass(storyboard_path: Path, ass_path: Path, audio_dir: Path, aspect: str = "9_16") -> None:
    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    is_vertical = aspect == "9_16"
    play_w, play_h = (1080, 1920) if is_vertical else (1920, 1080)

    font_size = 44 if is_vertical else 48
    max_chars = 32 if is_vertical else 50
    margin_v = 145 if is_vertical else 85
    margin_lr = 60 if is_vertical else 100

    header = (
        "[Script Info]\n"
        "Title: The Heritage Short\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {play_w}\n"
        f"PlayResY: {play_h}\n"
        "ScaledBorderAndShadow: yes\n"
        "WrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Sub,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0.5,0,1,3.0,1.5,2,{margin_lr},{margin_lr},{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    events = []
    for shot in sb["shots"]:
        shot_id = shot["id"]
        shot_start = float(shot["start_sec"])
        shot_end = float(shot["end_sec"])
        raw_text = shot["narration"]["english_subtitle"].strip()
        wav_path = audio_dir / f"{shot_id}.wav"

        spk_start, spk_end = _get_speech_window(wav_path)
        spk_start = max(0.08, spk_start)
        spk_end = min((shot_end - shot_start) - 0.08, spk_end + 0.12)
        clauses = _split_clauses(raw_text)
        total_chars = max(1, sum(len(c) for c in clauses))

        # Compute expected clause boundaries by character share, then snap to real audio pauses when nearby
        pauses = _get_internal_pauses(wav_path, spk_start, spk_end)
        spoken_dur = max(0.5, spk_end - spk_start)
        rel_bounds = [spk_start]
        cum = 0
        for c in clauses[:-1]:
            cum += len(c)
            expected_t = spk_start + spoken_dur * (cum / total_chars)
            nearest = min(pauses, key=lambda p: abs(p - expected_t)) if pauses else None
            if nearest is not None and abs(nearest - expected_t) <= 0.85 and nearest > rel_bounds[-1] + 0.4:
                rel_bounds.append(nearest)
            else:
                rel_bounds.append(round(expected_t, 2))
        rel_bounds.append(spk_end)

        for idx, clause in enumerate(clauses):
            c_start = shot_start + rel_bounds[idx]
            c_end = min(shot_end, shot_start + rel_bounds[idx + 1])
            wrapped_lines = _wrap(clause, max_chars)
            line_words = [ln.split() for ln in wrapped_lines]
            total_words = sum(len(lw) for lw in line_words)
            if total_words <= 1 or c_end - c_start <= 0.25:
                body = "\\N".join(wrapped_lines)
                events.append(f"Dialogue: 0,{_ass_time(c_start)},{_ass_time(c_end)},Sub,,0,0,0,,{{\\fad(60,80)}}{body}")
                continue

            # Reveal words progressively as spoken, holding the completed clause for the final 0.20s
            typing_span = max(0.20, (c_end - c_start) - 0.20)
            step_dur = typing_span / total_words
            for step in range(1, total_words + 1):
                t_a = c_start + (step - 1) * step_dur
                t_b = c_end if step == total_words else c_start + step * step_dur
                if t_b <= t_a:
                    continue
                rendered_lines = []
                word_idx = 0
                for lw in line_words:
                    vis = []
                    hid = []
                    for w in lw:
                        if word_idx < step:
                            vis.append(w)
                        else:
                            hid.append(w)
                        word_idx += 1
                    if vis and hid:
                        rendered_lines.append("{\\alpha&H00&}" + " ".join(vis) + " {\\alpha&HFF&}" + " ".join(hid))
                    elif vis:
                        rendered_lines.append("{\\alpha&H00&}" + " ".join(vis))
                    else:
                        rendered_lines.append("{\\alpha&HFF&}" + " ".join(hid))
                body = "\\N".join(rendered_lines)
                fad = "{\\fad(0,80)}" if step == total_words else ""
                events.append(f"Dialogue: 0,{_ass_time(t_a)},{_ass_time(t_b)},Sub,,0,0,0,,{fad}{body}")

    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
