#!/usr/bin/env python3
"""把四视图定妆图（脸部特写 / 正面 / 侧面 / 背面，等宽四格）切成单张参考图。

用法：
  python3 tools/split_four_view.py --input four-view.webp --output refs/ --name 薇思

输出：<name>_脸部特写.png、<name>_正面全身.png、<name>_左侧面全身.png、<name>_背面全身.png
生成环绕视频时把正面、侧面、背面三张作为参考图传入（脸部特写可选，用于锁脸）。
依赖：Pillow。
"""
import argparse
from pathlib import Path

from PIL import Image

PANEL_NAMES = ["脸部特写", "正面全身", "左侧面全身", "背面全身"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="四视图图片（等宽四格）")
    ap.add_argument("--output", required=True, help="切分结果输出目录")
    ap.add_argument("--name", default="角色", help="输出文件名前缀（默认：角色）")
    args = ap.parse_args()

    im = Image.open(args.input).convert("RGB")
    w, h = im.size
    qw = w // 4
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, panel_name in enumerate(PANEL_NAMES):
        panel = im.crop((i * qw + 2, 0, (i + 1) * qw - 2, h))
        path = out_dir / f"{args.name}_{panel_name}.png"
        panel.save(path)
        print(path, panel.size)


if __name__ == "__main__":
    main()
