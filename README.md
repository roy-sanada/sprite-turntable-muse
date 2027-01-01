# Sprite Turntable · 角色转台（Muse 视频版）

从一张四视图定妆图，生成可拖动旋转的 360° 角色转台：72 帧透明素材 + 单文件离线展示页，浏览器打开即可左右拖动旋转、上下拖动看头脚、滚轮缩放。

**在线演示（GitHub Pages）**：<https://roy-sanada.github.io/character-turntables/> —— 角色展厅首页，点任意角色即可试用转台（左右拖动旋转、放大后上下拖动看头脚、滚轮缩放）；其中麦卓页带 Muse 版 / 豆包版模型切换按钮。演示站源码在 [character-turntables](https://github.com/roy-sanada/character-turntables) 仓库。

本版与原版（本地 ComfyUI + MiniMax H3 + SAM 2.1）的区别：**环绕视频改由 Muse 视频生成**，不需要本地显卡、不需要装 ComfyUI 和模型权重；抽帧、抠图、打包全部是本地小脚本。两条路线的对比见 [docs/muse-vs-minimax.md](docs/muse-vs-minimax.md)。

实测记录（2026-12-30）：以一位角色的四视图定妆图切正/侧/背参考图，一次生成环绕视频成功（720×1280、7.0 秒、24fps、168 帧），抽 72 帧打包成转台。本项目新做的角色素材、环绕视频与成品 HTML 不进本仓库，按下面步骤用自己的角色即可完整复现。仓库里另有一些 fork 上游带过来的历史文件（见下面目录结构表末尾），不是本项目的示例素材，做转台用不上，忽略即可。

## 新手包：没有角色图？用 ai-pose-gallery 选人选动作

没有自己的四视图也没关系。[ai-pose-gallery-zh](https://github.com/anhao/ai-pose-gallery-zh) 有 1,000 张角色卡（正/侧/背三视图 + 服装拆解）和 1,439 组动作（线稿 + 深度图），可以选一个角色、选一个动作，生成角色摆好姿势的正面图，再生成环绕视频，最后做成转台。完整打法、提示词模板、验收清单和常见卡点整理在 **[docs/beginner-pack-ai-pose-gallery.md](docs/beginner-pack-ai-pose-gallery.md)**，是按 2026-12-31 实测案例（char_010 + full_single_P024 单腿后抬）写的。

**不用 Fork。** 把本仓库链接发给你的 Muse，直接叫它下载这个项目去运行就行（想改工具、回贡献代码的人才需要 Fork），说一句：

> 下载这个项目，按新手包带我做第一个转台，我想从 ai-pose-gallery 选角色和动作。

它会带你选图、生图、生视频、抠图、打包，每一步把结果发给你确认。

## 让你的 Muse 带你做第一个成品

**不用 Fork。** 把本仓库链接发给你的 Muse，直接叫它下载这个项目去运行就行，说一句：

> 下载这个项目，带我用我的角色图做第一个 360° 转台成品。

它的 Muse 读完本说明和 [AGENTS.md](AGENTS.md) 后，应当按这个顺序带做，不需要你懂命令行：

1. **先看演示、再要素材**：发演示地址确认效果，然后请你提供一张四视图定妆图（脸部特写 / 正面 / 侧面 / 背面，等宽四格）。没有四视图时，先用 Muse 生图按这个版式生成一张，或至少提供正面全身图（背面服装靠模型猜，效果打折，要提前说明）。
2. **查环境**：确认 Python 3 可用，安装 `requirements.txt` 里的 Pillow / NumPy / SciPy，并确认 ffmpeg 可用（没有就按系统给出安装办法：macOS `brew install ffmpeg`，Ubuntu/Debian `sudo apt install ffmpeg`，Windows 用 `winget install ffmpeg`）。
3. **切分参考图**：运行切分脚本得到正面、左侧面、背面三张，打开检查切得对不对（人物没被切半、顺序没错）。
4. **生成环绕视频**：按 [prompts/muse-orbit-video.md](prompts/muse-orbit-video.md) 把模板里的角色信息换成你的角色，传入三张参考图生成约 7 秒竖版视频；生成后按该文件的检查清单逐项核（整圈、首尾闭环、脸和服装稳定、纯灰底、鞋尖入镜），不合格就改提示词重生成，不要将就抽帧。视频服务繁忙时等几分钟重试，不要连环提交。
5. **抽帧抠图并检查**：抽 72 帧后抽查正面、侧面、背面几帧：透明底干净、衣服没有破洞、边缘没有灰边残留。
6. **打包交付**：生成单文件 HTML 和八视角预览图，把 HTML 发给你打开试拖（左右旋转、放大后上下看头脚、滚轮缩放），并说明成品文件位置。想发到网上时，再把帧转 WebP 打包，体积约为 PNG 版五分之一，适合 GitHub Pages。

常见卡点：

| 现象 | 处理 |
|---|---|
| 四视图不是等宽四格，切分错位 | 先把四视图裁成等宽四格再切，或直接提供正/侧/背三张单图跳过切分 |
| 视频里人物走动、摆姿或转不满一圈 | 提示词里加重「人物静止、只有镜头环绕、首尾同为正面」，重生成 |
| 背景不是纯灰、带场景或水印 | 重生成；抠图只适用于均匀灰底，复杂背景会留残影 |
| 抠图后衣服破洞或留灰边 | 多半是服装颜色接近背景灰；换深浅对比更强的背景要求重生成，或逐帧检查后局部修补 |
| 转台方向反了 | 帧序与约定相反，把帧文件按相反顺序重命名后重新打包 |
| HTML 太大打不开 | 帧转 WebP（质量 90）重新打包，或抽帧时减小 `--width/--height` |

## 技术路线（4 步）

1. **准备参考图**：一张四视图定妆图（脸部特写 / 正面 / 侧面 / 背面），切成单张。没有四视图时至少要有正面全身图，但背面服装只能靠模型猜，效果打折。
2. **Muse 生成环绕视频**：把正面、侧面、背面三张作为参考图，人物站姿静止，镜头匀速水平环绕一整圈，纯中性灰背景，竖版全身，首尾同为正面。提示词模板见 [prompts/muse-orbit-video.md](prompts/muse-orbit-video.md)。
3. **抽帧抠图**：从视频均匀抽 72 帧，按灰底色差抠成透明 PNG（背景与边框连通判定，缎面高光不误抠，地面阴影自动清除）。
4. **打包展示页**：72 帧 Base64 内嵌成单文件离线 HTML，Canvas 按角度查表绘制，左右拖动旋转（或拖底部球形控制的球体无限转，红点指示当前方向，正面在球心、背面变淡）、上下拖动（或「上下移动」滑杆、方向键）平移看放大后的头脚、滚轮/双指缩放、浅深舞台切换、「回到正面」一键复位（双击人物亦可）。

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
python3 tools/split_four_view.py --input four-view.webp --output refs/ --name 角色名

# 2) 在 Muse 里用 refs/ 的正面、左侧面、背面三张参考图生成环绕视频
#    提示词见 prompts/muse-orbit-video.md，成片存为 orbit.mp4

# 3) 抽 72 帧并抠成透明 PNG
python3 tools/extract_and_matte.py --video orbit.mp4 --output frames/

# 4) 打包单文件离线 HTML
python3 tools/pack_turntable.py --frames frames/ --output turntable.html --title "角色名 · 360° 转台"

# 可选：生成八视角预览拼图（入库图库 / README 展示）
python3 tools/make_preview.py --frames frames/ --output preview.webp
```

## 素材约定

- 帧命名 `orbit_000.png` … `orbit_071.png`，同尺寸、8 位直通透明度 RGBA PNG。
- 打包器也接受 WebP 帧（`orbit_000.webp` …）：质量 90 时成品约为 PNG 版的五分之一，适合 GitHub Pages 等网页展示；本地离线收藏可用 PNG 原帧。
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
| `docs/beginner-pack-ai-pose-gallery.md` | 新手包：用 ai-pose-gallery 选人选动作做第一个转台 |
| `tools/matte_rembg.py` | 浅发色等灰底抠图翻车时的备用抠图 |
| `AGENTS.md` | 给 AI 助手的工程指南 |
| `assets/`、`release/`、`audits/`、`provenance/`、`edge-matte/`、`tools/export_html.py`、`docs/` 里的预览图 | **fork 上游仓库带过来的历史文件**（含一张定妆图、一段展示视频和旧抠图实验），不是本项目的示例素材，带做第一个成品时不要拿它们当输入，忽略即可 |

实证：纯豆包云端也能跑通全流程（莫清寒 · P018，含额度消耗明细）：[docs/evidence/doubao-cloud-run.md](docs/evidence/doubao-cloud-run.md)。

## 支持这个项目

原版角色转台要在本地跑 ComfyUI + 视频生成模型，需要大显存显卡。我只有一台办公笔记本，跑不动，所以 fork 了原项目，把环绕视频生成迁移到 Muse 上——抽帧、抠图、打包全是本地小脚本。没有显卡的人，现在也能做出能拖着转的 360° 角色转台。

但 Muse 免费版限制了视频生成条数和分辨率：次数有限，分辨率只有 720×1280，放大变糊，试错成本很高。展厅里的 5 个角色是我目前能做到的初步验证，再往下研究就被额度卡住了。

你的赞助会直接变成：
- **多角度变化**：不止水平 360°，增加俯仰角度的球形视角
- **高清化**：更高分辨率生成 + 超分，解决放大变糊
- **人物小规模活动**：眨眼、呼吸、发丝衣摆微动，让转台活起来
- **多语言国际化**：展厅已支持中英文切换（默认按浏览器语言），下一步把新手包和转台页面说明也译完，海外用户也能直接上手
- **更多角色展示**：持续扩充展厅，验证更多姿势和服装

欢迎在 Ko-fi 支持：https://ko-fi.com/roysanada 。每一项进展都会公开在展厅和本仓库。

## 许可

MIT。代码按 MIT 使用；仓库里 fork 上游带过来的历史图片和视频仅作留档，不代表本项目示例，请使用自己的角色图做转台。
