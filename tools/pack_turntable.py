#!/usr/bin/env python3
"""Pack a folder of transparent frames into one offline turntable HTML.

Usage:
  python3 pack_turntable.py --frames frames/ --output turntable.html --title 角色转台

Frames: PNG or WebP files in the folder, sorted by name
(orbit_000.png ... orbit_071.png). WebP frames make a much smaller page
(roughly a fifth of the PNG size at quality 90) and are recommended for
web display such as GitHub Pages.
Frame 0 is the front view; increasing frame number rotates the character
toward the viewer's left. Any frame count >= 4 works (72 recommended).
Only the Python standard library is used.

The generated page supports horizontal drag to rotate (or dragging the
spherical orbit gizmo, unbounded, dot = current view direction), vertical
drag (or the 上下移动 slider / arrow keys) to pan so a zoomed view can
reach the head or feet, wheel / pinch zoom, and a 回到正面 reset.
"""
import argparse
import base64
import json
import struct
import sys
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  * { box-sizing: border-box; margin: 0; }
  html, body { height: 100%; }
  body {
    font-family: system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: radial-gradient(120% 90% at 50% 20%, #f4f1ec 0%, #ddd6cc 70%, #cfc6b8 100%);
    color: #33302b; display: flex; flex-direction: column; overflow: hidden;
    transition: background .3s;
  }
  body.dark {
    background: radial-gradient(120% 90% at 50% 20%, #3a3a40 0%, #232328 70%, #17171b 100%);
    color: #ece9e2;
  }
  header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 14px 20px 6px;
  }
  h1 { font-size: 18px; font-weight: 600; letter-spacing: .04em; }
  button {
    font: inherit; font-size: 13px; padding: 6px 14px; border-radius: 999px;
    border: 1px solid rgba(128,120,105,.45); background: rgba(255,255,255,.35);
    color: inherit; cursor: pointer;
  }
  body.dark button { background: rgba(255,255,255,.08); }
  #stage { flex: 1; position: relative; min-height: 0; }
  canvas {
    position: absolute; inset: 0; width: 100%; height: 100%;
    cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none;
  }
  canvas:active { cursor: grabbing; }
  #loading {
    position: absolute; inset: 0; display: flex; align-items: center;
    justify-content: center; font-size: 15px; opacity: .75;
  }
  footer {
    display: flex; flex-wrap: wrap; gap: 10px 28px; align-items: center;
    justify-content: center; padding: 10px 20px 18px; font-size: 13px;
  }
  footer label { display: flex; align-items: center; gap: 10px; }
  input[type=range] { width: min(42vw, 340px); accent-color: #8a7a5c; }
  #panSlider { width: min(30vw, 220px); }
  .pan-end { opacity: .65; font-size: 12px; }
  #angle { min-width: 3.2em; text-align: right; font-variant-numeric: tabular-nums; }
  #gizmo {
    width: 84px; height: 84px; cursor: grab; touch-action: none;
    user-select: none; -webkit-user-select: none;
  }
  #gizmo:active { cursor: grabbing; }
  .hint { opacity: .65; }
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <button id="bgBtn" type="button">深色舞台</button>
</header>
<div id="stage">
  <canvas id="view"></canvas>
  <div id="loading">正在载入 __COUNT__ 帧…</div>
</div>
<footer>
  <label>球形控制
    <canvas id="gizmo" width="168" height="168" title="拖动球体无限转，圆点是当前方向"></canvas>
    <span id="angle">0°</span></label>
  <label>缩放 <input id="zoomSlider" type="range" min="1" max="2" step="0.01" value="1"></label>
  <label>上下移动 <span class="pan-end">脚</span><input id="panSlider" type="range" min="-100" max="100" step="1" value="0"><span class="pan-end">头</span></label>
  <button id="resetBtn" type="button">回到正面</button>
  <span class="hint">拖人物或拖球旋转 · 上下拖动看头脚 · 滚轮 / 双指缩放</span>
</footer>
<script>
const FRAMES = __FRAMES__;
const COUNT = FRAMES.length;
const canvas = document.getElementById('view');
const ctx = canvas.getContext('2d');
const gizmo = document.getElementById('gizmo');
const gtx = gizmo.getContext('2d');
const zoomSlider = document.getElementById('zoomSlider');
const panSlider = document.getElementById('panSlider');
const angleLabel = document.getElementById('angle');
let images = [], loaded = 0;
let angle = 0;          // degrees, 0 = front
let zoom = 1;
let panY = 0;           // px the character is shifted down; + reveals the head, - the feet

function frameIndex() {
  const step = 360 / COUNT;
  return ((Math.round(angle / step) % COUNT) + COUNT) % COUNT;
}
function layout() {
  const img = images[frameIndex()];
  if (!img || !img.complete || !img.naturalWidth) return null;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const scale = Math.min(w / img.naturalWidth, h / img.naturalHeight) * zoom;
  const dw = img.naturalWidth * scale, dh = img.naturalHeight * scale;
  // Enough travel to bring the head (or feet) fully into view when zoomed,
  // plus a little extra so they need not sit flush against the edge.
  const maxPanY = Math.max(0, (dh - h) / 2) + Math.min(h * 0.18, dh * 0.12);
  return { img, w, h, dw, dh, maxPanY };
}
function clampPan() {
  const l = layout();
  if (l) panY = Math.max(-l.maxPanY, Math.min(l.maxPanY, panY));
}
function draw() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr; canvas.height = h * dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const l = layout();
  if (!l) return;
  const { img, dw, dh, maxPanY } = l;
  panY = Math.max(-maxPanY, Math.min(maxPanY, panY));
  const top = (h - dh) / 2 + panY;
  // soft floor shadow
  ctx.save();
  ctx.fillStyle = document.body.classList.contains('dark')
    ? 'rgba(0,0,0,.45)' : 'rgba(80,70,55,.25)';
  ctx.beginPath();
  ctx.ellipse(w / 2, top + dh - dh * 0.012, dw * 0.30, Math.max(6, dh * 0.016), 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, (w - dw) / 2, top, dw, dh);
  const shown = ((angle % 360) + 360) % 360;
  angleLabel.textContent = Math.round(shown) + '°';
  drawGizmo(shown);
  if (document.activeElement !== panSlider) {
    panSlider.value = maxPanY > 0 ? Math.round(panY / maxPanY * 100) : 0;
  }
}
// Spherical orbit gizmo: the dot is the current view direction projected on
// a sphere (front = center, side = edge, back = center but dimmed/smaller).
// Only the horizontal orbit exists here; the vertical track is drawn faint
// to read as a sphere, it does not pitch the view.
function drawGizmo(shown) {
  const S = gizmo.width, c = S / 2, R = S / 2 - 10;
  const dark = document.body.classList.contains('dark');
  gtx.clearRect(0, 0, S, S);
  const grad = gtx.createRadialGradient(c - R * .35, c - R * .4, R * .15, c, c, R);
  if (dark) { grad.addColorStop(0, 'rgba(255,255,255,.20)'); grad.addColorStop(1, 'rgba(255,255,255,.03)'); }
  else { grad.addColorStop(0, 'rgba(255,255,255,.85)'); grad.addColorStop(1, 'rgba(150,135,110,.18)'); }
  gtx.beginPath(); gtx.arc(c, c, R, 0, Math.PI * 2);
  gtx.fillStyle = grad; gtx.fill();
  gtx.strokeStyle = dark ? 'rgba(255,255,255,.45)' : 'rgba(110,95,70,.55)';
  gtx.lineWidth = 2; gtx.stroke();
  // horizontal orbit track (equator)
  gtx.beginPath(); gtx.ellipse(c, c, R, R * .34, 0, 0, Math.PI * 2);
  gtx.strokeStyle = dark ? 'rgba(255,255,255,.55)' : 'rgba(110,95,70,.65)';
  gtx.lineWidth = 2.5; gtx.stroke();
  // vertical orbit track (meridian, decorative for this horizontal-only page)
  gtx.beginPath(); gtx.ellipse(c, c, R * .34, R, 0, 0, Math.PI * 2);
  gtx.strokeStyle = dark ? 'rgba(255,255,255,.22)' : 'rgba(110,95,70,.28)';
  gtx.lineWidth = 2; gtx.stroke();
  // direction dot on the equator
  const rad = shown * Math.PI / 180;
  const dx = Math.sin(rad) * R;
  const dy = Math.cos(rad) * R * .34;
  const front = Math.cos(rad);            // 1 = front, -1 = back
  const r = 9 + front * 3.5;
  gtx.beginPath(); gtx.arc(c + dx, c + dy, r, 0, Math.PI * 2);
  gtx.fillStyle = front >= 0 ? '#b3543f' : 'rgba(179,84,63,.45)';
  gtx.fill();
  gtx.strokeStyle = 'rgba(255,255,255,.85)'; gtx.lineWidth = 2.5; gtx.stroke();
}
function setAngle(a) { angle = a; draw(); }
function setPan(y) { panY = y; clampPan(); draw(); }
function setZoom(z) {
  zoom = Math.max(1, Math.min(2, z));
  if (zoom <= 1.001) { zoom = 1; panY = 0; }  // back to full body, recentered
  clampPan();
  zoomSlider.value = zoom; draw();
}
FRAMES.forEach((src, i) => {
  const img = new Image();
  img.onload = () => {
    loaded++;
    if (i === 0) draw();
    if (loaded === COUNT) {
      document.getElementById('loading').remove();
      draw();
    }
  };
  img.src = src;
  images[i] = img;
});
window.addEventListener('resize', draw);
// Drag the ball itself, not the dot: delta-based and unbounded, so you can
// lift the mouse back to the middle and keep dragging around the sphere.
let gizmoDrag = null;
gizmo.addEventListener('pointerdown', e => {
  gizmo.setPointerCapture(e.pointerId);
  gizmoDrag = { x: e.clientX };
});
gizmo.addEventListener('pointermove', e => {
  if (!gizmoDrag) return;
  const dx = e.clientX - gizmoDrag.x;
  gizmoDrag.x = e.clientX;
  if (dx) setAngle(angle - dx * 1.2);  // same direction as dragging the character
});
const endGizmo = () => { gizmoDrag = null; };
gizmo.addEventListener('pointerup', endGizmo);
gizmo.addEventListener('pointercancel', endGizmo);
zoomSlider.addEventListener('input', e => setZoom(parseFloat(e.target.value)));
panSlider.addEventListener('input', e => {
  const l = layout();
  if (l) setPan(parseFloat(e.target.value) / 100 * l.maxPanY);
});
document.getElementById('resetBtn').addEventListener('click', () => {
  angle = 0; panY = 0; setZoom(1); draw();
});
canvas.addEventListener('dblclick', () => { angle = 0; panY = 0; setZoom(1); draw(); });
window.addEventListener('keydown', e => {
  if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
  if (e.key === 'ArrowUp') { e.preventDefault(); setPan(panY + 48); }       // look at the head
  else if (e.key === 'ArrowDown') { e.preventDefault(); setPan(panY - 48); } // look at the feet
  else if (e.key === 'ArrowLeft') { e.preventDefault(); setAngle(angle + 5); }
  else if (e.key === 'ArrowRight') { e.preventDefault(); setAngle(angle - 5); }
});
document.getElementById('bgBtn').addEventListener('click', e => {
  const dark = document.body.classList.toggle('dark');
  e.target.textContent = dark ? '浅色舞台' : '深色舞台';
  draw();
});
// Drag: horizontal rotates (left drag = character turns left, matching frame
// order), vertical pans up/down so a zoomed view can reach the head or feet.
// The first clear movement locks the drag to one axis, so panning does not
// accidentally spin the character (and vice versa).
let dragging = null;
const pointers = new Map();
let pinchDist = 0;
function startDrag(x, y) { return { x, y, angle, panY, mode: null }; }
canvas.addEventListener('pointerdown', e => {
  canvas.setPointerCapture(e.pointerId);
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 1) dragging = startDrag(e.clientX, e.clientY);
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    pinchDist = Math.hypot(a.x - b.x, a.y - b.y);
    dragging = null;
  }
});
canvas.addEventListener('pointermove', e => {
  if (!pointers.has(e.pointerId)) return;
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y);
    if (pinchDist > 0) setZoom(zoom * d / pinchDist);
    pinchDist = d;
  } else if (dragging) {
    const dx = e.clientX - dragging.x, dy = e.clientY - dragging.y;
    if (!dragging.mode && Math.hypot(dx, dy) > 6) {
      dragging.mode = Math.abs(dx) >= Math.abs(dy) ? 'rotate' : 'pan';
    }
    if (dragging.mode === 'rotate') {
      const pxPerTurn = Math.max(320, canvas.clientWidth * 0.9);
      setAngle(dragging.angle - dx / pxPerTurn * 360);
    } else if (dragging.mode === 'pan') {
      setPan(dragging.panY + dy);  // drag down pulls the character down, revealing the head
    }
  }
});
function endPointer(e) {
  pointers.delete(e.pointerId);
  if (pointers.size === 0) dragging = null;
  if (pointers.size === 1) {
    const [p] = [...pointers.values()];
    dragging = startDrag(p.x, p.y);
  }
}
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);
canvas.addEventListener('wheel', e => {
  e.preventDefault();
  setZoom(zoom * (e.deltaY < 0 ? 1.08 : 0.926));
}, { passive: false });
</script>
</body>
</html>
"""


def png_size(path: Path):
    with path.open("rb") as f:
        head = f.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ValueError(f"{path.name} 不是有效的 PNG")
    width, height = struct.unpack(">II", head[16:24])
    bit_depth, color_type = head[24], head[25]
    return width, height, bit_depth, color_type


def webp_size(path: Path):
    data = path.read_bytes()[:64]
    if len(data) < 21 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError(f"{path.name} 不是有效的 WebP")
    chunk = data[12:16]
    if chunk == b"VP8X":  # extended: 24-bit little-endian canvas size minus 1
        width = int.from_bytes(data[24:27], "little") + 1
        height = int.from_bytes(data[27:30], "little") + 1
    elif chunk == b"VP8L":  # lossless: 14-bit width/height minus 1 after signature
        bits = int.from_bytes(data[21:25], "little")
        width = (bits & 0x3FFF) + 1
        height = ((bits >> 14) & 0x3FFF) + 1
    elif chunk == b"VP8 ":  # lossy: 14-bit dimensions after frame tag and magic
        width = struct.unpack("<H", data[26:28])[0] & 0x3FFF
        height = struct.unpack("<H", data[28:30])[0] & 0x3FFF
    else:
        raise ValueError(f"{path.name} 不是有效的 WebP（未知块 {chunk!r}）")
    return width, height


MIME = {".png": "image/png", ".webp": "image/webp"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, help="透明帧所在目录（PNG 或 WebP；WebP 体积小得多，适合网页展示）")
    ap.add_argument("--output", required=True, help="输出的单文件 HTML 路径")
    ap.add_argument("--title", default="角色转台")
    args = ap.parse_args()

    frames_dir = Path(args.frames)
    files = sorted(p for p in frames_dir.iterdir()
                   if p.is_file() and p.suffix.lower() in MIME)
    if len(files) < 4:
        sys.exit(f"帧数太少：{frames_dir} 里只有 {len(files)} 张 PNG/WebP 帧，至少需要 4 张（推荐 72 张）")

    sizes = set()
    encoded = []
    for p in files:
        if p.suffix.lower() == ".png":
            w, h, bit_depth, color_type = png_size(p)
            if color_type not in (6, 4):  # RGBA or LA
                print(f"警告：{p.name} 没有透明通道（color type {color_type}），背景会挡住舞台", file=sys.stderr)
        else:
            w, h = webp_size(p)
        sizes.add((w, h))
        mime = MIME[p.suffix.lower()]
        encoded.append(f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode())
    if len(sizes) != 1:
        sys.exit(f"所有帧尺寸必须一致，实际有：{sorted(sizes)}")

    html = (TEMPLATE
            .replace("__TITLE__", args.title)
            .replace("__COUNT__", str(len(files)))
            .replace("__FRAMES__", json.dumps(encoded)))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    (w, h), = sizes
    print(f"完成：{len(files)} 帧 {w}x{h} -> {out}（{out.stat().st_size / 1048576:.1f} MiB）")


if __name__ == "__main__":
    main()
