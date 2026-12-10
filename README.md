# Vibe Reel (`vibe-reel`)

一套可长期维护、可扩展的 **Agent 纯代码宣传片与短视频制作 Skill 仓库**。

它把你的前端页面、SVG / Canvas / WebGL2 动效与真实 Web UI 直接变成视频渲染引擎，通过 **「音频先行卡节拍 → 确定性时间函数逐帧渲染 → 零落盘管道压制 60fps MP4」** 的工作流，让 AI Agent 能够端到端制作产品宣传片、功能演示片、竖屏短视频和高清封面。

> **在线交互演示馆（GitHub Pages）**：[https://iheytang.github.io/vibe-reel/](https://iheytang.github.io/vibe-reel/)
> 支持直接在线播放、时间轴逐帧拖拽、`0.5× / 1× / 1.5×` 倍速、以及 **`16:9 横屏 ↔ 9:16 竖屏`** 一键切换预览！

## 动效模版预览（Motion Recipes Gallery）

| 动效预览 | 模版与场景 | 在线交互 / 源码 |
| :---: | :--- | :--- |
| <img src="./examples/motion-recipes/previews/01-elastic-dot-intro.gif" width="240" alt="01 Elastic Dot Intro" /> | **01 · 墨滴弹跳 + 棱镜光环开场**<br/>黄金前 4 秒点火开场，Squash & Stretch + 棱镜光圈徽标 + 双光环推进。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#01-elastic-dot-intro)<br/>[查看源码](./examples/motion-recipes/01-elastic-dot-intro.html) |
| <img src="./examples/motion-recipes/previews/02-beat-flashcut.gif" width="240" alt="02 Beat Flash-Cut" /> | **02 · 踩点高频闪切秀**<br/>120 BPM 锁死居中锚点，6 套原创矢量主题 + 节拍脉冲环 + 超大水印联动。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#02-beat-flashcut)<br/>[查看源码](./examples/motion-recipes/02-beat-flashcut.html) |
| <img src="./examples/motion-recipes/previews/03-morph-and-hud.gif" width="240" alt="03 Morph & HUD" /> | **03 · 实时参数形变 + 仪表盘联动**<br/>三次缓动插值 + 蓝图标尺 + RGB 渐变同步 + 等宽数字 `tnum` 滑块联动。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#03-morph-and-hud)<br/>[查看源码](./examples/motion-recipes/03-morph-and-hud.html) |
| <img src="./examples/motion-recipes/previews/04-bento-stagger.gif" width="240" alt="04 Bento Stagger" /> | **04 · 错峰 Bento 画廊 + 聚光灯扫光**<br/>核心能力矩阵错峰弹出 + 扫光高光 + 节拍微抬 + 底部光谱色带波浪。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#04-bento-stagger)<br/>[查看源码](./examples/motion-recipes/04-bento-stagger.html) |
| <img src="./examples/motion-recipes/previews/05-cursor-interact.gif" width="240" alt="05 Cursor Interact" /> | **05 · 光标巡航 + 3D 光学磁吸三连击**<br/>极坐标巡航 + 3D 光学核心磁吸倾角跟随 + 双层涟漪与三连击火花爆发。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#05-cursor-interact)<br/>[查看源码](./examples/motion-recipes/05-cursor-interact.html) |
| <img src="./examples/motion-recipes/previews/06-mosaic-finale.gif" width="240" alt="06 Mosaic Finale" /> | **06 · 15 格视觉海报合集墙收束**<br/>15 张原创几何模块卡对角波浪入场 + 径向飞散聚焦主标（竖屏自动切 `3×5`）。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#06-mosaic-finale)<br/>[查看源码](./examples/motion-recipes/06-mosaic-finale.html) |

## 核心能力

- **声音系统（Voiceover + 原创 BGM + 定制 SFX）**
  - 支持 `edge-tts`（神经网络多语种人声）、macOS `say` 离线兜底，并预留 Gemini TTS / ElevenLabs / CosyVoice 等扩展接口；
  - 纯 Python + NumPy 合成无版权原创分轨 BGM（鼓组、贝斯、电钢和弦、马林巴琶音、合成 Pad、过渡 Riser）；
  - 逐帧对齐的定制音效（`boing` / `pop` / `click` / `whoosh` / `sparkle`）+ 人声自动闪避（Sidechain Ducking）+ `-14 LUFS` 响度母带。
- **动效系统（真引擎 + 数学曲线 + 实景 UI 锁帧录制）**
  - 内置 6 套可直接在线交互预览、也支持独立打开或直接离线出片的通用动效范式；
  - 虚拟 `requestAnimationFrame` 时钟录制脚本，60fps 无抖动录制真实 React/Vue/WebGL2 应用操作；
  - 解决无头 Chrome 软件 WebGL2 渲染与安全上下文（`127.0.0.1` 本地路由拦截）等工程坑点。
- **编配与多端排版（16:9 / 9:16 / 3:4）**
  - 完整记录抖音 / 小红书 / 视频号 / B站 / YouTube 的安全区、字幕区、封面比例与节奏模板；
  - 预置多套视觉配色方案与可复用起手工程模板。

## 目录结构

```text
vibe-reel/
├── index.html                        # 在线交互式动效演示馆（GitHub Pages 入口）
├── SKILL.md                          # Agent 入口总纲（渐进式披露索引）
├── README.md                         # 仓库说明、动效预览画廊与扩展规范
├── .github/workflows/pages.yml       # GitHub Pages 自动部署工作流
├── references/                       # 7 份专题参考手册（按需加载）
│   ├── 01-pipeline-architecture.md   # 总体流水线架构与设计原则
│   ├── 02-audio-voiceover.md         # 配音方案、文案节奏与人声精修
│   ├── 03-audio-bgm-sfx.md           # 程序化 BGM 编曲、SFX 合成与混音闪避
│   ├── 04-motion-design-system.md    # 缓动/弹簧物理、黄金前 3 秒与动效编导
│   ├── 05-layout-and-composition.md  # 多比例构图、安全区、字幕与排版系统
│   ├── 06-ui-capture-and-webgl.md    # 实景 UI 虚拟时钟录制与无头 WebGL2
│   └── 07-publishing-and-qa.md       # 编码标准、视觉核验、封面与社媒发布包
├── scripts/                          # 参数化可直接运行的核心脚本
│   ├── tts_generate.py               # 分段配音生成 + 去静音 + 时长测量
│   ├── audio_synth.py                # 120 BPM 分轨 BGM + SFX + 自动闪避混音器
│   ├── capture_webapp.mjs            # 60fps 确定性 Web UI 自动化录制器
│   ├── render_video.mjs              # Playwright -> CDP -> FFmpeg 零落盘渲染器
│   ├── build_previews.mjs            # 动效模版预览 GIF 自动批量生成器
│   └── qa_inspect.sh                 # 成片流参数校验 + 抽帧网格核验工具
├── examples/                         # 动效配方示例与起手项目模板
│   ├── motion-recipes/               # 动效清单 manifest.json + 独立 HTML 配方 + 预览 GIF
│   └── project-starter/              # 最小可运行项目骨架（timeline + stage）
└── resources/                        # 可热插拔的数据资产包
    ├── palettes.json                 # 配色与视觉系统预设
    ├── chord-progressions.json       # 音乐风格/和弦进行/琶音配置
    └── safe-zones.json               # 各主流平台像素安全区规范
```

## 安装到 Agent（Antigravity / Claude Code / Codex / Cursor）

### 方式 1：全局软链接（推荐，改仓库即时生效）

```sh
git clone https://github.com/iHeyTang/vibe-reel.git
mkdir -p ~/.agents/skills
ln -s "$(pwd)/vibe-reel" ~/.agents/skills/vibe-reel
```

### 方式 2：单项目接入

在任意项目的 `.agents/skills/` 下创建软链接或作为 Git Submodule 引入：

```sh
mkdir -p .agents/skills
ln -s /path/to/vibe-reel .agents/skills/vibe-reel
```

## 本地打开在线演示馆

```sh
python3 -m http.server 8080
# 浏览器访问 http://localhost:8080/
```

## 运行依赖

- **Node.js** `>= 20` + **Playwright**（推荐使用本机 Chrome channel）
- **Python 3** + **NumPy**（程序化音频合成）
- **FFmpeg / ffprobe**（视频管道压制、GIF 调色板生成、人声处理与抽帧 QA）
- **配音引擎（任选其一）**：`uvx --with edge-tts`（免费高质量神经网络语音，推荐）、macOS `say`（纯离线兜底）、或自行扩展 Gemini TTS / ElevenLabs / CosyVoice

## 长期维护与扩展指南

仓库刻意按「知识手册 / 执行脚本 / 动效配方 / 数据预设」四层解耦，后续扩展互不干扰：

1. **沉淀新动效（自动接入在线演示馆 + README 预览）**：
   - 在 `examples/motion-recipes/` 新增独立 `.html`（实现 `window.__renderTime(t)`、支持 `?embed=1` 受控协议与 `16:9 / 9:16` 响应式样式）；
   - 在 `examples/motion-recipes/manifest.json` 追加一条元数据（演示馆会自动识别并展示）；
   - 运行 `node scripts/build_previews.mjs --id <your-recipe-id>` 自动渲染轻量动图到 `examples/motion-recipes/previews/`，再推送至 `main` 即可自动更新 GitHub Pages。
2. **新增音乐风格**：在 `resources/chord-progressions.json` 新增曲风预设（如 `lofi-chill`、`cyber-synth`、`minimal-pluck`），必要时在 `scripts/audio_synth.py` 补充新音色生成器。
3. **接入新配音源**：在 `scripts/tts_generate.py` 新增 provider 函数，并在 `references/02-audio-voiceover.md` 补充参数说明。
4. **沉淀新平台规范**：在 `resources/safe-zones.json` 与 `references/05-layout-and-composition.md` 追加平台分辨率、遮挡区和封面尺寸。
