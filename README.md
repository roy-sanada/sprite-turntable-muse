# Sprite Turntable · 角色转台（Muse 视频版）

从一张四视图定妆图，生成可拖动旋转的 360° 角色转台：72 帧透明素材 + 单文件离线展示页，浏览器打开即可左右拖动旋转、上下拖动看头脚、滚轮缩放。

本版与原版（本地 ComfyUI + MiniMax H3 + SAM 2.1）的区别：**环绕视频改由 Muse 视频生成**，不需要本地显卡、不需要装 ComfyUI 和模型权重；抽帧、抠图、打包全部是本地小脚本。两条路线的对比见 [docs/muse-vs-minimax.md](docs/muse-vs-minimax.md)。

![薇思八视角预览](examples/vise/preview-8views.webp)

示例成品（薇思，2026-12-30 实测一次生成成功）：

- 环绕视频：[examples/vise/vise-orbit-360.mp4](examples/vise/vise-orbit-360.mp4)（720×1280、7.0 秒、24fps、168 帧）
- 参考图：[examples/vise/refs/](examples/vise/refs/)（由四视图定妆图切出的脸部特写 / 正面 / 左侧面 / 背面）
- 72 帧透明包与离线 HTML 因体积较大（约 14.7MB / 19.8MB）不进仓库，按下面步骤可完整复现

## 技术路线（4 步）

1. **准备参考图**：一张四视图定妆图（脸部特写 / 正面 / 侧面 / 背面），切成单张。没有四视图时至少要有正面全身图，但背面服装只能靠模型猜，效果打折。
2. **Muse 生成环绕视频**：把正面、侧面、背面三张作为参考图，人物站姿静止，镜头匀速水平环绕一整圈，纯中性灰背景，竖版全身，首尾同为正面。提示词模板见 [prompts/muse-orbit-video.md](prompts/muse-orbit-video.md)。
3. **抽帧抠图**：从视频均匀抽 72 帧，按灰底色差抠成透明 PNG（背景与边框连通判定，缎面高光不误抠，地面阴影自动清除）。
4. **打包展示页**：72 帧 Base64 内嵌成单文件离线 HTML，Canvas 按角度查表绘制，左右拖动旋转、上下拖动（或「上下移动」滑杆、方向键）平移看放大后的头脚、滚轮/双指缩放、浅深舞台切换、「回到全身」一键复位。

## 环境

| 环节 | 需要 |
|---|---|
| 生成环绕视频 | Muse（视频生成，传入三张参考图） |
| 切分四视图 / 预览拼图 | Python 3 + Pillow |
| 抽帧抠图 | Python 3 + Pillow / NumPy / SciPy + ffmpeg |
| 打包单文件 HTML | Python 3 标准库即可 |

```bash
pip install -r requirements.txt   # Pillow / NumPy / SciPy
```

## 从零制作

```bash
# 1) 切分四视图（等宽四格：脸部特写/正面/侧面/背面）
python3 tools/split_four_view.py --input four-view.webp --output refs/ --name 薇思

# 2) 在 Muse 里用 refs/ 的正面、左侧面、背面三张参考图生成环绕视频
#    提示词见 prompts/muse-orbit-video.md，成片存为 orbit.mp4

# 3) 抽 72 帧并抠成透明 PNG
python3 tools/extract_and_matte.py --video orbit.mp4 --output frames/

# 4) 打包单文件离线 HTML
python3 tools/pack_turntable.py --frames frames/ --output turntable.html --title "薇思 · 360° 转台"

# 可选：生成八视角预览拼图（入库图库 / README 展示）
python3 tools/make_preview.py --frames frames/ --output preview.webp
```

## 素材约定

- 帧命名 `orbit_000.png` … `orbit_071.png`，同尺寸、8 位直通透明度 RGBA PNG。
- 第 0 帧为正面；帧号增大时人物朝画面左侧转，约第 18 帧左侧面、第 36 帧背面、第 54 帧右侧面，72 帧无缝闭环。
- 帧数可调：打包器支持任意 ≥4 帧（4 帧即四视图试玩版，拖动在四个角度间切换）。
- 默认输出帧 540×960（由 720×1280 视频抽帧缩放）；想要更高清可在抽帧时改 `--width/--height`，代价是 HTML 体积变大。

## 已知出入（示例实测）

- 视频模型会按角色锁定口径微调细节：示例中发色比四视图原图更偏酒红，脸与服装结构未漂移。定妆口径仍以原四视图为准。
- 长裙高开叉、喇叭袖口、耳环等细小/遮挡复杂结构是生成环节最容易翻车的地方，生成后逐角度检查再抽帧。

## 目录结构

| 路径 | 说明 |
|---|---|
| `tools/split_four_view.py` | 四视图切分 |
| `tools/extract_and_matte.py` | 环绕视频抽帧 + 灰底抠图 |
| `tools/pack_turntable.py` | 透明帧序列 → 单文件离线 HTML（纯标准库） |
| `tools/make_preview.py` | 八视角预览拼图 |
| `prompts/muse-orbit-video.md` | Muse 环绕视频提示词模板（含薇思实填版） |
| `docs/muse-vs-minimax.md` | Muse 版与 MiniMax 版路线对比 |
| `examples/vise/` | 薇思示例：参考图、环绕视频、八视角预览 |
| `AGENTS.md` | 给 AI 助手的工程指南 |

## 许可

MIT。示例角色图为项目自有素材，复用代码时请换用自己的角色素材。
