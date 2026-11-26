"""Interactive Gradio showcase and studio control panel for The Heritage Short."""

import json
import os
import subprocess
import sys
from pathlib import Path

import gradio as gr

from pipeline.config import load_settings
from pipeline.validator import validate_storyboard

PROJECT_ROOT = Path(__file__).resolve().parent


def _read_storyboard() -> dict:
    settings = load_settings()
    return json.loads(settings.storyboard_path.read_text(encoding="utf-8"))


def _shot_choices() -> list[str]:
    sb = _read_storyboard()
    return [f"{s['id']} — {s['chapter']}" for s in sb.get("shots", [])]


def _chapter_choices() -> list[str]:
    sb = _read_storyboard()
    seen = []
    for s in sb.get("shots", []):
        if s["chapter"] not in seen:
            seen.append(s["chapter"])
    return ["All Chapters"] + seen


def _shot_id_from_label(label: str) -> str:
    return label.split(" — ", 1)[0].strip() if label else "shot_01"


def _count_wan_clips(s, shots: list[dict]) -> int:
    return sum(
        1
        for x in shots
        if any(
            (s.wan2_video_dir / name).exists()
            for name in (
                f"{x['id']}_9_16.mp4",
                f"clip_{x['id']}_9_16.mp4",
                f"{x['id']}.mp4",
                f"clip_{x['id']}.mp4",
            )
        )
    )


def get_status_cards_html() -> str:
    s = load_settings()
    sb = _read_storyboard()
    shots = sb.get("shots", [])
    total = len(shots)
    total_dur = sum(float(x["duration_sec"]) for x in shots)

    narration_ready = sum(1 for x in shots if (s.audio_dir / f"{x['id']}.wav").exists())
    keyframes_ready = sum(
        1 for x in shots
        if (s.keyframes_dir / "9_16" / f"{x['id']}.png").exists()
        and (s.keyframes_dir / "16_9" / f"{x['id']}.png").exists()
    )
    wan_ready = _count_wan_clips(s, shots)
    score_ready = s.acestep_audio_path.exists()
    m_9_16 = (s.outputs_dir / "heritage_9_16.mp4").exists()
    m_16_9 = (s.outputs_dir / "heritage_16_9.mp4").exists()

    def card(label: str, value: str, sub: str, ok: bool) -> str:
        dot = "#10b981" if ok else "#f59e0b"
        return (
            f"<div class='kpi-card'>"
            f"<div class='kpi-top'><span class='kpi-dot' style='background:{dot};'></span>{label}</div>"
            f"<div class='kpi-val'>{value}</div>"
            f"<div class='kpi-sub'>{sub}</div>"
            f"</div>"
        )

    return (
        "<div class='kpi-grid'>"
        + card("Gemini API", "Connected" if s.has_gemini else "Missing Key", f"{s.gemini_text_model} · {s.gemini_tts_model}", s.has_gemini)
        + card("Narration & Keyframes", f"{narration_ready}/{total} Stems · {keyframes_ready}/{total} KFs", f"Timeline: {total_dur:.1f}s ({total} shots)", narration_ready == total and keyframes_ready == total)
        + card("Kaggle GPU Assets", f"{wan_ready}/{total} Wan 2.2 · {'Score OK' if score_ready else 'No Score'}", "Wan 2.2 TI2V-5B & ACE-Step 1.5", wan_ready == total and score_ready)
        + card("Master Exports", "9:16 & 16:9 Ready" if (m_9_16 and m_16_9) else "Awaiting Assembly", "H.264 · AAC · -14 LUFS · ASS Subtitles", m_9_16 and m_16_9)
        + "</div>"
    )


def load_storyboard_rows(chapter_filter: str = "All Chapters") -> list[list]:
    sb = _read_storyboard()
    rows = []
    for s in sb.get("shots", []):
        if chapter_filter != "All Chapters" and s["chapter"] != chapter_filter:
            continue
        rows.append([
            s["id"],
            s["chapter"],
            f"{s['start_sec']:.1f}s - {s['end_sec']:.1f}s ({s['duration_sec']:.1f}s)",
            s["narration"]["amharic"],
            s["narration"]["english_subtitle"],
            s.get("reasoning", ""),
        ])
    return rows


def load_runs_data(stage_filter: str = "All", status_filter: str = "All") -> tuple[str, list[list]]:
    s = load_settings()
    if not s.runs_log_path.exists():
        return "<div class='telemetry-bar'>No logged runs yet.</div>", []

    all_entries = [json.loads(line) for line in s.runs_log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    total_calls = len(all_entries)
    cache_hits = sum(1 for e in all_entries if e.get("cached"))
    avg_lat = (sum(float(e.get("latency_ms", 0)) for e in all_entries) / total_calls) if total_calls else 0.0
    summary = (
        f"<div class='telemetry-bar'>"
        f"<span><strong>Total Calls:</strong> {total_calls}</span>"
        f"<span><strong>Cache Hits:</strong> {cache_hits}</span>"
        f"<span><strong>Avg Latency:</strong> {avg_lat:.1f} ms</span>"
        f"</div>"
    )

    rows = []
    for entry in reversed(all_entries):
        stage = entry.get("stage", "")
        status = entry.get("status", "")
        if stage_filter != "All" and stage_filter not in stage:
            continue
        if status_filter != "All" and status != status_filter:
            continue
        rows.append([
            entry.get("timestamp", "")[:19].replace("T", " "),
            stage,
            entry.get("shot_id", ""),
            entry.get("model", ""),
            f"{entry.get('latency_ms', 0):.1f} ms",
            "Yes" if entry.get("cached") else "No",
            status,
        ])
    return summary, rows[:80]


def inspect_shot(shot_label: str):
    s = load_settings()
    shot_id = _shot_id_from_label(shot_label)
    sb = _read_storyboard()
    shot = next((x for x in sb.get("shots", []) if x["id"] == shot_id), sb["shots"][0])

    kf_9_16 = s.keyframes_dir / "9_16" / f"{shot_id}.png"
    kf_16_9 = s.keyframes_dir / "16_9" / f"{shot_id}.png"
    raw_asset = s.project_root / shot["source_asset"]
    img_9_16 = str(kf_9_16 if kf_9_16.exists() else raw_asset)
    img_16_9 = str(kf_16_9 if kf_16_9.exists() else raw_asset)

    audio_path = s.audio_dir / f"{shot_id}.wav"
    clip_path = s.video_dir / f"clip_{shot_id}_9_16.mp4"

    meta = (
        f"<div class='shot-meta-card'>"
        f"<div class='shot-badge'>{shot['id'].upper()} · {shot['chapter']} · {shot['start_sec']:.1f}s–{shot['end_sec']:.1f}s ({shot['duration_sec']:.1f}s)</div>"
        f"<p><strong>Source Asset:</strong> <code>{shot['source_asset']}</code></p>"
        f"<p><strong>Camera / Motion:</strong> {shot.get('camera_motion', '')}</p>"
        f"<p><strong>Narrative Purpose:</strong> {shot.get('reasoning', '')}</p>"
        f"</div>"
    )

    return (
        meta,
        img_9_16,
        img_16_9,
        str(audio_path) if audio_path.exists() else None,
        str(clip_path) if clip_path.exists() else None,
        shot["narration"]["amharic"],
        shot["narration"]["english_subtitle"],
    )


def step_shot(shot_label: str, delta: int) -> str:
    choices = _shot_choices()
    idx = choices.index(shot_label) if shot_label in choices else 0
    new_idx = (idx + delta) % len(choices)
    return choices[new_idx]


def save_shot_text(shot_label: str, amharic_text: str, english_text: str, chapter_filter: str):
    s = load_settings()
    shot_id = _shot_id_from_label(shot_label)
    sb = _read_storyboard()

    for shot in sb["shots"]:
        if shot["id"] == shot_id:
            shot["narration"]["amharic"] = amharic_text.strip()
            shot["narration"]["english_subtitle"] = english_text.strip()
            break

    s.storyboard_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    validate_storyboard(s)
    return f"Saved `{shot_id}` and validated `storyboard.json`.", load_storyboard_rows(chapter_filter)


def _run_module(args: list[str]) -> str:
    res = subprocess.run(
        [sys.executable] + args,
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return res.stdout.strip() or f"Exited with code {res.returncode}"


def regenerate_narration_from_shot(shot_label: str, amharic_text: str, english_text: str, chapter_filter: str, stage_filter: str, status_filter: str):
    msg, sb_rows = save_shot_text(shot_label, amharic_text, english_text, chapter_filter)
    out = _run_module(["-m", "pipeline.02_narration"])
    s = load_settings()
    shot_id = _shot_id_from_label(shot_label)
    audio_path = s.audio_dir / f"{shot_id}.wav"
    tel_html, runs_rows = load_runs_data(stage_filter, status_filter)
    return (
        f"{msg}\n\n{out}",
        str(audio_path) if audio_path.exists() else None,
        sb_rows,
        get_status_cards_html(),
        tel_html,
        runs_rows,
    )


def run_stage_action(action: str, stage_filter: str, status_filter: str):
    cmd_map = {
        "Validate Storyboard (Stage 0)": ["-m", "pipeline.validator"],
        "Smoke Test Gemini API": ["-m", "pipeline.providers.gemini", "--smoke"],
        "Run Script & Translation (Stage 1)": ["-m", "pipeline.01_script_storyboard"],
        "Run Narration (Stage 2)": ["-m", "pipeline.02_narration"],
        "Run Keyframes (Stage 3)": ["-m", "pipeline.03_keyframes"],
        "Run Full Pipeline": ["-m", "pipeline.run"],
    }
    output = _run_module(cmd_map[action])
    tel_html, runs_rows = load_runs_data(stage_filter, status_filter)
    return output, get_status_cards_html(), tel_html, runs_rows


def refresh_all(stage_filter: str, status_filter: str):
    s = load_settings()
    v_9_16 = s.outputs_dir / "heritage_9_16.mp4"
    v_16_9 = s.outputs_dir / "heritage_16_9.mp4"
    t_9_16 = s.outputs_dir / "thumbnail_9_16.jpg"
    t_16_9 = s.outputs_dir / "thumbnail_16_9.jpg"
    a_nar = s.audio_dir / "narration_full.wav"
    a_scr = s.audio_dir / "score_soundtrack.wav"
    a_mix = s.audio_dir / "master_audio_ducked.wav"
    tel_html, runs_rows = load_runs_data(stage_filter, status_filter)

    return (
        get_status_cards_html(),
        str(v_9_16) if v_9_16.exists() else None,
        str(v_16_9) if v_16_9.exists() else None,
        str(t_9_16) if t_9_16.exists() else None,
        str(t_16_9) if t_16_9.exists() else None,
        str(a_nar) if a_nar.exists() else None,
        str(a_scr) if a_scr.exists() else None,
        str(a_mix) if a_mix.exists() else None,
        tel_html,
        runs_rows,
    )


def toggle_screening_layout(mode: str):
    if mode == "Vertical 9:16 Focus":
        return gr.update(visible=True), gr.update(visible=False)
    if mode == "Horizontal 16:9 Focus":
        return gr.update(visible=False), gr.update(visible=True)
    return gr.update(visible=True), gr.update(visible=True)


CUSTOM_CSS = """
.hero-banner {
    background: linear-gradient(135deg, rgba(6, 78, 59, 0.92) 0%, rgba(15, 23, 42, 0.96) 100%);
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 14px;
    padding: 24px 28px;
    color: #f8fafc;
    margin-bottom: 12px;
}
.hero-banner h1 {
    margin: 0 0 6px 0;
    font-size: 1.85rem;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: -0.02em;
}
.hero-sub {
    color: #a7f3d0;
    font-size: 1.05rem;
    margin-bottom: 12px;
}
.hero-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
}
.hero-pill {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.16);
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.82rem;
    color: #e2e8f0;
}
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin: 8px 0 14px 0;
}
@media (max-width: 900px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.kpi-card {
    background: rgba(15, 23, 42, 0.04);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px;
    padding: 12px 14px;
}
.kpi-top {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 0.80rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    opacity: 0.78;
    font-weight: 600;
}
.kpi-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
}
.kpi-val {
    font-size: 1.05rem;
    font-weight: 700;
    margin-top: 4px;
}
.kpi-sub {
    font-size: 0.78rem;
    opacity: 0.72;
    margin-top: 2px;
}
.shot-meta-card {
    border: 1px solid rgba(16, 185, 129, 0.28);
    background: rgba(16, 185, 129, 0.05);
    border-radius: 10px;
    padding: 12px 16px;
}
.shot-badge {
    font-weight: 700;
    font-size: 0.92rem;
    color: #059669;
    margin-bottom: 6px;
}
.telemetry-bar {
    display: flex;
    gap: 24px;
    padding: 10px 14px;
    border-radius: 8px;
    background: rgba(148, 163, 184, 0.10);
    font-size: 0.88rem;
    margin: 6px 0;
}
.studio-footer {
    text-align: center;
    padding: 18px 0 6px;
    margin-top: 14px;
    border-top: 1px solid rgba(148, 163, 184, 0.22);
    font-size: 0.9rem;
    opacity: 0.82;
}
"""


def build_app() -> gr.Blocks:
    s = load_settings()
    choices = _shot_choices()
    chapters = _chapter_choices()
    init_tel, init_runs = load_runs_data("All", "All")

    with gr.Blocks(title="The Heritage Short | Studio") as demo:
        gr.HTML(
            """
            <div class="hero-banner">
              <h1>From the Field to AI, and Back to the Field</h1>
              <div class="hero-sub">ከእርሻ ወደ AI፤ ከAI ወደ እርሻ · «ኋላ ከሌለ የለም የፊቱ»</div>
              <div>An 81.2-second autobiographical documentary connecting Ethiopian agricultural roots, computer science, and EthioCropAI.</div>
              <div class="hero-pills">
                <span class="hero-pill">Gemini 3.8 Flash / TTS</span>
                <span class="hero-pill">FLUX / Uncropped Framing</span>
                <span class="hero-pill">Wan 2.2 TI2V-5B</span>
                <span class="hero-pill">ACE-Step 1.5</span>
                <span class="hero-pill">FFmpeg · -14 LUFS</span>
              </div>
            </div>
            """
        )

        with gr.Row():
            status_html = gr.HTML(get_status_cards_html())
        with gr.Row():
            refresh_btn = gr.Button("Refresh Studio Status", variant="secondary", size="sm")

        with gr.Tabs():
            with gr.Tab("Film Screening"):
                view_mode = gr.Radio(
                    choices=["Side-by-Side", "Vertical 9:16 Focus", "Horizontal 16:9 Focus"],
                    value="Side-by-Side",
                    label="Screening Layout",
                )
                with gr.Row():
                    with gr.Column(scale=1, visible=True) as col_9_16:
                        gr.Markdown("### Vertical Master (9:16)")
                        vid_9_16 = gr.Video(
                            value=str(s.outputs_dir / "heritage_9_16.mp4") if (s.outputs_dir / "heritage_9_16.mp4").exists() else None,
                            label="heritage_9_16.mp4",
                        )
                        thumb_9_16 = gr.Image(
                            value=str(s.outputs_dir / "thumbnail_9_16.jpg") if (s.outputs_dir / "thumbnail_9_16.jpg").exists() else None,
                            label="9:16 Thumbnail",
                            height=220,
                        )
                    with gr.Column(scale=2, visible=True) as col_16_9:
                        gr.Markdown("### Horizontal Master (16:9)")
                        vid_16_9 = gr.Video(
                            value=str(s.outputs_dir / "heritage_16_9.mp4") if (s.outputs_dir / "heritage_16_9.mp4").exists() else None,
                            label="heritage_16_9.mp4",
                        )
                        thumb_16_9 = gr.Image(
                            value=str(s.outputs_dir / "thumbnail_16_9.jpg") if (s.outputs_dir / "thumbnail_16_9.jpg").exists() else None,
                            label="16:9 Thumbnail",
                            height=220,
                        )
                view_mode.change(fn=toggle_screening_layout, inputs=[view_mode], outputs=[col_9_16, col_16_9])

            with gr.Tab("Shot Studio & Live Editor"):
                with gr.Row():
                    prev_btn = gr.Button("Previous Shot", variant="secondary", scale=0)
                    shot_dropdown = gr.Dropdown(choices=choices, value=choices[0], label="Active Shot", scale=3)
                    next_btn = gr.Button("Next Shot", variant="secondary", scale=0)

                shot_meta = gr.HTML()

                with gr.Row():
                    shot_kf_9_16 = gr.Image(label="9:16 Keyframe", height=320)
                    shot_kf_16_9 = gr.Image(label="16:9 Keyframe", height=320)
                    shot_clip = gr.Video(label="Moving Clip (9:16)", height=320)

                shot_audio = gr.Audio(label="Amharic Narration Stem (Gemini 3.8 Flash TTS)")

                with gr.Row():
                    amharic_box = gr.Textbox(label="Amharic Narration", lines=2)
                    english_box = gr.Textbox(label="English Subtitle", lines=2)

                with gr.Row():
                    save_shot_btn = gr.Button("Save Edit to storyboard.json", variant="secondary")
                    regen_tts_btn = gr.Button("Save & Regenerate Narration", variant="primary")
                save_status = gr.Textbox(label="Shot Action Output", lines=3, interactive=False)

                prev_btn.click(fn=lambda lbl: step_shot(lbl, -1), inputs=[shot_dropdown], outputs=[shot_dropdown])
                next_btn.click(fn=lambda lbl: step_shot(lbl, 1), inputs=[shot_dropdown], outputs=[shot_dropdown])
                shot_dropdown.change(
                    fn=inspect_shot,
                    inputs=[shot_dropdown],
                    outputs=[shot_meta, shot_kf_9_16, shot_kf_16_9, shot_audio, shot_clip, amharic_box, english_box],
                )
                demo.load(
                    fn=inspect_shot,
                    inputs=[shot_dropdown],
                    outputs=[shot_meta, shot_kf_9_16, shot_kf_16_9, shot_audio, shot_clip, amharic_box, english_box],
                )

            with gr.Tab("Storyboard Explorer"):
                chapter_filter = gr.Dropdown(choices=chapters, value="All Chapters", label="Filter by Chapter")
                sb_table = gr.Dataframe(
                    headers=["Shot", "Chapter", "Timing", "Amharic Narration", "English Subtitle", "Reasoning"],
                    value=load_storyboard_rows("All Chapters"),
                    wrap=True,
                )
                chapter_filter.change(fn=load_storyboard_rows, inputs=[chapter_filter], outputs=[sb_table])

            with gr.Tab("Audio Stems"):
                with gr.Row():
                    aud_narration = gr.Audio(
                        value=str(s.audio_dir / "narration_full.wav") if (s.audio_dir / "narration_full.wav").exists() else None,
                        label="Full Narration (Amharic)",
                    )
                    aud_score = gr.Audio(
                        value=str(s.audio_dir / "score_soundtrack.wav") if (s.audio_dir / "score_soundtrack.wav").exists() else None,
                        label="ACE-Step 1.5 Score",
                    )
                    aud_master = gr.Audio(
                        value=str(s.audio_dir / "master_audio_ducked.wav") if (s.audio_dir / "master_audio_ducked.wav").exists() else None,
                        label="Sidechain-Ducked Master (-14 LUFS)",
                    )

            with gr.Tab("Pipeline Console & Telemetry"):
                with gr.Row():
                    action_select = gr.Dropdown(
                        choices=[
                            "Validate Storyboard (Stage 0)",
                            "Smoke Test Gemini API",
                            "Run Script & Translation (Stage 1)",
                            "Run Narration (Stage 2)",
                            "Run Keyframes (Stage 3)",
                            "Run Full Pipeline",
                        ],
                        value="Validate Storyboard (Stage 0)",
                        label="Pipeline Stage / Command",
                    )
                    run_btn = gr.Button("Execute", variant="primary", scale=0)

                cli_output = gr.Code(label="Execution Output", language="shell")

                with gr.Row():
                    stage_filter = gr.Dropdown(
                        choices=["All", "Stage 0", "Stage 1", "Stage 2", "Stage 3", "Stage 4", "Stage 5", "Stage 6"],
                        value="All",
                        label="Filter by Stage",
                    )
                    status_filter = gr.Dropdown(
                        choices=["All", "VALID", "SUCCESS", "GENERATED", "RENDERED", "MASTERED", "COMPILED", "CACHE_HIT", "FAILED"],
                        value="All",
                        label="Filter by Status",
                    )

                telemetry_html = gr.HTML(init_tel)
                runs_table = gr.Dataframe(
                    headers=["Timestamp", "Stage", "Shot", "Model", "Latency", "Cached", "Status"],
                    value=init_runs,
                    wrap=True,
                )

                stage_filter.change(fn=load_runs_data, inputs=[stage_filter, status_filter], outputs=[telemetry_html, runs_table])
                status_filter.change(fn=load_runs_data, inputs=[stage_filter, status_filter], outputs=[telemetry_html, runs_table])
                run_btn.click(
                    fn=run_stage_action,
                    inputs=[action_select, stage_filter, status_filter],
                    outputs=[cli_output, status_html, telemetry_html, runs_table],
                )

        save_shot_btn.click(
            fn=save_shot_text,
            inputs=[shot_dropdown, amharic_box, english_box, chapter_filter],
            outputs=[save_status, sb_table],
        )
        regen_tts_btn.click(
            fn=regenerate_narration_from_shot,
            inputs=[shot_dropdown, amharic_box, english_box, chapter_filter, stage_filter, status_filter],
            outputs=[save_status, shot_audio, sb_table, status_html, telemetry_html, runs_table],
        )
        refresh_btn.click(
            fn=refresh_all,
            inputs=[stage_filter, status_filter],
            outputs=[status_html, vid_9_16, vid_16_9, thumb_9_16, thumb_16_9, aud_narration, aud_score, aud_master, telemetry_html, runs_table],
        )

        gr.HTML("<div class='studio-footer'>Made by <strong>Haile Tassew</strong></div>")

    return demo


if __name__ == "__main__":
    s = load_settings()
    app = build_app()
    theme = gr.themes.Soft(primary_hue="emerald", secondary_hue="slate")
    is_hf_space = bool(os.getenv("SPACE_ID"))
    app.launch(theme=theme, css=CUSTOM_CSS, share=(s.gradio_share and not is_hf_space))
