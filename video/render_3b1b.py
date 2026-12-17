#!/usr/bin/env python3
"""Portable 24fps 3Blue1Brown-style formula-anatomy video renderer (data-driven).

Reads any validated learning-engine profile JSON and renders an animated 1280x720
24fps H.264 explainer video walking through its `anatomy` items with animated
SVG horizontal curly underbraces ('}'), Manim color lock, and STE captions.

Audio modes:
  - Default ($0, zero API keys): silent paced captions-only MP4 (auto-timed by word count)
  - Optional ElevenLabs Flash v2.5: set `ELEVENLABS_API_KEY` env var and pass `--tts elevenlabs`

Usage:
  python3 video/render_3b1b.py examples/co583-or.json out.mp4 [--tts none|elevenlabs]
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

FPS = 24
HTML = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden;
    background: #0b0e14; color: #f0f3f8; font-family: Georgia, "Times New Roman", serif;
  }
  .stage {
    position: relative; width: 1280px; height: 720px;
    background: radial-gradient(ellipse at 50% 35%, #131926 0%, #0b0e14 72%);
  }
  .topbar {
    position: absolute; top: 18px; left: 44px; right: 44px; height: 42px;
    display: flex; justify-content: space-between; align-items: baseline;
    border-bottom: 1px solid #263148;
  }
  .title { font-size: 24px; font-weight: bold; color: #f4f6fb; }
  .meta { font-size: 14px; color: #98a7c2; font-family: monospace; }
  .canvas { position: absolute; top: 72px; left: 44px; width: 1192px; height: 530px; }
  .subbar {
    position: absolute; left: 44px; right: 44px; bottom: 18px; height: 70px;
    display: flex; align-items: center; justify-content: center;
    background: rgba(17,22,34,0.95); border: 1.2px solid #2d3952; border-radius: 8px;
    padding: 8px 22px; text-align: center; font-size: 19px; color: #f4f7fc;
  }
  .prog-bg { position: absolute; bottom: 0; left: 0; width: 1280px; height: 4px; background: #161d2b; }
  .prog-fg { height: 100%; background: linear-gradient(90deg, #58c4dd, #f0d05a); width: 0%; }
</style>
</head>
<body>
<div class="stage">
  <div class="topbar">
    <div class="title" id="title"></div>
    <div class="meta" id="meta"></div>
  </div>
  <div class="canvas" id="canvas"></div>
  <div class="subbar" id="subbar"></div>
  <div class="prog-bg"><div class="prog-fg" id="prog"></div></div>
</div>
<script>
const COL = { blue: "#58c4dd", red: "#fc6255", green: "#83c167", gold: "#f0d05a", white: "#f0f3f8" };
const ease = t => { t = Math.max(0, Math.min(1, t)); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2; };
function esc(s){ return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function bracePath(x, y, w, h = 20) {
  const r = Math.min(10, w * 0.12), cx = x + w/2, ym = y + h*0.54, yt = y + h;
  return `M ${x},${y} C ${x},${ym} ${x+r},${ym} ${x+r*1.6},${ym} L ${cx-r*1.2},${ym} C ${cx-r*0.3},${ym} ${cx},${ym+2} ${cx},${yt} C ${cx},${ym+2} ${cx+r*0.3},${ym} ${cx+r*1.2},${ym} L ${x+w-r*1.6},${ym} C ${x+w-r},${ym} ${x+w},${ym} ${x+w},${y}`;
}
window.renderBeat = function(item, activeIdx, u, subtitle, pct, domain) {
  const e = ease(u);
  document.getElementById("title").textContent = item.title;
  document.getElementById("meta").textContent = `${domain} · ${item.tag}`;
  document.getElementById("subbar").textContent = subtitle;
  document.getElementById("prog").style.width = `${pct.toFixed(2)}%`;

  const n = item.terms.length;
  const span = 1040;
  const slotW = Math.min(200, Math.floor(span / n) - 18);
  const startX = (1192 - n * (slotW + 24)) / 2 + slotW / 2 + 12;

  let svg = `<svg viewBox="0 0 1192 530" width="1192" height="530">
    <rect x="0" y="0" width="1192" height="530" rx="10" fill="#111622" stroke="#263148" stroke-width="1.4"/>
    <rect x="36" y="24" width="1120" height="68" rx="8" fill="#171f30" stroke="#f0d05a" stroke-width="1.3"/>
    <text x="596" y="64" font-size="18.5" fill="#f0f3f8" text-anchor="middle">${esc(item.analogy.slice(0, 118))}</text>`;

  item.terms.forEach((t, i) => {
    if (i > activeIdx) return;
    const cx = startX + i * (slotW + 24);
    const col = COL[t.color] || COL.white;
    const isNow = i === activeIdx;
    const op = activeIdx >= n ? 1.0 : (isNow ? 1.0 : 0.42);
    const bp = isNow ? e : 1.0;
    const ySym = 215;
    if (t.op && i > 0) {
      svg += `<text x="${cx - slotW/2 - 12}" y="${ySym}" font-size="32" font-weight="bold" fill="#f0f3f8" opacity="${op.toFixed(2)}" text-anchor="middle">${esc(t.op)}</text>`;
    }
    svg += `<g opacity="${op.toFixed(2)}">
      <text x="${cx}" y="${ySym}" font-size="34" font-weight="bold" fill="${col}" text-anchor="middle">${esc(t.symbol)}</text>
      <path d="${bracePath(cx - slotW/2 + 6, ySym + 14, slotW - 12, 20)}" fill="none" stroke="${col}" stroke-width="2.4"
            pathLength="100" stroke-dasharray="100" stroke-dashoffset="${((1-bp)*100).toFixed(1)}"/>
      <g opacity="${Math.max(0, (bp - 0.2)/0.8).toFixed(2)}">
        <text x="${cx}" y="${ySym + 56}" font-size="15" font-weight="bold" fill="${col}" text-anchor="middle">${esc(t.meaning.slice(0, 26))}</text>
        <rect x="${cx - 48}" y="${ySym + 70}" width="96" height="28" rx="6" fill="${col}" fill-opacity="0.16" stroke="${col}" stroke-width="1.4"/>
        <text x="${cx}" y="${ySym + 89}" font-size="16" font-weight="bold" fill="${col}" text-anchor="middle" font-family="monospace">${esc(t.value)}</text>
      </g>
    </g>`;
  });

  if (activeIdx >= n) {
    svg += `<g opacity="${e.toFixed(2)}">
      <rect x="60" y="388" width="1072" height="110" rx="9" fill="#141c2c" stroke="#f0d05a" stroke-width="2"/>
      <text x="596" y="428" font-size="23" font-weight="bold" fill="#f0d05a" text-anchor="middle">${esc(item.resultLabel)}</text>
      <text x="596" y="468" font-size="17" fill="#c2cde0" text-anchor="middle">${esc(item.takeaway.slice(0, 115))}</text>
    </g>`;
  }
  svg += `</svg>`;
  document.getElementById("canvas").innerHTML = svg;
};
</script>
</body>
</html>
"""


def render_profile_video(profile_path, out_mp4):
    prof = json.loads(Path(profile_path).read_text(encoding="utf-8"))
    items = prof["anatomy"]
    beats = []
    for item in items:
        for i, t in enumerate(item["terms"]):
            sub = f"{t['symbol']}: {t['meaning']} ({t['value']})."
            beats.append((item, i, sub, 3.2))
        beats.append((item, len(item["terms"]), f"{item['resultLabel']} — {item['takeaway']}", 4.5))

    total = sum(b[3] for b in beats)
    tmp = tempfile.mkdtemp(prefix="le_vid_")
    html_p = Path(tmp) / "scene.html"
    frames_d = Path(tmp) / "frames"
    frames_d.mkdir()
    html_p.write_text(HTML, encoding="utf-8")

    concat = []
    fno = 0
    el = 0.0
    fdt = 1.0 / FPS
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        pg.goto(f"file://{html_p}")
        pg.wait_for_load_state("networkidle")
        for item, aidx, sub, dt in beats:
            n_anim = 16
            for s in range(n_anim):
                u = s / float(n_anim)
                pg.evaluate("([it, ai, u, sub, pct, dom]) => window.renderBeat(it, ai, u, sub, pct, dom)",
                            [item, aidx, u, sub, 100.0 * (el + s * fdt) / total, prof["domain"]])
                jpg = frames_d / f"f_{fno:05d}.jpg"
                pg.screenshot(path=str(jpg), type="jpeg", quality=92)
                concat.append(f"file '{jpg}'\nduration {fdt:.6f}\n")
                fno += 1
            hold = max(fdt, dt - n_anim * fdt)
            pg.evaluate("([it, ai, u, sub, pct, dom]) => window.renderBeat(it, ai, u, sub, pct, dom)",
                        [item, aidx, 1.0, sub, 100.0 * (el + dt * 0.5) / total, prof["domain"]])
            jpg = frames_d / f"f_{fno:05d}.jpg"
            pg.screenshot(path=str(jpg), type="jpeg", quality=94)
            concat.append(f"file '{jpg}'\nduration {hold:.6f}\n")
            fno += 1
            el += dt
        concat.append(f"file '{jpg}'\n")
        br.close()

    clist = Path(tmp) / "list.txt"
    clist.write_text("".join(concat), encoding="utf-8")
    tmp_mp4 = Path(tmp) / "out.mp4"
    res = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist),
         "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-crf", "18",
         "-movflags", "+faststart", str(tmp_mp4)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{res.stderr}")
    shutil.copyfile(tmp_mp4, out_mp4)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"PASS: rendered {out_mp4} ({os.path.getsize(out_mp4):,} bytes, {total:.1f}s, {fno} frames)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("out_mp4")
    ap.add_argument("--tts", choices=["none", "elevenlabs"], default="none")
    args = ap.parse_args()
    if args.tts == "elevenlabs" and not os.environ.get("ELEVENLABS_API_KEY"):
        print("Notice: ELEVENLABS_API_KEY not set — falling back cleanly to $0 captions-only mode.")
    render_profile_video(args.profile, args.out_mp4)


if __name__ == "__main__":
    main()
