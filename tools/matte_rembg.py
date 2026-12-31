#!/usr/bin/env python3
"""Extract orbit frames and matte them with a rembg segmentation model.

Fallback for extract_and_matte.py when grey-background colour-difference
matting fails, typically light/silver hair close to the grey background
(holes in the hair, background remnants). Uses the isnet-anime model by
default, which handles anime hair strands well; use u2net_human_seg for
photorealistic characters.

Setup (once, in a venv so system Python stays clean):
  python3 -m venv .venv
  .venv/bin/pip install rembg onnxruntime pillow

Usage:
  .venv/bin/python tools/matte_rembg.py --video orbit.mp4 --output frames/
  .venv/bin/python tools/matte_rembg.py --video orbit.mp4 --output frames/ \
      --count 72 --width 540 --height 960 --model u2net_human_seg

Frame i is taken at video frame round(i * total / count), same convention
as extract_and_matte.py. First run downloads the model (~170 MB for
isnet-anime). Expect a few minutes for 72 frames on CPU.
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def probe_frames(video: Path) -> int:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames,r_frame_rate,duration",
         "-of", "default=noprint_wrappers=1", str(video)],
        capture_output=True, text=True, check=True).stdout
    fields = dict(line.split("=", 1) for line in out.strip().splitlines() if "=" in line)
    nb = fields.get("nb_frames", "")
    if nb.isdigit() and int(nb) > 0:
        return int(nb)
    # Fall back to duration * fps when the container does not store a count.
    num, _, den = fields.get("r_frame_rate", "24/1").partition("/")
    fps = float(num) / float(den or 1)
    return max(1, round(float(fields["duration"]) * fps))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", required=True, help="纯灰底环绕视频（mp4 等 ffmpeg 可读格式）")
    ap.add_argument("--output", required=True, help="透明 PNG 帧输出目录")
    ap.add_argument("--count", type=int, default=72, help="抽取帧数（默认 72）")
    ap.add_argument("--width", type=int, default=540, help="输出帧宽（默认 540）")
    ap.add_argument("--height", type=int, default=960, help="输出帧高（默认 960）")
    ap.add_argument("--model", default="isnet-anime",
                    help="rembg 模型（默认 isnet-anime；真人风用 u2net_human_seg）")
    ap.add_argument("--model-dir", default=".rembg-models",
                    help="模型存放目录（默认当前目录 .rembg-models，避免家目录不可写时下载失败）")
    args = ap.parse_args()

    # rembg reads U2NET_HOME for its model cache; point it at a writable
    # local folder before importing, first-run download is ~170 MB.
    model_dir = Path(args.model_dir).resolve()
    model_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("U2NET_HOME", str(model_dir))
    try:
        from rembg import new_session, remove
        from PIL import Image
    except ImportError:
        sys.exit("缺少 rembg/Pillow。先建虚拟环境安装：\n"
                 "  python3 -m venv .venv\n"
                 "  .venv/bin/pip install rembg onnxruntime pillow\n"
                 "然后用 .venv/bin/python 运行本脚本。")

    video = Path(args.video)
    outdir = Path(args.output)
    outdir.mkdir(parents=True, exist_ok=True)
    total = probe_frames(video)
    print(f"视频共 {total} 帧，均匀抽 {args.count} 帧，模型 {args.model}")

    # Frame rate for timestamp seeking.
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=r_frame_rate",
         "-of", "default=noprint_wrappers=1", str(video)],
        capture_output=True, text=True, check=True).stdout
    num, _, den = out.strip().split("=", 1)[1].partition("/")
    fps = float(num) / float(den or 1)

    session = new_session(args.model)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(args.count):
            frame = round(i * total / args.count)
            raw = Path(tmp) / f"raw_{i:03d}.png"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", str(frame / fps),
                 "-i", str(video), "-frames:v", "1", str(raw), "-y"],
                check=True)
            img = Image.open(raw).convert("RGB").resize((args.width, args.height))
            result = remove(img, session=session).convert("RGBA")
            result.save(outdir / f"orbit_{i:03d}.png")
            if i % 12 == 0 or i == args.count - 1:
                print(f"  {i + 1}/{args.count}")
    print(f"完成：{args.count} 帧 {args.width}x{args.height} -> {outdir}")


if __name__ == "__main__":
    main()
