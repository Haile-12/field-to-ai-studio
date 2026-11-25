"""
Stage 6: Master Assembly — Cinematic Intro + Outro + Subtitles + Ducked Audio.

Intro card  (3s): Black screen with animated title text burned in via FFmpeg drawtext.
Main film   (90s): 10 shots concatenated with crossfade dissolves between clips.
Outro card  (4s): Black fade-out + AI Disclosure text burned in.

Total target: ~97 seconds.

Subtitles: Enhanced \\kf typewriter ASS subtitles (no background box).
Audio: Voice narration + sidechain-ducked music score, -14 LUFS master.
Output: heritage_9_16.mp4 + heritage_16_9.mp4 + thumbnail_9_16.jpg + thumbnail_16_9.jpg
"""

import subprocess
import time
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, get_ffmpeg_path
from pipeline.logger import log_run
from pipeline.subtitles_generator import generate_typewriter_ass

OUTPUTS_DIR  = PROJECT_ROOT / "outputs"
VIDEO_DIR    = OUTPUTS_DIR / "video"
AUDIO_DIR    = OUTPUTS_DIR / "audio"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run(cmd: list, label: str = ""):
    """Run an FFmpeg command; raise on failure with stderr excerpt."""
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        err = res.stderr.decode("utf-8", errors="ignore")[-1200:]
        raise RuntimeError(f"FFmpeg failed [{label}]:\n{err}")


def _make_intro_card(ffmpeg_bin: str, aspect: str, out_path: Path,
                      title_line1: str, title_line2: str):
    """
    Render a 3-second black intro card with animated title.
    Text fades in over 1s, holds, then the main film begins with a crossfade.
    """
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    fs1 = 68 if aspect == "9_16" else 72   # title font size
    fs2 = 42 if aspect == "9_16" else 46   # subtitle font size
    cy1 = h // 2 - 60
    cy2 = h // 2 + 40

    # drawtext filter: white text, black outline, fade in α=0→1 over first 1s
    # alpha expression: if(lt(t,1), t, 1)   = fade-in
    dt1 = (
        f"drawtext=text='{title_line1}':fontsize={fs1}:fontcolor=white:"
        f"borderw=4:bordercolor=black:x=(w-text_w)/2:y={cy1}:"
        f"alpha='if(lt(t,1),t,1)'"
    )
    dt2 = (
        f"drawtext=text='{title_line2}':fontsize={fs2}:fontcolor=#CCCCCC:"
        f"borderw=3:bordercolor=black:x=(w-text_w)/2:y={cy2}:"
        f"alpha='if(lt(t,1),t,1)'"
    )
    vf = f"color=c=black:s={w}x{h}:r=24[bg];[bg]{dt1},{dt2}"

    cmd = [
        ffmpeg_bin, "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r=24",
        "-vf", f"{dt1},{dt2}",
        "-t", "3",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "fast", "-crf", "17",
        str(out_path)
    ]
    _run(cmd, f"intro_{aspect}")


def _make_outro_card(ffmpeg_bin: str, aspect: str, out_path: Path):
    """
    Render a 4-second black outro with AI Disclosure text centered.
    Text fades in at t=0.5s and holds.
    """
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    fs = 34 if aspect == "9_16" else 38
    cy = h // 2 - 60

    lines = [
        "AI Disclosure",
        "Narration: Microsoft Edge TTS (Amharic, AmehaNeural)",
        "Music: Original acoustic synthesis (Krar + Washint)",
        "Motion: FFmpeg Ken Burns cinematic camera",
        "AI Video: Wan 2.2 TI2V-5B (Kaggle GPU)",
        "Photographs: Personal real photographs only",
        "No AI-generated faces or invented events.",
    ]

    # Build stacked drawtext filters
    dt_filters = []
    for i, line in enumerate(lines):
        y = cy + i * (fs + 12)
        alpha = "if(lt(t,0.5),0,if(lt(t,1.5),t-0.5,1))"
        col = "white" if i == 0 else "#DDDDDD"
        fsz = fs + 8 if i == 0 else fs - 2
        dt_filters.append(
            f"drawtext=text='{line}':fontsize={fsz}:fontcolor={col}:"
            f"borderw=3:bordercolor=black:x=(w-text_w)/2:y={y}:"
            f"alpha='{alpha}'"
        )

    vf = ",".join(dt_filters)
    cmd = [
        ffmpeg_bin, "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r=24",
        "-vf", vf,
        "-t", "4",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "fast", "-crf", "17",
        str(out_path)
    ]
    _run(cmd, f"outro_{aspect}")


def _make_crossfade_concat(ffmpeg_bin: str, clip_list: list,
                            out_path: Path, aspect: str,
                            xfade_dur: float = 0.5):
    """
    Concatenate clips with smooth xfade crossfade dissolves between every pair.
    Uses FFmpeg xfade filter chained for N clips.
    """
    if len(clip_list) == 1:
        cmd = [ffmpeg_bin, "-y", "-i", str(clip_list[0]),
               "-c", "copy", str(out_path)]
        _run(cmd, "single_clip_copy")
        return

    # Build inputs
    inputs = []
    for c in clip_list:
        inputs += ["-i", str(c)]

    # Build filter_complex xfade chain
    # We need cumulative offsets for each transition
    # Gather durations from storyboard; intro=3s, shots from sb, outro=4s
    # We'll probe each clip duration instead to be precise
    def probe_dur(path):
        ffprobe = Path(ffmpeg_bin).with_name("ffprobe.exe")
        cmd2 = [str(ffprobe), "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path)]
        try:
            r = subprocess.run(cmd2, capture_output=True, text=True, timeout=15)
            return float(r.stdout.strip())
        except Exception:
            return 8.0

    durations = [probe_dur(c) for c in clip_list]

    fc_parts = []
    n = len(clip_list)
    # label for stream i is [v{i}]
    # First input label
    prev_label = "[0:v]"
    offset = 0.0
    for i in range(1, n):
        offset += durations[i - 1] - xfade_dur
        out_label = f"[xf{i}]" if i < n - 1 else "[vout]"
        fc_parts.append(
            f"{prev_label}[{i}:v]xfade=transition=dissolve:"
            f"duration={xfade_dur}:offset={offset:.3f}{out_label}"
        )
        prev_label = out_label

    filter_str = ";".join(fc_parts)

    cmd = [ffmpeg_bin, "-y"] + inputs + [
        "-filter_complex", filter_str,
        "-map", "[vout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "fast", "-crf", "17",
        str(out_path)
    ]
    _run(cmd, f"xfade_concat_{aspect}")


def _make_thumbnail(ffmpeg_bin: str, shot_09_keyframe: Path,
                    out_path: Path, aspect: str):
    """
    Generate a cinematic thumbnail from shot_09 (engineer in field).
    - Warm cinematic grade
    - Bold title text overlay
    - High-quality JPEG
    """
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    title1 = "From the Field"
    title2 = "to AI — and Back"
    fs1 = 72 if aspect == "9_16" else 80
    fs2 = 56 if aspect == "9_16" else 62
    # Position title at top 20% of frame
    y1 = int(h * 0.12)
    y2 = int(h * 0.12) + fs1 + 20

    # Bottom tagline
    tag = "EthioCropAI · A Personal Story"
    fst = 36 if aspect == "9_16" else 40
    yt  = int(h * 0.88)

    grade = "eq=contrast=1.15:brightness=0.02:saturation=1.25"
    vignette = "vignette=angle=0.4"
    dt1 = (f"drawtext=text='{title1}':fontsize={fs1}:fontcolor=white:"
           f"borderw=5:bordercolor=black:x=(w-text_w)/2:y={y1}")
    dt2 = (f"drawtext=text='{title2}':fontsize={fs2}:fontcolor=#FFD700:"
           f"borderw=5:bordercolor=black:x=(w-text_w)/2:y={y2}")
    dt3 = (f"drawtext=text='{tag}':fontsize={fst}:fontcolor=#CCCCCC:"
           f"borderw=3:bordercolor=black:x=(w-text_w)/2:y={yt}")

    vf = f"scale={w}:{h}:flags=lanczos,{grade},{vignette},{dt1},{dt2},{dt3}"

    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(shot_09_keyframe),
        "-vf", vf,
        "-vframes", "1",
        "-q:v", "2",   # JPEG quality 2 = near-lossless
        str(out_path)
    ]
    _run(cmd, f"thumbnail_{aspect}")


# ---------------------------------------------------------------------------
# Main assembly
# ---------------------------------------------------------------------------

def assemble_film():
    """Stage 6: Full master assembly with intro, crossfades, outro, subtitles, thumbnail."""
    print("--- Stage 6: Master Assembly (Intro + Crossfades + Outro + Subtitles) ---")
    t0 = time.time()
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])

    # --- Step 1: Enhanced typewriter ASS subtitles ---
    ass_9_16 = OUTPUTS_DIR / "subtitles_9_16.ass"
    ass_16_9 = OUTPUTS_DIR / "subtitles_16_9.ass"
    generate_typewriter_ass(PROJECT_ROOT / "storyboard.json", ass_9_16, "9_16")
    generate_typewriter_ass(PROJECT_ROOT / "storyboard.json", ass_16_9, "16_9")

    # --- Step 2: Compile narration audio stem ---
    concat_audio_txt = OUTPUTS_DIR / "concat_audio.txt"
    with open(concat_audio_txt, "w", encoding="utf-8") as f:
        for shot in shots:
            wav = AUDIO_DIR / f"{shot['id']}.wav"
            f.write(f"file '{wav.as_posix()}'\n")

    full_narration = AUDIO_DIR / "narration_full.wav"
    _run([
        ffmpeg_bin, "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_audio_txt),
        "-c", "copy",
        str(full_narration)
    ], "concat_narration")
    print(f"  • Narration compiled: {full_narration.name}")

    # --- Step 3: Sidechain-ducked master audio ---
    score_file  = AUDIO_DIR / "score_soundtrack.wav"
    mixed_audio = AUDIO_DIR / "master_audio_ducked.wav"

    # Sidechain: music ducks ~12 dB under voice, swells in pauses.
    # Narration is [1:a], music [0:a].
    fc_audio = (
        "[0:a][1:a]sidechaincompress="
        "threshold=0.025:ratio=6:attack=160:release=900[ducked];"
        "[ducked][1:a]amix=inputs=2:weights=0.72 1.50[blend];"
        "[blend]loudnorm=I=-14:TP=-1.0:LRA=10[master]"
    )
    _run([
        ffmpeg_bin, "-y",
        "-i", str(score_file),
        "-i", str(full_narration),
        "-filter_complex", fc_audio,
        "-map", "[master]",
        "-c:a", "pcm_s16le", "-ar", "48000",
        str(mixed_audio)
    ], "sidechain_mix")
    print(f"  • Master audio ducked (-14 LUFS): {mixed_audio.name}")

    # Also produce a 3s silent intro WAV and 4s silent outro WAV
    # so the subtitle offset remains correct (subtitles start at t=3s)
    # We handle this by burning subtitles at an offset inside the final pass.

    # --- Step 4: Per-aspect assembly ---
    for aspect in ["9_16", "16_9"]:
        asp_t0 = time.time()
        w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
        print(f"\n  ═══ Assembling {aspect.replace('_', ':')} ═══")

        # 4a. Intro card (3s)
        intro_clip = OUTPUTS_DIR / f"intro_{aspect}.mp4"
        _make_intro_card(ffmpeg_bin, aspect, intro_clip,
                         "From the Field to AI",
                         "and Back to the Field")
        print(f"    ✓ Intro card: {intro_clip.name}")

        # 4b. Outro / disclosure card (4s)
        outro_clip = OUTPUTS_DIR / f"outro_{aspect}.mp4"
        _make_outro_card(ffmpeg_bin, aspect, outro_clip)
        print(f"    ✓ Outro card: {outro_clip.name}")

        # 4c. Collect shot clips
        shot_clips = []
        for shot in shots:
            clip = VIDEO_DIR / f"clip_{shot['id']}_{aspect}.mp4"
            if not clip.exists():
                raise FileNotFoundError(f"Missing clip: {clip}")
            shot_clips.append(clip)

        # Full ordered list: intro + 10 shots + outro
        all_clips = [intro_clip] + shot_clips + [outro_clip]

        # 4d. Crossfade concat → temp video (video only)
        temp_xfade = OUTPUTS_DIR / f"temp_xfade_{aspect}.mp4"
        print(f"    • Building {len(all_clips)}-clip xfade concat...")
        _make_crossfade_concat(ffmpeg_bin, all_clips, temp_xfade, aspect,
                                xfade_dur=0.5)
        print(f"    ✓ Crossfade video: {temp_xfade.name}")

        # 4e. Burn subtitles (offset by 3s intro)
        # We re-generate the subtitle file with +3s start offset
        ass_src = ass_9_16 if aspect == "9_16" else ass_16_9
        ass_offset = OUTPUTS_DIR / f"subtitles_{aspect}_offset.ass"
        _shift_ass_times(ass_src, ass_offset, offset_sec=3.0)

        ass_escaped = str(ass_offset.as_posix()).replace(":", "\\:")
        sub_filter  = f"ass='{ass_escaped}'"

        final_out = OUTPUTS_DIR / f"heritage_{aspect}.mp4"
        _run([
            ffmpeg_bin, "-y",
            "-i", str(temp_xfade),
            "-i", str(mixed_audio),
            "-vf", sub_filter,
            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(final_out)
        ], f"final_burn_{aspect}")
        print(f"    ✓ Final film: {final_out.name}  ({final_out.stat().st_size/1e6:.1f} MB)")

        # Cleanup temp
        if temp_xfade.exists():
            temp_xfade.unlink()

        # 4f. Thumbnail from shot_09 keyframe
        kf09 = PROJECT_ROOT / "outputs" / "keyframes" / f"shot_09_{aspect}.png"
        thumb_out = OUTPUTS_DIR / f"thumbnail_{aspect}.jpg"
        if kf09.exists():
            _make_thumbnail(ffmpeg_bin, kf09, thumb_out, aspect)
            print(f"    ✓ Thumbnail: {thumb_out.name}")

        dur = (time.time() - asp_t0)
        log_run("Stage 6: Assemble", f"master_{aspect}", "FFmpeg-MasterCompiler",
                {"aspect": aspect, "output": str(final_out)},
                latency_ms=dur * 1000, status="COMPILED")

    total = time.time() - t0
    print(f"\n✓ Stage 6 Complete in {total:.1f}s. Films, thumbnails ready in {OUTPUTS_DIR}.")
    return True


def _shift_ass_times(src: Path, dst: Path, offset_sec: float):
    """
    Shift all Dialogue event times in an ASS file by +offset_sec.
    Used to push subtitle timing forward when a 3s intro card precedes the film.
    """
    def shift(ts: str) -> str:
        # ts format: H:MM:SS.cs
        parts = ts.split(":")
        h = int(parts[0])
        m = int(parts[1])
        sc, cs = parts[2].split(".")
        total = h * 3600 + m * 60 + int(sc) + int(cs) / 100 + offset_sec
        hh = int(total // 3600)
        mm = int((total % 3600) // 60)
        ss = int(total % 60)
        cc = int(round((total - int(total)) * 100))
        return f"{hh:01d}:{mm:02d}:{ss:02d}.{cc:02d}"

    lines = src.read_text(encoding="utf-8").splitlines()
    out_lines = []
    for line in lines:
        if line.startswith("Dialogue:"):
            parts = line.split(",", 9)
            # parts[1]=start, parts[2]=end
            parts[1] = shift(parts[1])
            parts[2] = shift(parts[2])
            line = ",".join(parts)
        out_lines.append(line)
    dst.write_text("\n".join(out_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    assemble_film()
