import os
import sys
import time
import subprocess
from pathlib import Path

from pipeline.helpers import PROJECT_ROOT, load_storyboard, get_ffmpeg_path
from pipeline.logger import log_run

OUTPUTS_DIR = PROJECT_ROOT / "outputs"
VIDEO_DIR = OUTPUTS_DIR / "video"
AUDIO_DIR = OUTPUTS_DIR / "audio"

def generate_subtitles_srt(shots, srt_path):
    """Generate timecoded SubRip (.srt) subtitle file with clean phrasing."""
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, shot in enumerate(shots, 1):
            start = shot["start_sec"]
            end = shot["end_sec"]
            
            def fmt_time(sec):
                h = int(sec // 3600)
                m = int((sec % 3600) // 60)
                s = int(sec % 60)
                ms = int(round((sec - int(sec)) * 1000))
                return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
                
            sub_text = shot["narration"]["english_subtitle"]
            # Format into max 2 balanced lines if long
            if len(sub_text) > 48 and " " in sub_text:
                mid = len(sub_text) // 2
                split_idx = sub_text.rfind(" ", 0, mid + 12)
                if split_idx != -1:
                    sub_text = sub_text[:split_idx] + "\n" + sub_text[split_idx+1:]
                    
            f.write(f"{idx}\n")
            f.write(f"{fmt_time(start)} --> {fmt_time(end)}\n")
            f.write(f"{sub_text}\n\n")

def assemble_film():
    """Stage 6: Assemble final film with clean cinema-style subtitles, natural ducking, and master mix."""
    print("--- Stage 6: Master Video & Audio Assembly (Cinema Subtitles & Ducked Score) ---")
    start_time = time.time()
    ffmpeg_bin = get_ffmpeg_path()
    sb = load_storyboard()
    shots = sb.get("shots", [])

    # 1. Generate Subtitle File
    srt_path = OUTPUTS_DIR / "subtitles.srt"
    generate_subtitles_srt(shots, srt_path)
    print(f"  • Subtitles generated: {srt_path}")

    # 2. Concatenate Narration Audio
    concat_list_audio = OUTPUTS_DIR / "concat_audio.txt"
    with open(concat_list_audio, "w", encoding="utf-8") as f:
        for shot in shots:
            s_id = shot["id"]
            wav_file = AUDIO_DIR / f"{s_id}.wav"
            f.write(f"file '{wav_file.as_posix()}'\n")

    full_narration = AUDIO_DIR / "narration_full.wav"
    cmd_cat_audio = [
        ffmpeg_bin, "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list_audio),
        "-c", "copy",
        str(full_narration)
    ]
    subprocess.run(cmd_cat_audio, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  • Full narration stream compiled: {full_narration}")

    # 3. Duck Music Under Narration with Smooth Sidechain Compression & Broadcast Loudnorm
    score_file = AUDIO_DIR / "score_soundtrack.wav"
    mixed_audio = AUDIO_DIR / "master_audio_ducked.wav"
    
    # Sidechain compression filter:
    # Music drops by 10-12dB when narration is active, rises smoothly during pauses
    filter_complex_audio = (
        "[0:a][1:a]sidechaincompress=threshold=0.035:ratio=5.5:attack=200:release=1000[ducked];"
        "[ducked][1:a]amix=inputs=2:weights=0.85 1.35[mixed];"
        "[mixed]loudnorm=I=-14:TP=-1.0:LRA=10[master]"
    )
    cmd_mix_audio = [
        ffmpeg_bin, "-y",
        "-i", str(score_file),
        "-i", str(full_narration),
        "-filter_complex", filter_complex_audio,
        "-map", "[master]",
        "-c:a", "pcm_s16le",
        "-ar", "48000",
        str(mixed_audio)
    ]
    subprocess.run(cmd_mix_audio, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  • Master audio mixed & ducked (-14 LUFS): {mixed_audio}")

    # 4. Assemble for Each Aspect Ratio (9:16 and 16:9)
    for aspect in ["9_16", "16_9"]:
        aspect_start = time.time()
        concat_list_video = OUTPUTS_DIR / f"concat_video_{aspect}.txt"
        with open(concat_list_video, "w", encoding="utf-8") as f:
            for shot in shots:
                s_id = shot["id"]
                clip_file = VIDEO_DIR / f"clip_{s_id}_{aspect}.mp4"
                f.write(f"file '{clip_file.as_posix()}'\n")

        temp_video = OUTPUTS_DIR / f"temp_video_{aspect}.mp4"
        cmd_cat_vid = [
            ffmpeg_bin, "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_list_video),
            "-c", "copy",
            str(temp_video)
        ]
        subprocess.run(cmd_cat_vid, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        final_output = OUTPUTS_DIR / f"heritage_{aspect}.mp4"
        
        # Cinema-style Subtitles: Clean modern white font, soft subtle dark outline,
        # NO UGLY BLACK BOX (BorderStyle=1), positioned at bottom of screen (MarginV=50)
        srt_escaped = str(srt_path.as_posix()).replace(":", r"\:")
        margin_v = 55 if aspect == "9_16" else 38
        font_size = 20 if aspect == "9_16" else 23
        sub_filter = (
            f"subtitles='{srt_escaped}':force_style="
            f"'FontName=Arial,FontSize={font_size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            f"BorderStyle=1,Outline=1.6,Shadow=0.8,MarginV={margin_v},Alignment=2,Bold=1'"
        )
        
        cmd_final = [
            ffmpeg_bin, "-y",
            "-i", str(temp_video),
            "-i", str(mixed_audio),
            "-vf", sub_filter,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "19",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(final_output)
        ]
        res = subprocess.run(cmd_final, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res.returncode != 0:
            print(f"Warning on subtitle filter: {res.stderr.decode('utf-8', errors='ignore')[:300]}")
            cmd_fallback = [
                ffmpeg_bin, "-y",
                "-i", str(temp_video),
                "-i", str(mixed_audio),
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "19",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                str(final_output)
            ]
            subprocess.run(cmd_fallback, check=True)

        if temp_video.exists():
            temp_video.unlink()
            
        dur = (time.time() - aspect_start) * 1000
        log_run("Stage 6: Assemble", f"master_{aspect}", "FFmpeg-MasterCompiler", {"aspect": aspect, "output": str(final_output)}, latency_ms=dur, status="COMPILED")
        print(f"✓ Master export ready: {final_output}")

    total_time = (time.time() - start_time) * 1000
    print(f"✓ Master assembly completed in {total_time/1000:.1f}s.")
    return True

if __name__ == "__main__":
    assemble_film()
