"""
Subtitles Generator — 100% Synchronized Typewriter ASS Subtitles.
Features:
- Timing is locked 100% to the master film timeline from storyboard.json
- Each line starts at shot start_sec and ends at shot end_sec
- Smooth \\kf karaoke typewriter reveal spreads across the spoken words
- Bold white typography with crisp black outline, 100% transparent background
- Positioned strictly in the bottom safe zone (MarginV=140 for 9:16, MarginV=80 for 16:9)
"""

import json
from pathlib import Path

def _wrap(text: str, max_chars: int) -> list:
    words = text.split()
    lines = []
    current = []
    cur_len = 0
    for w in words:
        if cur_len + len(w) + 1 > max_chars and current:
            lines.append(" ".join(current))
            current = [w]
            cur_len = len(w)
        else:
            current.append(w)
            cur_len += len(w) + 1
    if current:
        lines.append(" ".join(current))
    return lines

def _ass_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"

def generate_typewriter_ass(storyboard_path: Path, ass_path: Path, aspect: str = "9_16"):
    with open(storyboard_path, "r", encoding="utf-8") as f:
        sb = json.load(f)

    is_vertical = (aspect == "9_16")
    play_w, play_h = (1080, 1920) if is_vertical else (1920, 1080)

    font_size  = 42 if is_vertical else 46
    max_chars  = 34 if is_vertical else 52
    margin_v   = 140 if is_vertical else 80
    margin_lr  = 60 if is_vertical else 100
    outline    = 2.8 if is_vertical else 3.2
    shadow     = 1.0

    header = f"""[Script Info]
Title: Heritage Documentary — Synchronized Subtitles
ScriptType: v4.00+
PlayResX: {play_w}
PlayResY: {play_h}
ScaledBorderAndShadow: yes
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0.5,0,1,{outline},{shadow},2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events = []

    for shot in sb["shots"]:
        start_sec = shot["start_sec"]
        end_sec   = shot["end_sec"]
        dur       = end_sec - start_sec
        raw_text  = shot["narration"]["english_subtitle"].strip()

        lines = _wrap(raw_text, max_chars)
        words_all = raw_text.split()
        word_count = len(words_all)

        # Spoken duration is ~dur - 0.5s pause
        spoken_dur = max(1.0, dur - 0.5)
        total_cs = int(spoken_dur * 100)
        cs_per_word = max(10, total_cs // max(1, word_count))

        k_lines = []
        for line in lines:
            line_words = line.split()
            parts = []
            for w in line_words:
                parts.append(f"{{\\kf{cs_per_word}}}{w}")
            k_lines.append(" ".join(parts))

        typewriter_body = "\\N".join(k_lines)
        full_text = f"{{\\fad(150,100)}}{typewriter_body}"

        t_start = _ass_time(start_sec)
        t_end   = _ass_time(end_sec)
        events.append(f"Dialogue: 0,{t_start},{t_end},Sub,,0,0,0,,{full_text}")

    full_ass = header + "\n".join(events) + "\n"
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(full_ass)
    print(f"  Generated synchronized subtitles: {ass_path.name}")

if __name__ == "__main__":
    sb_path = Path("storyboard.json")
    generate_typewriter_ass(sb_path, Path("outputs/subtitles_9_16.ass"), "9_16")
    generate_typewriter_ass(sb_path, Path("outputs/subtitles_16_9.ass"), "16_9")
