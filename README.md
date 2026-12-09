# Vibe Reel (`vibe-reel`)

一套可长期维护、可扩展的 **Agent 纯代码宣传片与短视频制作 Skill 仓库**。

它把你的前端页面、SVG / Canvas / WebGL2 动效与真实 Web UI 直接变成视频渲染引擎，通过 **「音频先行卡节拍 → 确定性时间函数逐帧渲染 → 零落盘管道压制 60fps MP4」** 的工作流，让 AI Agent 能够端到端制作产品宣传片、功能演示片、竖屏短视频和高清封面。

## 核心能力

- **声音系统（Voiceover + 原创 BGM + 定制 SFX）**
  - 支持 `edge-tts`（神经网络多语种人声）、macOS `say` 离线兜底，并预留 Gemini TTS / ElevenLabs / CosyVoice 等扩展接口；
  - 纯 Python + NumPy 合成无版权原创分轨 BGM（鼓组、贝斯、电钢和弦、马林巴琶音、合成 Pad、过渡 Riser）；
  - 逐帧对齐的定制音效（`boing` / `pop` / `click` / `whoosh` / `sparkle`）+ 人声自动闪避（Sidechain Ducking）+ `-14 LUFS` 响度母带。
- **动效系统（真引擎 + 数学曲线 + 实景 UI 锁帧录制）**
  - 内置 6 套可直接打开浏览器预览的通用动效范式（墨滴弹跳开场、高留存闪切、参数形变联动、错峰卡片 Bento、光标/触控互动连击、多格合集墙收束）；
  - 虚拟 `requestAnimationFrame` 时钟录制脚本，60fps 无抖动录制真实 React/Vue/WebGL2 应用操作；
  - 解决无头 Chrome 软件 WebGL2 渲染与安全上下文（`127.0.0.1` 本地路由拦截）等工程坑点。
- **编配与多端排版（16:9 / 9:16 / 3:4）**
  - 完整记录抖音 / 小红书 / 视频号 / B站 / YouTube 的安全区、字幕区、封面比例与节奏模板；
  - 预置多套视觉配色方案与可复用起手工程模板。

## 目录结构

```text
vibe-reel/
├── SKILL.md                          # Agent 入口总纲（渐进式披露索引）
├── README.md                         # 仓库说明、安装方式与扩展规范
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
│   └── qa_inspect.sh                 # 成片流参数校验 + 抽帧网格核验工具
├── examples/                         # 动效配方示例与起手项目模板
│   ├── motion-recipes/               # 6 个独立可运行的动效范式 HTML 示例
│   └── project-starter/              # 最小可运行项目骨架（timeline + stage）
└── resources/                        # 可热插拔的数据资产包
    ├── palettes.json                 # 配色与视觉系统预设
    ├── chord-progressions.json       # 音乐风格/和弦进行/琶音配置
    └── safe-zones.json               # 各主流平台像素安全区规范
```

## 安装到 Agent（Antigravity / Claude Code / Codex / Cursor）

### 方式 1：全局软链接（推荐，改仓库即时生效）

```sh
mkdir -p ~/.agents/skills
ln -s /Users/zhangdehui/Documents/CodeRepo/vibe-reel ~/.agents/skills/vibe-reel
```

### 方式 2：单项目接入

在任意项目的 `.agents/skills/` 下创建软链接或作为 Git Submodule 引入：

```sh
mkdir -p .agents/skills
ln -s /Users/zhangdehui/Documents/CodeRepo/vibe-reel .agents/skills/vibe-reel
```

## 运行依赖

- **Node.js** `>= 20` + **Playwright**（推荐使用本机 Chrome channel）
- **Python 3** + **NumPy**（程序化音频合成）
- **FFmpeg / ffprobe**（视频管道压制、人声处理、响度标准化与抽帧 QA）
- **配音引擎（任选其一）**：`uvx --with edge-tts`（免费高质量神经网络语音，推荐）、macOS `say`（纯离线兜底）、或自行扩展 Gemini TTS / ElevenLabs / CosyVoice

## 长期维护与扩展指南

仓库刻意按「知识手册 / 执行脚本 / 动效配方 / 数据预设」四层解耦，后续扩展互不干扰：

1. **沉淀新动效**：在 `examples/motion-recipes/` 新增独立 `.html`（需实现 `window.__renderTime(t)` 并自带浏览器预览滑块），登记到 `examples/motion-recipes/README.md`。
2. **新增音乐风格**：在 `resources/chord-progressions.json` 新增曲风预设（如 `lofi-chill`、`cyber-synth`、`minimal-pluck`），必要时在 `scripts/audio_synth.py` 补充新音色生成器。
3. **接入新配音源**：在 `scripts/tts_generate.py` 新增 provider 函数，并在 `references/02-audio-voiceover.md` 补充参数说明。
4. **沉淀新平台规范**：在 `resources/safe-zones.json` 与 `references/05-layout-and-composition.md` 追加平台分辨率、遮挡区和封面尺寸。
