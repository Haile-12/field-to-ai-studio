"""Speech-synchronized ASS subtitle generator."""

import json
import struct
import wave
from pathlib import Path


def _get_speech_window(wav_path: Path, threshold: int = 380) -> tuple[float, float]:
    if not wav_path.exists():
        return 0.20, 5.50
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
        return first_spk or 0.20, last_spk or (n_frames / rate)
    except Exception:
        return 0.20, 5.50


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

        spk_start, spk_end = _get_speech_window(audio_dir / f"{shot_id}.wav")
        sub_start = shot_start + spk_start
        sub_end = min(shot_end, shot_start + spk_end + 0.45)
        spoken_dur = max(1.0, spk_end - spk_start)

        words = raw_text.split()
        cs_per_word = max(12, int(spoken_dur * 100) // max(1, len(words)))

        k_lines = [
            " ".join(f"{{\\kf{cs_per_word}}}{w}" for w in line.split())
            for line in _wrap(raw_text, max_chars)
        ]
        body = "\\N".join(k_lines)
        events.append(f"Dialogue: 0,{_ass_time(sub_start)},{_ass_time(sub_end)},Sub,,0,0,0,,{{\\fad(100,150)}}{body}")

    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
