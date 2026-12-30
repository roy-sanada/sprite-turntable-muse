#!/usr/bin/env python3
"""从环绕视频均匀抽帧并抠成透明 PNG 序列。

路线：Muse（或任何视频模型）生成纯灰底 360° 环绕视频 -> 本脚本抽帧抠图
-> tools/pack_turntable.py 打包单文件离线 HTML。

用法：
  python3 tools/extract_and_matte.py --video orbit.mp4 --output frames/
  python3 tools/extract_and_matte.py --video orbit.mp4 --output frames/ \
      --count 72 --width 540 --height 960

抽帧公式：第 i 帧取视频帧 round(i * total / count)，i=0..count-1。
抠图：以画面边缘中位色为背景色，低色差且与边框连通的区域判为背景；
内部灰色高光（如缎面反光）不连通边框，保持不透明。底部浅色地面阴影一并清除。
依赖：ffmpeg、Pillow、NumPy、SciPy。
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def extract_all_frames(video: Path, tmp: Path) -> list[Path]:
    pattern = tmp / "f_%05d.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), str(pattern)],
        check=True,
    )
    frames = sorted(tmp.glob("f_*.png"))
    if not frames:
        sys.exit(f"ffmpeg 没有从 {video} 抽出任何帧")
    return frames


def matte(panel: Image.Image) -> Image.Image:
    arr = np.asarray(panel.convert("RGB")).astype(float)
    border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((arr - bg) ** 2).sum(axis=2))

    cand = dist < 40
    lab, _ = ndimage.label(cand)
    border_labels = set(
        np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    ) - {0}
    bgmask = np.isin(lab, list(border_labels))

    alpha = np.clip((dist - 16) / 44, 0, 1) * 255
    alpha[bgmask] = 0
    alpha[~bgmask & (dist >= 40)] = 255  # 内部高光保持实心

    # 清除底部浅色地面阴影（鞋子近黑，不受影响）
    lum = arr.mean(axis=2)
    h = arr.shape[0]
    shadow = np.zeros(cand.shape, bool)
    shadow[int(h * 0.93):, :] = (
        (lum[int(h * 0.93):, :] > 100) & (dist[int(h * 0.93):, :] < 70)
    )
    alpha[shadow] = 0

    out = Image.fromarray(np.dstack([arr, alpha]).astype(np.uint8), "RGBA")
    a = out.split()[3].filter(ImageFilter.MinFilter(3)).filter(
        ImageFilter.GaussianBlur(0.7)
    )
    out.putalpha(a)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", required=True, help="纯灰底环绕视频（mp4 等 ffmpeg 可读格式）")
    ap.add_argument("--output", required=True, help="透明 PNG 帧输出目录")
    ap.add_argument("--count", type=int, default=72, help="抽取帧数（默认 72）")
    ap.add_argument("--width", type=int, default=540, help="输出帧宽（默认 540）")
    ap.add_argument("--height", type=int, default=960, help="输出帧高（默认 960）")
    args = ap.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        frames = extract_all_frames(Path(args.video), Path(td))
        total = len(frames)
        print(f"视频共 {total} 帧，均匀抽 {args.count} 帧")
        for i in range(args.count):
            src = frames[min(total - 1, round(i * total / args.count))]
            img = matte(Image.open(src))
            img = img.resize((args.width, args.height), Image.LANCZOS)
            img.save(out_dir / f"orbit_{i:03d}.png", optimize=True)
    print(f"完成：{args.count} 帧 {args.width}x{args.height} -> {out_dir}")


if __name__ == "__main__":
    main()
