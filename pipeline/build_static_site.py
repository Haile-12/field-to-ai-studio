"""Build a clean, borderless static showcase (space_static/) for Hugging Face Static Spaces."""

import json
import shutil
from pathlib import Path

from pipeline.config import load_settings


STATIC_README = """---
title: The Heritage Short
emoji: 🌱
colorFrom: green
colorTo: yellow
sdk: static
pinned: false
---
"""


def build_static_site() -> Path:
    s = load_settings()
    sb = json.loads(s.storyboard_path.read_text(encoding="utf-8"))
    shots = sb["shots"]
    dur = sb.get("target_duration_seconds", round(sum(float(x["duration_sec"]) for x in shots), 2))

    out_dir = s.project_root / "space_static"
    media_dir = out_dir / "media"
    (media_dir / "keyframes").mkdir(parents=True, exist_ok=True)
    (media_dir / "audio").mkdir(parents=True, exist_ok=True)

    for fname in ("heritage_16_9.mp4", "heritage_9_16.mp4"):
        src = s.outputs_dir / fname
        if src.exists():
            shutil.copyfile(src, media_dir / fname)

    shots_payload = []
    for idx, sh in enumerate(shots, start=1):
        sid = sh["id"]
        kf_src = s.keyframes_dir / "16_9" / f"{sid}.png"
        kf_rel = f"media/keyframes/{sid}.png"
        if kf_src.exists():
            shutil.copyfile(kf_src, out_dir / kf_rel)

        aud_src = s.audio_dir / f"{sid}.wav"
        aud_rel = f"media/audio/{sid}.wav"
        if aud_src.exists():
            shutil.copyfile(aud_src, out_dir / aud_rel)

        shots_payload.append({
            "idx": idx,
            "id": sid,
            "chapter": sh["chapter"],
            "start": float(sh["start_sec"]),
            "end": float(sh["end_sec"]),
            "duration": float(sh["duration_sec"]),
            "amharic": sh["narration"]["amharic"],
            "english": sh["narration"]["english_subtitle"],
            "note": sh.get("reasoning", ""),
            "kf": kf_rel,
            "audio": aud_rel,
        })

    shots_json = json.dumps(shots_payload, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>From the Field to AI, and Back — Haile Tassew</title>
  <style>
    :root {{
      --ink: #0f172a;
      --muted: #64748b;
      --soft: #475569;
      --accent: #f97316;
      --gold: #eab308;
      --blue: #2563eb;
      --emerald: #10b981;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at 12% 85%, rgba(167, 243, 208, 0.30), transparent 44%),
        radial-gradient(circle at 88% 15%, rgba(191, 219, 254, 0.36), transparent 46%),
        #ffffff;
      min-height: 100vh;
    }}
    .wrap {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 18px 20px 36px;
    }}
    .nav-pill {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: rgba(255, 255, 255, 0.88);
      backdrop-filter: blur(12px);
      border-radius: 999px;
      padding: 10px 16px 10px 24px;
      max-width: 880px;
      margin: 0 auto 24px;
      box-shadow: 0 6px 26px rgba(15, 23, 42, 0.05);
    }}
    .brand {{
      font-weight: 800;
      font-size: 1.08rem;
      letter-spacing: -0.02em;
      background: linear-gradient(90deg, var(--blue), #f59e0b);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .nav-links {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .nav-btn {{
      border: none;
      background: transparent;
      color: var(--soft);
      font-weight: 600;
      font-size: 0.88rem;
      padding: 7px 14px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .nav-btn.active {{
      background: var(--ink);
      color: #ffffff;
    }}
    .nav-cta {{
      background: linear-gradient(90deg, var(--blue), var(--emerald));
      color: #ffffff;
      font-size: 0.80rem;
      font-weight: 700;
      padding: 7px 15px;
      border-radius: 999px;
    }}
    .hero {{
      text-align: center;
      margin-bottom: 22px;
    }}
    .eyebrow {{
      display: inline-block;
      background: #fef3c7;
      color: #92400e;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      padding: 5px 14px;
      border-radius: 999px;
      margin-bottom: 12px;
    }}
    .hero h1 {{
      margin: 0 0 8px;
      font-size: clamp(1.9rem, 4vw, 2.6rem);
      font-weight: 800;
      letter-spacing: -0.035em;
      line-height: 1.12;
    }}
    .hero-accent {{
      background: linear-gradient(90deg, var(--accent), var(--gold));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .hero-sub {{
      color: var(--soft);
      font-size: 0.98rem;
      font-weight: 600;
    }}
    .format-bar {{
      display: flex;
      justify-content: center;
      gap: 10px;
      margin-bottom: 18px;
    }}
    .pill-btn {{
      border: none;
      border-radius: 999px;
      padding: 9px 18px;
      font-size: 0.86rem;
      font-weight: 700;
      cursor: pointer;
      background: rgba(255, 255, 255, 0.9);
      color: var(--ink);
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
      transition: transform 0.15s ease;
    }}
    .pill-btn:hover {{ transform: translateY(-1px); }}
    .pill-btn.primary {{
      background: linear-gradient(90deg, var(--accent), var(--gold));
      color: #ffffff;
      box-shadow: 0 6px 18px rgba(249, 115, 22, 0.24);
    }}
    .stage-grid {{
      display: grid;
      grid-template-columns: 380px 1fr;
      gap: 20px;
      align-items: start;
    }}
    @media (max-width: 920px) {{
      .stage-grid {{ grid-template-columns: 1fr; }}
    }}
    .card {{
      background: rgba(255, 255, 255, 0.92);
      border-radius: 24px;
      padding: 20px;
      box-shadow: 0 16px 44px rgba(15, 23, 42, 0.06);
    }}
    .scene-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }}
    .scene-badge {{
      background: #fff7ed;
      color: #ea580c;
      font-size: 0.74rem;
      font-weight: 800;
      letter-spacing: 0.06em;
      padding: 4px 11px;
      border-radius: 999px;
    }}
    .scene-time {{
      font-size: 0.80rem;
      color: #94a3b8;
      font-weight: 600;
    }}
    .scene-chap {{
      font-size: 1.08rem;
      font-weight: 700;
      margin-bottom: 14px;
    }}
    .lbl {{
      font-size: 0.70rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #94a3b8;
      margin: 12px 0 4px;
    }}
    .am-text {{
      font-size: 1.05rem;
      line-height: 1.6;
      font-weight: 600;
      color: var(--ink);
    }}
    .en-text {{
      font-size: 0.93rem;
      line-height: 1.55;
      color: var(--soft);
    }}
    .note-box {{
      background: #f8fafc;
      border-radius: 14px;
      padding: 11px 14px;
      font-size: 0.85rem;
      line-height: 1.5;
      color: var(--muted);
      margin-top: 4px;
    }}
    audio {{
      width: 100%;
      margin-top: 12px;
      height: 36px;
    }}
    .scene-nav {{
      display: flex;
      gap: 10px;
      margin-top: 14px;
    }}
    .scene-nav button {{ flex: 1; }}
    .video-box {{
      width: 100%;
      border-radius: 16px;
      background: #0b1320;
      max-height: 480px;
      display: block;
    }}
    .filmstrip {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 8px;
      margin-top: 14px;
    }}
    @media (max-width: 600px) {{
      .filmstrip {{ grid-template-columns: repeat(2, 1fr); }}
    }}
    .thumb {{
      position: relative;
      border-radius: 12px;
      overflow: hidden;
      cursor: pointer;
      aspect-ratio: 16 / 9;
      opacity: 0.76;
      transition: all 0.16s ease;
    }}
    .thumb:hover, .thumb.active {{
      opacity: 1;
      transform: translateY(-2px);
      box-shadow: 0 6px 18px rgba(249, 115, 22, 0.28);
    }}
    .thumb img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .thumb span {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      background: rgba(15, 23, 42, 0.78);
      color: #ffffff;
      font-size: 0.70rem;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 999px;
    }}
    .thumb.active span {{
      background: var(--accent);
    }}
    .story-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-top: 14px;
    }}
    @media (max-width: 820px) {{
      .story-grid {{ grid-template-columns: 1fr; }}
    }}
    .story-card {{
      background: rgba(255, 255, 255, 0.92);
      border-radius: 20px;
      padding: 18px 20px;
      box-shadow: 0 8px 28px rgba(15, 23, 42, 0.04);
    }}
    .hidden {{ display: none; }}
    footer {{
      text-align: center;
      margin-top: 28px;
      font-size: 0.88rem;
      color: #94a3b8;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <nav class="nav-pill">
      <div class="brand">HeritageShort</div>
      <div class="nav-links">
        <button class="nav-btn active" id="tabBtnWatch" onclick="showTab('watch')">Screening Room</button>
        <button class="nav-btn" id="tabBtnChapters" onclick="showTab('chapters')">Story Chapters</button>
        <span class="nav-cta">EthioCropAI · {dur}s</span>
      </div>
    </nav>

    <header class="hero">
      <div class="eyebrow">✦ Autobiographical AI Documentary</div>
      <h1>From the Field to <span class="hero-accent">AI, and Back.</span></h1>
      <div class="hero-sub">ከእርሻ ወደ AI፤ ከAI ወደ እርሻ · «ኋላ ከሌለ የለም የፊቱ»</div>
    </header>

    <section id="viewWatch">
      <div class="format-bar">
        <button class="pill-btn primary" id="fmt16" onclick="setFormat('16_9')">Widescreen 16:9</button>
        <button class="pill-btn" id="fmt9" onclick="setFormat('9_16')">Vertical 9:16</button>
      </div>

      <div class="stage-grid">
        <aside class="card">
          <div class="scene-top">
            <span class="scene-badge" id="scBadge">SCENE 01 / 10</span>
            <span class="scene-time" id="scTime"></span>
          </div>
          <div class="scene-chap" id="scChap"></div>
          <div class="lbl">AMHARIC NARRATION</div>
          <div class="am-text" id="scAm"></div>
          <div class="lbl">ENGLISH SUBTITLE</div>
          <div class="en-text" id="scEn"></div>
          <div class="lbl">DIRECTOR'S NOTE</div>
          <div class="note-box" id="scNote"></div>
          <audio id="scAudio" controls></audio>
          <div class="scene-nav">
            <button class="pill-btn" onclick="stepScene(-1)">← Prev</button>
            <button class="pill-btn primary" onclick="stepScene(1)">Next →</button>
          </div>
        </aside>

        <main class="card">
          <video id="mainVideo" class="video-box" controls playsinline src="media/heritage_16_9.mp4"></video>
          <div class="filmstrip" id="filmstrip"></div>
        </main>
      </div>
    </section>

    <section id="viewChapters" class="hidden">
      <div class="format-bar" id="chapFilters"></div>
      <div class="story-grid" id="storyGrid"></div>
    </section>

    <footer>Directed &amp; Engineered by <strong>Haile Tassew</strong> · EthioCropAI</footer>
  </div>

  <script>
    const SHOTS = {shots_json};
    let activeIdx = 0;

    function showTab(tab) {{
      document.getElementById('viewWatch').classList.toggle('hidden', tab !== 'watch');
      document.getElementById('viewChapters').classList.toggle('hidden', tab !== 'chapters');
      document.getElementById('tabBtnWatch').classList.toggle('active', tab === 'watch');
      document.getElementById('tabBtnChapters').classList.toggle('active', tab === 'chapters');
    }}

    function setFormat(fmt) {{
      const v = document.getElementById('mainVideo');
      const curTime = v.currentTime || 0;
      const wasPlaying = !v.paused;
      v.src = fmt === '9_16' ? 'media/heritage_9_16.mp4' : 'media/heritage_16_9.mp4';
      v.onloadedmetadata = () => {{
        v.currentTime = Math.min(curTime, v.duration || curTime);
        if (wasPlaying) v.play();
      }};
      document.getElementById('fmt16').classList.toggle('primary', fmt === '16_9');
      document.getElementById('fmt9').classList.toggle('primary', fmt === '9_16');
    }}

    function renderScene(idx, seekVideo = false) {{
      activeIdx = (idx + SHOTS.length) % SHOTS.length;
      const s = SHOTS[activeIdx];
      document.getElementById('scBadge').textContent = `SCENE ${{String(s.idx).padStart(2, '0')}} / ${{SHOTS.length}}`;
      document.getElementById('scTime').textContent = `${{s.start.toFixed(1)}}s – ${{s.end.toFixed(1)}}s (${{s.duration.toFixed(1)}}s)`;
      document.getElementById('scChap').textContent = s.chapter;
      document.getElementById('scAm').textContent = s.amharic;
      document.getElementById('scEn').textContent = s.english;
      document.getElementById('scNote').textContent = s.note;
      const aud = document.getElementById('scAudio');
      if (aud.getAttribute('src') !== s.audio) aud.src = s.audio;
      document.querySelectorAll('.thumb').forEach((el, i) => el.classList.toggle('active', i === activeIdx));
      if (seekVideo) {{
        const v = document.getElementById('mainVideo');
        v.currentTime = s.start;
        v.play();
      }}
    }}

    function stepScene(delta) {{
      renderScene(activeIdx + delta, true);
    }}

    const strip = document.getElementById('filmstrip');
    SHOTS.forEach((s, i) => {{
      const d = document.createElement('div');
      d.className = 'thumb' + (i === 0 ? ' active' : '');
      d.innerHTML = `<img src="${{s.kf}}" alt="Scene ${{s.idx}}" /><span>${{String(s.idx).padStart(2, '0')}}</span>`;
      d.onclick = () => renderScene(i, true);
      strip.appendChild(d);
    }});

    document.getElementById('mainVideo').addEventListener('timeupdate', (e) => {{
      const t = e.target.currentTime;
      const idx = SHOTS.findIndex(s => t >= s.start && t < s.end);
      if (idx !== -1 && idx !== activeIdx) renderScene(idx, false);
    }});

    const chapters = ['All Chapters', ...new Set(SHOTS.map(s => s.chapter))];
    const filterEl = document.getElementById('chapFilters');
    function renderChapters(sel) {{
      filterEl.innerHTML = '';
      chapters.forEach(c => {{
        const b = document.createElement('button');
        b.className = 'pill-btn' + (c === sel ? ' primary' : '');
        b.textContent = c;
        b.onclick = () => renderChapters(c);
        filterEl.appendChild(b);
      }});
      const grid = document.getElementById('storyGrid');
      grid.innerHTML = SHOTS.filter(s => sel === 'All Chapters' || s.chapter === sel).map(s => `
        <div class="story-card">
          <div class="scene-top">
            <span class="scene-badge">SCENE ${{String(s.idx).padStart(2, '0')}}</span>
            <span class="scene-time">${{s.duration.toFixed(1)}}s</span>
          </div>
          <div class="scene-chap">${{s.chapter}}</div>
          <div class="am-text" style="margin-bottom:8px;">${{s.amharic}}</div>
          <div class="en-text">${{s.english}}</div>
        </div>
      `).join('');
    }}

    renderScene(0, false);
    renderChapters('All Chapters');
  </script>
</body>
</html>
"""
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    (out_dir / "README.md").write_text(STATIC_README, encoding="utf-8")
    print(f"Static showcase built at {out_dir}")
    return out_dir


if __name__ == "__main__":
    build_static_site()
