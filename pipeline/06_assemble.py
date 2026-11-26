"""Stage 6: Final FFmpeg assembly (sidechain audio ducking, -14 LUFS loudness, burned subtitles, 9:16 & 16:9 export)."""

import subprocess
import time
from pathlib import Path

from pipeline.config import Settings, load_settings
from pipeline.helpers import ensure_dirs, get_ffmpeg_path, load_storyboard
from pipeline.logger import log_run
from pipeline.subtitles_generator import generate_typewriter_ass


def _run_ffmpeg(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed [{label}]:\n{res.stderr.decode('utf-8', errors='ignore')[-800:]}")


def _make_thumbnail(ffmpeg_bin: str, keyframe: Path, out_path: Path, aspect: str) -> None:
    w, h = (1080, 1920) if aspect == "9_16" else (1920, 1080)
    fs1 = 70 if aspect == "9_16" else 76
    fs2 = 54 if aspect == "9_16" else 60
    fst = 34 if aspect == "9_16" else 38
    y1 = int(h * 0.12)
    y2 = y1 + fs1 + 18
    yt = int(h * 0.88)

    vf = (
        f"scale={w}:{h}:flags=lanczos,"
        "eq=contrast=1.12:brightness=0.01:saturation=1.20,"
        "vignette=angle=0.35,"
        f"drawtext=text='From the Field':fontsize={fs1}:fontcolor=white:borderw=4:bordercolor=black:x=(w-text_w)/2:y={y1},"
        f"drawtext=text='to AI — and Back':fontsize={fs2}:fontcolor=0xFFD700:borderw=4:bordercolor=black:x=(w-text_w)/2:y={y2},"
        f"drawtext=text='EthioCropAI · A Personal Story':fontsize={fst}:fontcolor=0xDDDDDD:borderw=3:bordercolor=black:x=(w-text_w)/2:y={yt}"
    )
    _run_ffmpeg([ffmpeg_bin, "-y", "-i", str(keyframe), "-vf", vf, "-vframes", "1", "-q:v", "2", str(out_path)], f"thumbnail_{aspect}")


def assemble_film(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    ensure_dirs(settings.outputs_dir, settings.audio_dir, settings.video_dir)
    ffmpeg_bin = get_ffmpeg_path()
    storyboard = load_storyboard(settings.storyboard_path)
    shots = storyboard["shots"]

    ass_9_16 = settings.outputs_dir / "subtitles_9_16.ass"
    ass_16_9 = settings.outputs_dir / "subtitles_16_9.ass"
    generate_typewriter_ass(settings.storyboard_path, ass_9_16, settings.audio_dir, "9_16")
    generate_typewriter_ass(settings.storyboard_path, ass_16_9, settings.audio_dir, "16_9")

    concat_audio = settings.outputs_dir / "concat_audio.txt"
    concat_audio.write_text(
        "\n".join(f"file '{(settings.audio_dir / (s['id'] + '.wav')).as_posix()}'" for s in shots) + "\n",
        encoding="utf-8",
    )

    full_narration = settings.audio_dir / "narration_full.wav"
    _run_ffmpeg([ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_audio), "-c", "copy", str(full_narration)], "concat_narration")

    score_file = settings.audio_dir / "score_soundtrack.wav"
    mixed_audio = settings.audio_dir / "master_audio_ducked.wav"
    fc_audio = (
        "[0:a][1:a]sidechaincompress=threshold=0.024:ratio=6.0:attack=160:release=850[ducked];"
        "[ducked][1:a]amix=inputs=2:weights=0.70 1.55[blend];"
        "[blend]loudnorm=I=-14:TP=-1.0:LRA=10[master]"
    )
    _run_ffmpeg(
        [ffmpeg_bin, "-y", "-i", str(score_file), "-i", str(full_narration), "-filter_complex", fc_audio, "-map", "[master]", "-c:a", "pcm_s16le", "-ar", "48000", str(mixed_audio)],
        "sidechain_mix",
    )

    for aspect in ["9_16", "16_9"]:
        t0 = time.time()
        concat_vid = settings.outputs_dir / f"concat_video_{aspect}.txt"
        concat_vid.write_text(
            "\n".join(f"file '{(settings.video_dir / ('clip_' + s['id'] + '_' + aspect + '.mp4')).as_posix()}'" for s in shots) + "\n",
            encoding="utf-8",
        )

        temp_vid = settings.outputs_dir / f"temp_video_{aspect}.mp4"
        clip_paths = [settings.video_dir / f"clip_{s['id']}_{aspect}.mp4" for s in shots]
        xfade_dur = 0.36
        if len(clip_paths) > 1:
            fc_parts = [f"[{idx}:v]settb=AVTB,fps=24[v{idx}]" for idx in range(len(clip_paths))]
            prev_label = "v0"
            cum_dur = 0.0
            for idx in range(len(clip_paths) - 1):
                cum_dur += float(shots[idx]["duration_sec"])
                offset = max(0.0, round(cum_dur - (xfade_dur / 2.0), 3))
                out_label = f"xf{idx}" if idx < len(clip_paths) - 2 else "vout"
                fc_parts.append(
                    f"[{prev_label}][v{idx+1}]xfade=transition=fade:duration={xfade_dur}:offset={offset:.3f}[{out_label}]"
                )
                prev_label = out_label
            cmd_vid = [ffmpeg_bin, "-y"]
            for cp in clip_paths:
                cmd_vid += ["-i", str(cp)]
            cmd_vid += [
                "-filter_complex", ";".join(fc_parts),
                "-map", "[vout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "15",
                str(temp_vid),
            ]
            _run_ffmpeg(cmd_vid, f"xfade_video_{aspect}")
        else:
            _run_ffmpeg(
                [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_vid), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "15", str(temp_vid)],
                f"concat_video_{aspect}",
            )

        ass_target = ass_9_16 if aspect == "9_16" else ass_16_9
        ass_esc = str(ass_target.as_posix()).replace(":", "\\:")
        final_out = settings.outputs_dir / f"heritage_{aspect}.mp4"

        try:
            _run_ffmpeg(
                [ffmpeg_bin, "-y", "-i", str(temp_vid), "-i", str(mixed_audio), "-vf", f"ass='{ass_esc}'", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final_out)],
                f"final_mux_{aspect}",
            )
        finally:
            temp_vid.unlink(missing_ok=True)

        kf09 = settings.keyframes_dir / aspect / "shot_09.png"
        if kf09.exists():
            _make_thumbnail(ffmpeg_bin, kf09, settings.outputs_dir / f"thumbnail_{aspect}.jpg", aspect)

        log_run("Stage 6: Assemble", f"master_{aspect}", "ffmpeg", {"aspect": aspect, "output": final_out.name}, latency_ms=(time.time() - t0) * 1000, status="COMPILED")

    print("Stage 6 complete: master films exported to outputs/.")
    return True


if __name__ == "__main__":
    assemble_film()
