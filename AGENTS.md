# Sprite Turntable（Muse 视频版）· Agent 工程指南

角色转台用 Canvas 根据水平角度选择 72 张透明 PNG 中的一张。环绕视频由 Muse 视频生成（正/侧/背三张参考图锁定），本地脚本负责切分、抽帧抠图、预览拼图与打包。

## 按任务找输入、代码和产物

| 用户想做什么 | 从哪里开始 | 产物或检查方式 |
|---|---|---|
| 了解效果 / 原理 | README.md 与 docs/muse-vs-minimax.md | 说明四步路线；成品 HTML 需本地打包生成 |
| 用自己的角色做转台 | 四视图定妆图 → tools/split_four_view.py 切分 | 正/侧/背三张参考图 |
| 没有角色图，从图库选人选动作 | docs/beginner-pack-ai-pose-gallery.md（新手包全流程） | 选角色卡+动作 → 姿势正面图 → 环绕视频 → 72 帧 → 球形控制转台页，每步发主人确认 |
| 生成环绕视频 | prompts/muse-orbit-video.md 模板，传正/侧/背参考图 | 约 7 秒竖版纯灰底环绕 mp4，按提示词文件里的检查清单逐项核 |
| 抽帧抠图 | tools/extract_and_matte.py --video orbit.mp4 --output frames/；浅发色抠出破洞时改 tools/matte_rembg.py（isnet-anime，需 venv 装 rembg） | 72 张 orbit_000..071.png 透明帧，深色底抽查无破洞残块 |
| 打包展示页 | tools/pack_turntable.py --frames frames/ --output turntable.html | 单文件离线 HTML，左右拖人物或拖球形控制球体旋转（无限拖、红点指示方向）、上下拖平移看头脚、滚轮缩放、「回到正面」复位 |
| 预览拼图 | tools/make_preview.py --frames frames/ --output preview.webp | 八视角拼图 |
| 修改拖动/缩放/背景 | tools/pack_turntable.py 内的 TEMPLATE | 重新打包后检查一整圈、首尾衔接、缩放与上下平移（放大后能看到头和脚） |

## 素材约定

72 张同尺寸 8 位 RGBA PNG（直通透明度），命名 orbit_000.png … orbit_071.png；第 0 帧正面，帧号增大人物朝画面左侧转，约 18 帧左侧面、36 帧背面、54 帧右侧面。打包器支持任意 ≥4 帧。

## 注意

- 生成环节不可复现：发色等细节可能被模型按角色口径微调，定妆口径以原四视图为准，生成后先检查再抽帧。
- 本项目新做的角色素材不进仓库：参考图、环绕视频、72 帧包、成品 HTML 都不提交。仓库里的 assets/、release/、audits/、provenance/、edge-matte/、tools/export_html.py 和 docs/ 预览图是 fork 上游带过来的历史文件，不是示例素材，带用户做第一个成品时忽略，不要拿它们当输入。
- 本版代码为自写实现，不依赖原版仓库的脚本；素材约定与原版互通。
