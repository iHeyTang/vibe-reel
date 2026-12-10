# Motion Recipes (独立原子动效实现库)

每个 `.html` 文件都是**零依赖、单一职责、可独立预览、可接入在线演示馆拖拽时间轴、且同时兼容 `window.__renderTime(t)` 离线 60fps 渲染**的原子动效配方。

> **在线交互预览馆**：[https://iheytang.github.io/vibe-reel/](https://iheytang.github.io/vibe-reel/)（支持分类筛选、**4 套美术皮肤实时切换**、时间轴拖动、倍速与 `16:9 / 9:16` 一键切换）
>
> **原子独立性 & 动效皮肤解耦原则**：每个配方只专注做好**一种**独立动效，并通过共享主题层 [theme.js](./theme.js) 将运动曲线与视觉皮肤解耦（支持 `?theme=studio-paper|obsidian-tech|warm-editorial|dopamine-pop`）。实际制作视频时请直接替换为目标产品的真实品牌资产与视觉语言。

| 预览动图 | 独立动效与文件 | 分类 / 时长 | 核心技巧 | 在线演示 |
| :---: | :--- | :---: | :--- | :---: |
| ![01-elastic-dot-intro](./previews/01-elastic-dot-intro.gif) | [01-elastic-dot-intro.html](./01-elastic-dot-intro.html)<br/>墨滴弹跳入场 | 入场转场 · `2.6s` | 面积守恒微压缓冲、地面双波纹、`springPop` 徽标定格 | [▶ 演示](https://iheytang.github.io/vibe-reel/#01-elastic-dot-intro) |
| ![02-beat-flashcut](./previews/02-beat-flashcut.gif) | [02-beat-flashcut.html](./02-beat-flashcut.html)<br/>踩点高频闪切 | 节奏闪切 · `3.0s` | 居中锚点锁死、6 套原创矢量主题、节拍脉冲环与水印联动 | [▶ 演示](https://iheytang.github.io/vibe-reel/#02-beat-flashcut) |
| ![03-morph-and-hud](./previews/03-morph-and-hud.gif) | [03-morph-and-hud.html](./03-morph-and-hud.html)<br/>参数实时形变 | 矩阵演示 · `5.0s` | 三次缓动插值、蓝图标尺、RGB 渐变插值、等宽数字 `tnum` | [▶ 演示](https://iheytang.github.io/vibe-reel/#03-morph-and-hud) |
| ![04-bento-stagger](./previews/04-bento-stagger.gif) | [04-bento-stagger.html](./04-bento-stagger.html)<br/>Bento 错峰入场 | 矩阵演示 · `2.6s` | Stagger 错峰、`easeOutBack` 弹性出场、竖屏自动 `2+2+1` | [▶ 演示](https://iheytang.github.io/vibe-reel/#04-bento-stagger) |
| ![05-cursor-interact](./previews/05-cursor-interact.gif) | [05-cursor-interact.html](./05-cursor-interact.html)<br/>3D 空间视差卡片 | 交互体验 · `3.6s` | 三层 Z 轴景深视差、3D 透视倾角、斜向镜面扫光与动态投影 | [▶ 演示](https://iheytang.github.io/vibe-reel/#05-cursor-interact) |
| ![06-mosaic-finale](./previews/06-mosaic-finale.gif) | [06-mosaic-finale.html](./06-mosaic-finale.html)<br/>15 格对角波浪墙 | 合集收尾 · `3.0s` | 对角线延迟 `(col+row)*0.075s`、交替节拍呼吸、竖屏 `3×5` | [▶ 演示](https://iheytang.github.io/vibe-reel/#06-mosaic-finale) |
| ![07-halo-zoom-burst](./previews/07-halo-zoom-burst.gif) | [07-halo-zoom-burst.html](./07-halo-zoom-burst.html)<br/>星芒光环蓄力推进 | 入场转场 · `2.6s` | 三层反向轨道光环、放射光线、光圈旋转 + 镜头推进转场 | [▶ 演示](https://iheytang.github.io/vibe-reel/#07-halo-zoom-burst) |
| ![08-tap-combo-burst](./previews/08-tap-combo-burst.gif) | [08-tap-combo-burst.html](./08-tap-combo-burst.html)<br/>点击涟漪弹性连击 | 交互体验 · `2.4s` | 克制弹性按压回弹、双层声波涟漪、`1×→3×` 火花爆发 | [▶ 演示](https://iheytang.github.io/vibe-reel/#08-tap-combo-burst) |
| ![09-radial-focus-outro](./previews/09-radial-focus-outro.gif) | [09-radial-focus-outro.html](./09-radial-focus-outro.html)<br/>径向飞散主标收束 | 合集收尾 · `2.4s` | 外围 14 卡径向飞散退场、中央主标放大聚焦与片尾落款 | [▶ 演示](https://iheytang.github.io/vibe-reel/#09-radial-focus-outro) |
| ![10-spotlight-sweep](./previews/10-spotlight-sweep.gif) | [10-spotlight-sweep.html](./10-spotlight-sweep.html)<br/>聚光灯节拍扫光 | 矩阵演示 · `2.5s` | 120 BPM 逐卡高亮、斜向高光带扫过、节拍微抬与进度指示 | [▶ 演示](https://iheytang.github.io/vibe-reel/#10-spotlight-sweep) |
| ![11-kinetic-blur-text](./previews/11-kinetic-blur-text.gif) | [11-kinetic-blur-text.html](./11-kinetic-blur-text.html)<br/>动能文字模糊揭示 | 文字排版 · `3.2s` | 逐词高斯模糊揭示、核心词渐变笔刷下划线、纯合成层动画 | [▶ 演示](https://iheytang.github.io/vibe-reel/#11-kinetic-blur-text) |
| ![12-odometer-number-flow](./previews/12-odometer-number-flow.gif) | [12-odometer-number-flow.html](./12-odometer-number-flow.html)<br/>逐位滚动数据指标卡 | 数据与代码 · `3.2s` | 纵列数字滚轮、上下边缘羽化遮罩、`easeOutQuint` 减速定格 | [▶ 演示](https://iheytang.github.io/vibe-reel/#12-odometer-number-flow) |
| ![13-dynamic-island-morph](./previews/13-dynamic-island-morph.gif) | [13-dynamic-island-morph.html](./13-dynamic-island-morph.html)<br/>灵动岛状态融合 | 交互体验 · `4.2s` | 单容器阻尼弹簧形态变化、退场快于入场、SVG 路径勾选绘制 | [▶ 演示](https://iheytang.github.io/vibe-reel/#13-dynamic-island-morph) |
| ![14-animated-flow-beam](./previews/14-animated-flow-beam.gif) | [14-animated-flow-beam.html](./14-animated-flow-beam.html)<br/>节点数据流与边框流光 | 矩阵演示 · `3.2s` | 三次贝塞尔光束脉冲、环绕 Border Beam 彗星、竖屏自动翻转 | [▶ 演示](https://iheytang.github.io/vibe-reel/#14-animated-flow-beam) |
| ![15-before-after-wipe](./previews/15-before-after-wipe.gif) | [15-before-after-wipe.html](./15-before-after-wipe.html)<br/>对比拉帘揭幕 | 矩阵演示 · `3.6s` | 纯 `clip-path` 零重排拉帘、像素对齐双层架构、发光拉杆 | [▶ 演示](https://iheytang.github.io/vibe-reel/#15-before-after-wipe) |
| ![16-dual-marquee-wall](./previews/16-dual-marquee-wall.gif) | [16-dual-marquee-wall.html](./16-dual-marquee-wall.html)<br/>双排反向无限跑马灯 | 合集收尾 · `4.0s` | 双排等速反向精准取模无缝循环、边缘渐隐遮罩 | [▶ 演示](https://iheytang.github.io/vibe-reel/#16-dual-marquee-wall) |
| ![17-magic-code-stream](./previews/17-magic-code-stream.gif) | [17-magic-code-stream.html](./17-magic-code-stream.html)<br/>代码演进与终端流 | 数据与代码 · `4.0s` | 行间丝滑推开插行（Magic Move）、语法高亮、终端实时进度 | [▶ 演示](https://iheytang.github.io/vibe-reel/#17-magic-code-stream) |
| ![18-karaoke-captions](./previews/18-karaoke-captions.gif) | [18-karaoke-captions.html](./18-karaoke-captions.html)<br/>节拍卡拉 OK 字幕 | 文字排版 · `3.6s` | 词级 `WordBoundary` JSON 驱动、渐变胶囊逐词滑移、声波指示 | [▶ 演示](https://iheytang.github.io/vibe-reel/#18-karaoke-captions) |
| ![19-iris-portal-wipe](./previews/19-iris-portal-wipe.gif) | [19-iris-portal-wipe.html](./19-iris-portal-wipe.html)<br/>光圈传送门转场 | 全屏转场 · `3.2s` | 点击焦点发射 `clip-path: circle()` 圆形视口、前沿发光环与 B 幕错峰入场 | [▶ 演示](https://iheytang.github.io/vibe-reel/#19-iris-portal-wipe) |
| ![20-match-cut-zoom](./previews/20-match-cut-zoom.gif) | [20-match-cut-zoom.html](./20-match-cut-zoom.html)<br/>一镜到底穿屏转场 | 全屏转场 · `3.4s` | 锁定卡片锚点同步推进放大、圆角归零无缝展开为满屏 B 幕 | [▶ 演示](https://iheytang.github.io/vibe-reel/#20-match-cut-zoom) |
| ![21-whip-pan-blur](./previews/21-whip-pan-blur.gif) | [21-whip-pan-blur.html](./21-whip-pan-blur.html)<br/>高速甩镜动态模糊 | 全屏转场 · `3.0s` | 速度曲线驱动 SVG 水平动态模糊、动量拉伸与过冲刹车定格 | [▶ 演示](https://iheytang.github.io/vibe-reel/#21-whip-pan-blur) |
| ![22-louver-blinds-wipe](./previews/22-louver-blinds-wipe.gif) | [22-louver-blinds-wipe.html](./22-louver-blinds-wipe.html)<br/>错峰百叶窗划屏 | 全屏转场 · `3.2s` | 7 条微重叠竖向条带阶梯掀幕、边缘金属流光同步扫过 | [▶ 演示](https://iheytang.github.io/vibe-reel/#22-louver-blinds-wipe) |
| ![23-cube-prism-flip](./previews/23-cube-prism-flip.gif) | [23-cube-prism-flip.html](./23-cube-prism-flip.html)<br/>3D 立方体空间翻转 | 全屏转场 · `3.2s` | 真 3D 立方体 90° 旋转、动态面光阴影衰减、竖屏自动切为上下翻折 | [▶ 演示](https://iheytang.github.io/vibe-reel/#23-cube-prism-flip) |
| ![24-glitch-rgb-cut](./previews/24-glitch-rgb-cut.gif) | [24-glitch-rgb-cut.html](./24-glitch-rgb-cut.html)<br/>故障切片色散快切 | 全屏转场 · `3.0s` | 确定性伪随机 6 切片错位、RGB 红青色散脉冲、2 帧闪白硬切 | [▶ 演示](https://iheytang.github.io/vibe-reel/#24-glitch-rgb-cut) |
| ![25-camera-zoom-pan](./previews/25-camera-zoom-pan.gif) | [25-camera-zoom-pan.html](./25-camera-zoom-pan.html)<br/>电影感局部推拉聚焦 | 镜头叙事 · `4.2s` | 虚拟镜头推进 `1.85×` 锁定按钮点击、平移扫过时间轴波形再拉远归位 | [▶ 演示](https://iheytang.github.io/vibe-reel/#25-camera-zoom-pan) |
| ![26-ai-prompt-stream](./previews/26-ai-prompt-stream.gif) | [26-ai-prompt-stream.html](./26-ai-prompt-stream.html)<br/>AI 提示词流式生成 | 镜头叙事 · `4.4s` | 确定性打字输入、发送脉冲、思考微光骨架与流式卡片弹出 | [▶ 演示](https://iheytang.github.io/vibe-reel/#26-ai-prompt-stream) |
| ![27-stacked-card-deck](./previews/27-stacked-card-deck.gif) | [27-stacked-card-deck.html](./27-stacked-card-deck.html)<br/>3D 牌堆洗牌切换 | 镜头叙事 · `3.6s` | 顶层卡片弧线飞出落回牌底、动态 Z 轴层级交换与无缝 4 步循环 | [▶ 演示](https://iheytang.github.io/vibe-reel/#27-stacked-card-deck) |
| ![28-milestone-timeline](./previews/28-milestone-timeline.gif) | [28-milestone-timeline.html](./28-milestone-timeline.html)<br/>发光流程时间轴漫游 | 镜头叙事 · `4.0s` | 发光能量头扫过渐变轨道依次点亮节点卡片，竖屏自动转纵向 | [▶ 演示](https://iheytang.github.io/vibe-reel/#28-milestone-timeline) |
| ![29-masked-slot-headline](./previews/29-masked-slot-headline.gif) | [29-masked-slot-headline.html](./29-masked-slot-headline.html)<br/>遮罩切出与滚轮标题 | 文字排版 · `3.6s` | 瑞士平面风硬切基线遮罩、行内关键词老虎机纵列轮播变色 | [▶ 演示](https://iheytang.github.io/vibe-reel/#29-masked-slot-headline) |
| ![30-aurora-grain-backdrop](./previews/30-aurora-grain-backdrop.gif) | [30-aurora-grain-backdrop.html](./30-aurora-grain-backdrop.html)<br/>流体极光与电影颗粒底纹 | 合集收尾 · `4.0s` | 闭合利萨如轨道极光渐变 + SVG 胶片噪点抗色带 + 磨砂样张 | [▶ 演示](https://iheytang.github.io/vibe-reel/#30-aurora-grain-backdrop) |
| ![31-cinematic-cta-outro](./previews/31-cinematic-cta-outro.gif) | [31-cinematic-cta-outro.html](./31-cinematic-cta-outro.html)<br/>商业收口与指令尾板 | 合集收尾 · `3.6s` | 柔光晕绽放、遮罩品牌锁版与双重斜向扫光 CTA 胶囊命令条 | [▶ 演示](https://iheytang.github.io/vibe-reel/#31-cinematic-cta-outro) |
| ![32-spring-physics-lab](./previews/32-spring-physics-lab.gif) | [32-spring-physics-lab.html](./32-spring-physics-lab.html)<br/>物理弹簧手感实验室 | 交互体验 · `3.6s` | `VibeMotion.spring()` 二阶谐振解析解、临界阻尼零过冲与 `measureSpring()` | [▶ 演示](https://iheytang.github.io/vibe-reel/#32-spring-physics-lab) |
| ![33-svg-path-flight](./previews/33-svg-path-flight.gif) | [33-svg-path-flight.html](./33-svg-path-flight.html)<br/>SVG 曲线切线流光飞行 | 镜头叙事 · `3.6s` | `evolvePath()` 轨迹描边/彗尾 + `followPath()` 贝塞尔切线自动转向飞行 | [▶ 演示](https://iheytang.github.io/vibe-reel/#33-svg-path-flight) |
| ![34-organic-morph-noise](./previews/34-organic-morph-noise.gif) | [34-organic-morph-noise.html](./34-organic-morph-noise.html)<br/>有机噪点与矢量形态变形 | 矩阵演示 · `4.0s` | 等弧长 SVG 形态变形 + OKLCH 色彩插值 + `noise2D()` 粒子与手持微呼吸运镜 | [▶ 演示](https://iheytang.github.io/vibe-reel/#34-organic-morph-noise) |
| ![35-audio-fft-reactive](./previews/35-audio-fft-reactive.gif) | [35-audio-fft-reactive.html](./35-audio-fft-reactive.html)<br/>真实 FFT 频谱声浪律动 | 数据与代码 · `3.6s` | 消费 `audio_synth.py --write-fft` 60fps 频谱 JSON、确定性峰值帽与低频光环 | [▶ 演示](https://iheytang.github.io/vibe-reel/#35-audio-fft-reactive) |

## 如何沉淀新动效配方（自动接入演示馆）

新增 `11-<your-pattern>.html` 时遵循 4 条规范即可让**本地双击、GitHub README、在线演示馆、离线 60fps 渲染**全部自动生效：

1. **保持原子独立性**：一个配方只做一种核心动效（不把入场 + 巡检 + 退场硬捆成一个长动画），建议单配方时长控制在 `2.0s ~ 5.0s`。
2. **实现确定性渲染与 `?embed=1` 受控协议**：
   - 暴露纯函数 `window.__renderTime(t)`（不依赖 `Date.now()`）并设置 `window.__stageReady = true`；
   - 监听 `postMessage({ type: "render", t })`；带 `?embed=1` 时由演示馆统一驱动，直接打开时自动循环播放；
   - 补充 `@media (max-aspect-ratio: 1/1)` 响应式样式，保证 `9:16 竖屏` 排版自然。

```js
window.addEventListener("message", (e) => {
  if (e.data && e.data.type === "render" && typeof e.data.t === "number") {
    window.__renderTime(e.data.t);
  }
});

const isEmbed = new URLSearchParams(location.search).get("embed") === "1";
if (isEmbed) {
  window.__renderTime(0);
} else {
  let t0 = performance.now();
  (function loop(now) {
    window.__renderTime((now - t0) / 1000);
    requestAnimationFrame(loop);
  })(t0);
}
```

3. **登记到清单**：在 [manifest.json](./manifest.json) 的 `recipes` 数组中追加一条配置（含 `id`、`file`、`preview`、`title`、`enTitle`、`category`、`duration`、`bpm`、`bestFor`、`techniques`）。保存后 [index.html](../../index.html) 会自动加载该模版。
4. **自动生成动态预览 GIF 并推送**：
   ```sh
   node scripts/build_previews.mjs --id 11-your-pattern
   ```
   （如果 Playwright 安装在其他项目目录下，追加 `--playwright-root /path/to/project/package.json`。）推送到 `main` 后 GitHub Actions 会自动更新 GitHub Pages。
