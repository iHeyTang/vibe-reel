# Vibe Reel (`vibe-reel`)

一套可长期维护、可扩展的 **Agent 纯代码宣传片与短视频制作 Skill 仓库**。

它把你的前端页面、SVG / Canvas / WebGL2 动效与真实 Web UI 直接变成视频渲染引擎，通过 **「音频先行卡节拍 → 确定性时间函数逐帧渲染 → 零落盘管道压制 60fps MP4」** 的工作流，让 AI Agent 能够端到端制作产品宣传片、功能演示片、竖屏短视频和高清封面。

> **在线交互演示馆（GitHub Pages）**：[https://iheytang.github.io/vibe-reel/](https://iheytang.github.io/vibe-reel/)
> 支持直接在线播放、时间轴逐帧拖拽、`0.5× / 1× / 1.5×` 倍速、**`16:9 横屏 ↔ 9:16 竖屏`** 一键切换，以及 **4 套美术皮肤（浅纸工坊 / 暗黑极客 / 暖调杂志 / 潮流多巴胺）实时换肤**，直观验证「动效骨架与视觉风格完全解耦」。

## 动效模版预览（35 套独立原子动效、整屏转场与物理内核示范 · Motion Recipes Gallery）

> **原子独立性 & 动效皮肤解耦原则**：每一个动效模版只专注做好**一种**独立动效，且全部接入 [theme.js](./examples/motion-recipes/theme.js) 支持 4 套截然不同的美术皮肤实时切换，不绑死任何单一风格。

| 动效预览 | 独立模版与场景 | 在线交互 / 源码 |
| :---: | :--- | :--- |
| <img src="./examples/motion-recipes/previews/01-elastic-dot-intro.gif" width="240" alt="01 Elastic Dot Intro" /> | **01 · 墨滴弹跳入场**（`2.6s`）<br/>重力下落 → 面积守恒微压缓冲 + 双层水波纹 → 弹起绽放徽标与标题。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#01-elastic-dot-intro)<br/>[查看源码](./examples/motion-recipes/01-elastic-dot-intro.html) |
| <img src="./examples/motion-recipes/previews/02-beat-flashcut.gif" width="240" alt="02 Beat Flash-Cut" /> | **02 · 踩点高频闪切**（`3.0s`）<br/>120 BPM 锁死居中锚点，6 套原创矢量主题 + 节拍脉冲环 + 超大水印联动。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#02-beat-flashcut)<br/>[查看源码](./examples/motion-recipes/02-beat-flashcut.html) |
| <img src="./examples/motion-recipes/previews/03-morph-and-hud.gif" width="240" alt="03 Morph & HUD" /> | **03 · 参数实时形变**（`5.0s`）<br/>三次缓动插值 + 蓝图标尺 + RGB 渐变同步 + 等宽数字 `tnum` 滑块联动。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#03-morph-and-hud)<br/>[查看源码](./examples/motion-recipes/03-morph-and-hud.html) |
| <img src="./examples/motion-recipes/previews/04-bento-stagger.gif" width="240" alt="04 Bento Stagger" /> | **04 · Bento 错峰入场**（`2.6s`）<br/>5 张能力卡按 `easeOutBack` 弹性错峰入场并稳态定格（竖屏自动 `2+2+1`）。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#04-bento-stagger)<br/>[查看源码](./examples/motion-recipes/04-bento-stagger.html) |
| <img src="./examples/motion-recipes/previews/05-cursor-interact.gif" width="240" alt="05 3D Spatial Parallax Card" /> | **05 · 3D 空间视差卡片**（`3.6s`）<br/>指针巡航驱动 3D 透视倾角、三层 Z 轴景深视差位移、斜向镜面扫光与动态投影。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#05-cursor-interact)<br/>[查看源码](./examples/motion-recipes/05-cursor-interact.html) |
| <img src="./examples/motion-recipes/previews/06-mosaic-finale.gif" width="240" alt="06 Mosaic Diagonal Wave" /> | **06 · 15 格对角波浪墙**（`3.0s`）<br/>15 张矢量模块海报对角波浪入场 + 120 BPM 交替呼吸律动（竖屏 `3×5`）。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#06-mosaic-finale)<br/>[查看源码](./examples/motion-recipes/06-mosaic-finale.html) |
| <img src="./examples/motion-recipes/previews/07-halo-zoom-burst.gif" width="240" alt="07 Orbital Halo Zoom Burst" /> | **07 · 星芒光环蓄力推进**（`2.6s`）<br/>三层反向轨道光环 + 放射光线点亮蓄力 → 镜头顺滑推进切入下一幕。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#07-halo-zoom-burst)<br/>[查看源码](./examples/motion-recipes/07-halo-zoom-burst.html) |
| <img src="./examples/motion-recipes/previews/08-tap-combo-burst.gif" width="240" alt="08 Tap Combo Burst" /> | **08 · 点击涟漪弹性连击**（`2.4s`）<br/>克制弹性按压反馈 + 双层声波涟漪 + `1× → 3×` 进度点与火花爆发。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#08-tap-combo-burst)<br/>[查看源码](./examples/motion-recipes/08-tap-combo-burst.html) |
| <img src="./examples/motion-recipes/previews/09-radial-focus-outro.gif" width="240" alt="09 Radial Focus Outro" /> | **09 · 径向飞散主标收束**（`2.4s`）<br/>从 15 格满墙出发，外围 14 卡径向飞散退场，聚焦中央主标与片尾落款。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#09-radial-focus-outro)<br/>[查看源码](./examples/motion-recipes/09-radial-focus-outro.html) |
| <img src="./examples/motion-recipes/previews/10-spotlight-sweep.gif" width="240" alt="10 Beat Spotlight Sweep" /> | **10 · 聚光灯节拍扫光**（`2.5s`）<br/>已就位卡片阵列按 120 BPM 逐卡点亮边框、斜向高光扫过与弹性微抬。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#10-spotlight-sweep)<br/>[查看源码](./examples/motion-recipes/10-spotlight-sweep.html) |
| <img src="./examples/motion-recipes/previews/11-kinetic-blur-text.gif" width="240" alt="11 Kinetic Blur Text" /> | **11 · 动能文字模糊揭示**（`3.2s`）<br/>逐词从高斯模糊上浮清晰定格 + 核心关键词渐变下划线笔刷扫过。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#11-kinetic-blur-text)<br/>[查看源码](./examples/motion-recipes/11-kinetic-blur-text.html) |
| <img src="./examples/motion-recipes/previews/12-odometer-number-flow.gif" width="240" alt="12 Odometer Number Flow" /> | **12 · 逐位滚动数据指标卡**（`3.2s`）<br/>真实纵列数字滚轮逐位滚动（`60 FPS / 10.4× / 18+`）+ 渐变进度条同步拉满。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#12-odometer-number-flow)<br/>[查看源码](./examples/motion-recipes/12-odometer-number-flow.html) |
| <img src="./examples/motion-recipes/previews/13-dynamic-island-morph.gif" width="240" alt="13 Dynamic Island Morph" /> | **13 · 灵动岛状态融合**（`4.2s`）<br/>单容器阻尼弹簧变形：待机胶囊 → 实时压制大卡 → 绿色勾选完成提示。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#13-dynamic-island-morph)<br/>[查看源码](./examples/motion-recipes/13-dynamic-island-morph.html) |
| <img src="./examples/motion-recipes/previews/14-animated-flow-beam.gif" width="240" alt="14 Animated Flow Beam" /> | **14 · 节点数据流与边框流光**（`3.2s`）<br/>贝塞尔脉冲光束串联输入/输出节点，中心引擎自带环绕彗星 Border Beam。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#14-animated-flow-beam)<br/>[查看源码](./examples/motion-recipes/14-animated-flow-beam.html) |
| <img src="./examples/motion-recipes/previews/15-before-after-wipe.gif" width="240" alt="15 Before After Wipe" /> | **15 · 对比拉帘揭幕**（`3.6s`）<br/>线框草稿 vs 高光成片像素对齐，纯 `clip-path` 零重排拉帘揭示升级对比。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#15-before-after-wipe)<br/>[查看源码](./examples/motion-recipes/15-before-after-wipe.html) |
| <img src="./examples/motion-recipes/previews/16-dual-marquee-wall.gif" width="240" alt="16 Dual Marquee Wall" /> | **16 · 双排反向无限跑马灯**（`4.0s`）<br/>12 张能力卡双排反向精准无缝循环，边缘渐隐遮罩拉满信息密度。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#16-dual-marquee-wall)<br/>[查看源码](./examples/motion-recipes/16-dual-marquee-wall.html) |
| <img src="./examples/motion-recipes/previews/17-magic-code-stream.gif" width="240" alt="17 Magic Code Stream" /> | **17 · 代码演进与终端流**（`4.0s`）<br/>类 `shiki-magic-move` 行间丝滑推开插入新代码 + 底部终端 60fps 渲染进度流。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#17-magic-code-stream)<br/>[查看源码](./examples/motion-recipes/17-magic-code-stream.html) |
| <img src="./examples/motion-recipes/previews/18-karaoke-captions.gif" width="240" alt="18 Karaoke Captions" /> | **18 · 节拍卡拉 OK 字幕**（`3.6s`）<br/>直接消费 `tts_generate.py` 词级时间戳 JSON，渐变高亮胶囊丝滑逐词滑移。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#18-karaoke-captions)<br/>[查看源码](./examples/motion-recipes/18-karaoke-captions.html) |
| <img src="./examples/motion-recipes/previews/19-iris-portal-wipe.gif" width="240" alt="19 Iris Portal Wipe" /> | **19 · 光圈传送门转场**（`3.2s`）<br/>整屏 A→B 转场：点击焦点瞬间发射 `clip-path: circle()` 圆形传送门 + 发光前沿环。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#19-iris-portal-wipe)<br/>[查看源码](./examples/motion-recipes/19-iris-portal-wipe.html) |
| <img src="./examples/motion-recipes/previews/20-match-cut-zoom.gif" width="240" alt="20 Match-Cut Portal Zoom" /> | **20 · 一镜到底穿屏转场**（`3.4s`）<br/>整屏 A→B 转场：锁定焦点卡片同步推进放大，圆角归零直接展开为满屏下一幕。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#20-match-cut-zoom)<br/>[查看源码](./examples/motion-recipes/20-match-cut-zoom.html) |
| <img src="./examples/motion-recipes/previews/21-whip-pan-blur.gif" width="240" alt="21 Whip-Pan Directional Blur" /> | **21 · 高速甩镜动态模糊**（`3.0s`）<br/>整屏 A→B 转场：速度曲线实时驱动 SVG 水平动态模糊 + 动量拉伸过冲定格。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#21-whip-pan-blur)<br/>[查看源码](./examples/motion-recipes/21-whip-pan-blur.html) |
| <img src="./examples/motion-recipes/previews/22-louver-blinds-wipe.gif" width="240" alt="22 Staggered Louver Wipe" /> | **22 · 错峰百叶窗划屏**（`3.2s`）<br/>整屏 A→B 转场：7 条微重叠等宽条带错峰阶梯掀幕 + 边缘金属流光同步扫过。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#22-louver-blinds-wipe)<br/>[查看源码](./examples/motion-recipes/22-louver-blinds-wipe.html) |
| <img src="./examples/motion-recipes/previews/23-cube-prism-flip.gif" width="240" alt="23 3D Cube Prism Flip" /> | **23 · 3D 立方体空间翻转**（`3.2s`）<br/>整屏 A→B 转场：真 3D 立方体 90° 旋转与物理面光衰减，竖屏自动切为上下翻折。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#23-cube-prism-flip)<br/>[查看源码](./examples/motion-recipes/23-cube-prism-flip.html) |
| <img src="./examples/motion-recipes/previews/24-glitch-rgb-cut.gif" width="240" alt="24 Glitch Slice RGB Cut" /> | **24 · 故障切片色散快切**（`3.0s`）<br/>整屏 A→B 转场：确定性伪随机 6 切片错位 + RGB 红青色散脉冲 + 2 帧闪白硬切。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#24-glitch-rgb-cut)<br/>[查看源码](./examples/motion-recipes/24-glitch-rgb-cut.html) |
| <img src="./examples/motion-recipes/previews/25-camera-zoom-pan.gif" width="240" alt="25 Screen Studio Camera Zoom & Pan" /> | **25 · 电影感局部推拉聚焦**（`4.2s`）<br/>Screen Studio 风虚拟镜头推进 `1.85×` 锁定点击操作，横移扫过时间轴波形再拉远归位。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#25-camera-zoom-pan)<br/>[查看源码](./examples/motion-recipes/25-camera-zoom-pan.html) |
| <img src="./examples/motion-recipes/previews/26-ai-prompt-stream.gif" width="240" alt="26 AI Prompt Stream" /> | **26 · AI 提示词流式生成**（`4.4s`）<br/>真实打字机输入 → 发送脉冲 → 思考微光骨架 → 逐字流式输出与成果卡片弹出。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#26-ai-prompt-stream)<br/>[查看源码](./examples/motion-recipes/26-ai-prompt-stream.html) |
| <img src="./examples/motion-recipes/previews/27-stacked-card-deck.gif" width="240" alt="27 3D Stacked Card Deck" /> | **27 · 3D 牌堆洗牌切换**（`3.6s`）<br/>顶层卡片弧线旋转落回牌底、后方景深卡组顺滑顶上无缝循环，竖屏观感拉满。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#27-stacked-card-deck)<br/>[查看源码](./examples/motion-recipes/27-stacked-card-deck.html) |
| <img src="./examples/motion-recipes/previews/28-milestone-timeline.gif" width="240" alt="28 Glowing Milestone Timeline" /> | **28 · 发光流程时间轴漫游**（`4.0s`）<br/>发光能量头沿进度轨推进依次点亮 4 步里程碑卡片（竖屏自动转为纵向时间轴）。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#28-milestone-timeline)<br/>[查看源码](./examples/motion-recipes/28-milestone-timeline.html) |
| <img src="./examples/motion-recipes/previews/29-masked-slot-headline.gif" width="240" alt="29 Masked Slot Headline" /> | **29 · 遮罩切出与滚轮标题**（`3.6s`）<br/>瑞士平面风硬切基线遮罩拉出 + 行内关键词老虎机纵列轮播变色。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#29-masked-slot-headline)<br/>[查看源码](./examples/motion-recipes/29-masked-slot-headline.html) |
| <img src="./examples/motion-recipes/previews/30-aurora-grain-backdrop.gif" width="240" alt="30 Aurora Grain Backdrop" /> | **30 · 流体极光与电影颗粒底纹**（`4.0s`）<br/>四重闭合利萨如轨道极光渐变 + SVG 胶片颗粒抗 H.264 压制色带，万能氛围垫底。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#30-aurora-grain-backdrop)<br/>[查看源码](./examples/motion-recipes/30-aurora-grain-backdrop.html) |
| <img src="./examples/motion-recipes/previews/31-cinematic-cta-outro.gif" width="240" alt="31 Cinematic CTA Outro" /> | **31 · 商业收口与指令尾板**（`3.6s`）<br/>柔光晕绽放 + 品牌徽标与标题锁版 + 双重扫光 CTA 命令条，商业宣传片终幕收口。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#31-cinematic-cta-outro)<br/>[查看源码](./examples/motion-recipes/31-cinematic-cta-outro.html) |
| <img src="./examples/motion-recipes/previews/32-spring-physics-lab.gif" width="240" alt="32 Physical Spring Solver Lab" /> | **32 · 物理弹簧手感实验室**（`3.6s`）<br/>`motion-core.js` 真二阶弹簧求解器对照：临界阻尼（零过冲）/ 微回弹 / 活力弹 / 过阻尼。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#32-spring-physics-lab)<br/>[查看源码](./examples/motion-recipes/32-spring-physics-lab.html) |
| <img src="./examples/motion-recipes/previews/33-svg-path-flight.gif" width="240" alt="33 SVG Path Flight" /> | **33 · SVG 曲线切线流光飞行**（`3.6s`）<br/>`evolvePath()` 实时描边与彗尾 + `followPath()` 沿贝塞尔曲线自动对齐切线角飞行。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#33-svg-path-flight)<br/>[查看源码](./examples/motion-recipes/33-svg-path-flight.html) |
| <img src="./examples/motion-recipes/previews/34-organic-morph-noise.gif" width="240" alt="34 Organic Noise & OKLCH Morph" /> | **34 · 有机噪点与矢量形态变形**（`4.0s`）<br/>等弧长 SVG 形态变形 + OKLCH 感知色域恒亮过渡 + 确定性噪声粒子与手持微呼吸运镜。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#34-organic-morph-noise)<br/>[查看源码](./examples/motion-recipes/34-organic-morph-noise.html) |
| <img src="./examples/motion-recipes/previews/35-audio-fft-reactive.gif" width="240" alt="35 Radial Acoustic FFT Reactor" /> | **35 · 环形 FFT 声场律动球**（`4.0s`）<br/>直接消费 `audio_synth.py --write-fft` 60fps 频谱 JSON，驱动 48 束环形放射声场、流体波形环与低频脉冲核。 | [▶ 在线演示](https://iheytang.github.io/vibe-reel/#35-audio-fft-reactive)<br/>[查看源码](./examples/motion-recipes/35-audio-fft-reactive.html) |

## 核心能力

- **声音系统（Voiceover + 6 大曲风原创 BGM / 外挂音乐混音 + 定制 SFX）**
  - 支持 `edge-tts`（神经网络多语种人声 + 词级时间戳）、macOS `say` 离线兜底，并预留 Gemini TTS / ElevenLabs / CosyVoice 等扩展接口；
  - 内置 **6 套独立曲风 DSP 编曲引擎**（极简马林巴科技 / 复古合成波 / Future Bass 808 / 摇摆黑胶 Lo-Fi / 电影脉冲弦乐 / 明快流行）+ `--seed` 呼应式主旋律生成，**同时支持 `--bgm-file` 直接外挂任意 MP3/WAV 配乐**（自动跨段循环淡接 + 电平校准）；
  - 逐帧对齐的定制音效（`boing` / `pop` / `click` / `whoosh` / `sparkle`）+ 人声自动闪避（Sidechain Ducking）+ `-14 LUFS` 响度母带 + 60fps 真实 FFT 频谱导出。
- **动效系统（零依赖物理内核 + 整屏转场 + 光学动态模糊 + 实景 UI 锁帧录制）**
  - 内置 35 套独立原子动效、6 套真双幕整屏转场与零依赖物理算法内核 [motion-core.js](./examples/motion-recipes/motion-core.js)（真二阶物理弹簧、OKLCH 感知色域、确定性噪声、SVG 路径切线飞行/变形、FFT 音频频谱），并支持 `render_video.mjs --motion-blur` 电影光学快门动态模糊；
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
├── references/                       # 8 份专题参考手册（按需加载）
│   ├── 01-pipeline-architecture.md   # 总体流水线架构与设计原则
│   ├── 02-audio-voiceover.md         # 配音方案、词级时间戳与人声精修
│   ├── 03-audio-bgm-sfx.md           # 程序化 BGM 编曲、SFX 合成与混音闪避
│   ├── 04-motion-design-system.md    # 缓动/弹簧物理、动效红线与多幕编导
│   ├── 05-layout-and-composition.md  # 多比例构图、安全区、字幕与排版系统
│   ├── 06-ui-capture-and-webgl.md    # 实景 UI 虚拟时钟录制与无头 WebGL2
│   ├── 07-publishing-and-qa.md       # 编码标准、视觉核验、封面与社媒发布包
│   └── 08-scene-transitions.md       # 6 套整屏转场选型与多幕合成器范式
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
