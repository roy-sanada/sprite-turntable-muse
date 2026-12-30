#!/usr/bin/env python3
"""从透明帧序列生成八视角预览拼图（入库图库 / README 展示用）。

用法：
  python3 tools/make_preview.py --frames frames/ --output preview.webp
依赖：Pillow。
"""
import argparse
from pathlib import Path

from PIL import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, help="透明 PNG 帧目录（orbit_000.png 起）")
    ap.add_argument("--output", required=True, help="预览图输出路径（.webp / .jpg / .png）")
    ap.add_argument("--background", type=int, default=158, help="背景灰度 0-255（默认 158）")
    args = ap.parse_args()

    files = sorted(Path(args.frames).glob("orbit_*.png"))
    if len(files) < 8:
        raise SystemExit(f"帧数太少：{args.frames} 里只有 {len(files)} 张 orbit_*.png")
    step = len(files) // 8
    picks = [files[i * step] for i in range(8)]

    thumb_w, thumb_h = 270, 480
    sheet = Image.new(
        "RGB", (thumb_w * 4, thumb_h * 2),
        (args.background, args.background, args.background),
    )
    for k, path in enumerate(picks):
        frame = Image.open(path).convert("RGBA").resize((thumb_w, thumb_h))
        sheet.paste(frame, ((k % 4) * thumb_w, (k // 4) * thumb_h), frame)
    sheet.save(args.output, quality=82)
    print(f"完成：{args.output}（取帧 {[p.name for p in picks]}）")


if __name__ == "__main__":
    main()
