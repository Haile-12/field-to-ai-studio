"""Interactive Gradio showcase and studio control panel for The Heritage Short."""

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import gradio as gr

try:
    _gpu_decorator = importlib.import_module("spaces").GPU
except ImportError:
    def _gpu_decorator(fn):
        return fn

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


def _filmstrip_items() -> list[tuple[str, str]]:
    s = load_settings()
    sb = _read_storyboard()
    items = []
    for idx, shot in enumerate(sb.get("shots", []), start=1):
        sid = shot["id"]
        kf = s.keyframes_dir / "16_9" / f"{sid}.png"
        src = s.project_root / shot["source_asset"]
        img = str(kf if kf.exists() else src)
        items.append((img, f"{idx:02d} · {shot['chapter'].split(':', 1)[-1].strip()}"))
    return items


def _companion_card_and_audio(shot_idx: int):
    s = load_settings()
    sb = _read_storyboard()
    shots = sb.get("shots", [])
    idx = max(0, min(shot_idx, len(shots) - 1))
    shot = shots[idx]
    sid = shot["id"]
    audio_path = s.audio_dir / f"{sid}.wav"

    card = (
        "<div class='companion-card'>"
        "<div class='companion-top'>"
        f"<span class='scene-pill'>SCENE {idx + 1:02d} / {len(shots):02d}</span>"
        f"<span class='scene-time'>{shot['start_sec']:.1f}s – {shot['end_sec']:.1f}s · {shot['duration_sec']:.1f}s</span>"
        "</div>"
        f"<div class='scene-chapter'>{shot['chapter']}</div>"
        "<div class='scene-label'>AMHARIC NARRATION</div>"
        f"<div class='scene-amharic'>{shot['narration']['amharic']}</div>"
        "<div class='scene-label'>ENGLISH SUBTITLE</div>"
        f"<div class='scene-english'>{shot['narration']['english_subtitle']}</div>"
        "<div class='scene-label'>DIRECTOR'S NOTE</div>"
        f"<div class='scene-note'>{shot.get('reasoning', '')}</div>"
        "</div>"
    )
    return card, (str(audio_path) if audio_path.exists() else None), idx


def _chapter_gallery_html(chapter_filter: str = "All Chapters") -> str:
    sb = _read_storyboard()
    cards = []
    for idx, shot in enumerate(sb.get("shots", []), start=1):
        if chapter_filter != "All Chapters" and shot["chapter"] != chapter_filter:
            continue
        cards.append(
            "<div class='story-card'>"
            f"<div class='story-head'><span class='scene-pill'>SCENE {idx:02d}</span>"
            f"<span class='scene-time'>{shot['duration_sec']:.1f}s</span></div>"
            f"<div class='story-chap'>{shot['chapter']}</div>"
            f"<div class='story-am'>{shot['narration']['amharic']}</div>"
            f"<div class='story-en'>{shot['narration']['english_subtitle']}</div>"
            "</div>"
        )
    return "<div class='story-grid'>" + "".join(cards) + "</div>"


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


@_gpu_decorator
def run_stage_action(action: str, stage_filter: str, status_filter: str):
    s = load_settings()
    if os.getenv("SPACE_ID") and not s.has_gemini and action != "Validate Storyboard (Stage 0)":
        tel_html, runs_rows = load_runs_data(stage_filter, status_filter)
        return (
            "Public Showcase Mode: GEMINI_API_KEY is not configured in Space Secrets. "
            "Screening, Storyboard, Audio Stems, and Telemetry are all live for viewing.",
            get_status_cards_html(),
            tel_html,
            runs_rows,
        )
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
body, .gradio-container {
    background: radial-gradient(circle at 12% 85%, rgba(167, 243, 208, 0.28), transparent 44%),
                radial-gradient(circle at 88% 15%, rgba(191, 219, 254, 0.34), transparent 46%),
                #ffffff !important;
    max-width: 1120px !important;
    margin: 0 auto !important;
    color: #0f172a !important;
}
.gradio-container .block,
.gradio-container .form,
.gradio-container .panel,
.gradio-container fieldset {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
}
.top-nav-pill {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(12px);
    border: none;
    border-radius: 999px;
    padding: 10px 18px 10px 24px;
    margin: 10px auto 22px auto;
    max-width: 820px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.05);
}
.brand-mark {
    font-size: 1.08rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #2563eb 0%, #f59e0b 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.nav-right {
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 0.85rem;
    font-weight: 600;
    color: #64748b;
}
.nav-cta {
    background: linear-gradient(90deg, #2563eb 0%, #10b981 100%);
    color: #ffffff !important;
    padding: 6px 15px;
    border-radius: 999px;
    font-size: 0.80rem;
    font-weight: 700;
}
.hero-compact {
    text-align: center;
    padding: 4px 12px 18px 12px;
}
.hero-eyebrow {
    display: inline-block;
    background: #fef3c7;
    color: #92400e;
    border: none;
    border-radius: 999px;
    padding: 5px 14px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 12px;
}
.hero-compact h1 {
    margin: 0 auto 8px auto;
    font-size: 2.45rem;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.035em;
    line-height: 1.12;
}
.hero-accent {
    background: linear-gradient(90deg, #f97316 0%, #eab308 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-sub {
    color: #475569;
    font-size: 0.98rem;
    font-weight: 600;
}
.format-bar {
    max-width: 460px !important;
    margin: 0 auto 16px auto !important;
    gap: 10px !important;
}
.cinema-stage {
    background: rgba(255, 255, 255, 0.90) !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 18px !important;
    box-shadow: 0 18px 50px rgba(15, 23, 42, 0.06) !important;
}
.companion-panel {
    background: rgba(255, 255, 255, 0.90) !important;
    border: none !important;
    border-radius: 24px !important;
    padding: 20px !important;
    box-shadow: 0 14px 40px rgba(15, 23, 42, 0.05) !important;
}
.companion-card {
    padding: 2px 2px 10px 2px;
}
.companion-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
}
.scene-pill {
    background: #fff7ed;
    color: #ea580c;
    border: none;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.06em;
}
.scene-time {
    font-size: 0.80rem;
    color: #94a3b8;
    font-weight: 600;
}
.scene-chapter {
    font-size: 1.08rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 14px;
}
.scene-label {
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #94a3b8;
    margin: 12px 0 4px 0;
}
.scene-amharic {
    font-size: 1.06rem;
    line-height: 1.6;
    color: #0f172a;
    font-weight: 600;
}
.scene-english {
    font-size: 0.94rem;
    line-height: 1.55;
    color: #475569;
}
.scene-note {
    font-size: 0.86rem;
    line-height: 1.5;
    color: #64748b;
    background: #f8fafc;
    border-radius: 12px;
    padding: 10px 14px;
    border: none;
}
.story-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    margin-top: 12px;
}
@media (max-width: 900px) {
    .story-grid { grid-template-columns: 1fr; }
    .hero-compact h1 { font-size: 1.85rem; }
}
.story-card {
    background: rgba(255, 255, 255, 0.90);
    border: none;
    border-radius: 18px;
    padding: 18px 20px;
    box-shadow: 0 8px 28px rgba(15, 23, 42, 0.04);
}
.story-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
}
.story-chap {
    font-weight: 700;
    color: #0f172a;
    font-size: 0.96rem;
    margin-bottom: 8px;
}
.story-am {
    font-size: 0.95rem;
    color: #1e293b;
    line-height: 1.55;
    margin-bottom: 6px;
}
.story-en {
    font-size: 0.88rem;
    color: #64748b;
    line-height: 1.5;
}
button.primary {
    background: linear-gradient(90deg, #f97316 0%, #eab308 100%) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    border-radius: 999px !important;
    padding: 9px 18px !important;
    box-shadow: 0 6px 18px rgba(249, 115, 22, 0.22) !important;
}
button.secondary {
    background: rgba(255, 255, 255, 0.92) !important;
    border: none !important;
    color: #0f172a !important;
    font-weight: 600 !important;
    border-radius: 999px !important;
    padding: 9px 16px !important;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05) !important;
}
.tab-nav {
    border-bottom: none !important;
    justify-content: center !important;
    gap: 10px !important;
    margin-bottom: 16px !important;
}
.tab-nav button {
    border-radius: 999px !important;
    padding: 8px 22px !important;
    font-weight: 600 !important;
    border: none !important;
    background: rgba(255, 255, 255, 0.85) !important;
    color: #475569 !important;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04) !important;
}
.tab-nav button.selected {
    background: #0f172a !important;
    color: #ffffff !important;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.16) !important;
}
.studio-footer {
    text-align: center;
    padding: 24px 0 8px;
    margin-top: 20px;
    border-top: none;
    font-size: 0.88rem;
    color: #94a3b8;
}
"""


def _set_format(fmt: str):
    if fmt == "9:16":
        return gr.update(visible=True), gr.update(visible=False)
    if fmt == "both":
        return gr.update(visible=True), gr.update(visible=True)
    return gr.update(visible=False), gr.update(visible=True)


def build_app() -> gr.Blocks:
    s = load_settings()
    sb_dur = _read_storyboard().get("target_duration_seconds", 84.0)
    chapters = _chapter_choices()
    init_card, init_audio, _ = _companion_card_and_audio(0)

    with gr.Blocks(title="The Heritage Short | Haile Tassew") as demo:
        gr.HTML(
            f"""
            <div class="top-nav-pill">
              <span class="brand-mark">HeritageShort</span>
              <div class="nav-right">
                <span>Amharic + English</span>
                <span>{sb_dur}s · 9:16 &amp; 16:9</span>
                <span class="nav-cta">EthioCropAI</span>
              </div>
            </div>
            <div class="hero-compact">
              <div class="hero-eyebrow">✦ Autobiographical AI Documentary</div>
              <h1>From the Field to <span class="hero-accent">AI, and Back.</span></h1>
              <div class="hero-sub">ከእርሻ ወደ AI፤ ከAI ወደ እርሻ · «ኋላ ከሌለ የለም የፊቱ»</div>
            </div>
            """
        )

        shot_idx_state = gr.State(0)

        with gr.Tabs() as main_tabs:
            with gr.Tab("Screening Room", id="watch"):
                with gr.Row(elem_classes=["format-bar"]):
                    btn_16_9 = gr.Button("Widescreen 16:9", variant="primary", size="sm")
                    btn_9_16 = gr.Button("Vertical 9:16", variant="secondary", size="sm")
                    btn_both = gr.Button("Compare Both", variant="secondary", size="sm")

                with gr.Row(equal_height=False):
                    # Left Companion Panel (original asymmetric layout)
                    with gr.Column(scale=5, elem_classes=["companion-panel"]):
                        companion_html = gr.HTML(init_card)
                        companion_audio = gr.Audio(value=init_audio, label="Scene Narration (Amharic)")
                        with gr.Row():
                            prev_scene_btn = gr.Button("← Prev Scene", variant="secondary", size="sm")
                            next_scene_btn = gr.Button("Next Scene →", variant="primary", size="sm")

                    # Right Cinema Stage + 10-Shot Filmstrip
                    with gr.Column(scale=8, elem_classes=["cinema-stage"]):
                        with gr.Row():
                            with gr.Column(scale=1, visible=False) as col_9_16:
                                gr.Video(
                                    value=str(s.outputs_dir / "heritage_9_16.mp4") if (s.outputs_dir / "heritage_9_16.mp4").exists() else None,
                                    label="Vertical Master (9:16)",
                                    height=480,
                                )
                            with gr.Column(scale=2, visible=True) as col_16_9:
                                gr.Video(
                                    value=str(s.outputs_dir / "heritage_16_9.mp4") if (s.outputs_dir / "heritage_16_9.mp4").exists() else None,
                                    label="Widescreen Master (16:9)",
                                    height=480,
                                )
                        filmstrip = gr.Gallery(
                            value=_filmstrip_items(),
                            label="10-Shot Interactive Filmstrip (Click any scene)",
                            columns=5,
                            rows=2,
                            height=180,
                            allow_preview=False,
                            object_fit="cover",
                        )

                btn_16_9.click(fn=lambda: _set_format("16:9"), outputs=[col_9_16, col_16_9])
                btn_9_16.click(fn=lambda: _set_format("9:16"), outputs=[col_9_16, col_16_9])
                btn_both.click(fn=lambda: _set_format("both"), outputs=[col_9_16, col_16_9])

                def _on_strip(evt: gr.SelectData):
                    return _companion_card_and_audio(int(evt.index))

                filmstrip.select(fn=_on_strip, outputs=[companion_html, companion_audio, shot_idx_state])
                prev_scene_btn.click(
                    fn=lambda idx: _companion_card_and_audio((idx - 1) % 10),
                    inputs=[shot_idx_state],
                    outputs=[companion_html, companion_audio, shot_idx_state],
                )
                next_scene_btn.click(
                    fn=lambda idx: _companion_card_and_audio((idx + 1) % 10),
                    inputs=[shot_idx_state],
                    outputs=[companion_html, companion_audio, shot_idx_state],
                )

            with gr.Tab("Story Chapters", id="chapters"):
                chapter_filter = gr.Radio(
                    choices=chapters,
                    value="All Chapters",
                    label="Filter by Chapter",
                )
                chapters_html = gr.HTML(_chapter_gallery_html("All Chapters"))
                chapter_filter.change(fn=_chapter_gallery_html, inputs=[chapter_filter], outputs=[chapters_html])

        gr.HTML("<div class='studio-footer'>Directed &amp; Engineered by <strong>Haile Tassew</strong> · EthioCropAI</div>")

    return demo


demo = build_app()


def launch_app() -> None:
    s = load_settings()
    theme = gr.themes.Soft(primary_hue="orange", secondary_hue="blue", neutral_hue="slate")
    is_hf_space = bool(os.getenv("SPACE_ID"))
    demo.launch(theme=theme, css=CUSTOM_CSS, share=(s.gradio_share and not is_hf_space))


if __name__ == "__main__":
    launch_app()
