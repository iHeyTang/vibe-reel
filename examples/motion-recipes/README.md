# Motion Recipes (动效实现示例库)

每个 `.html` 文件都是**零依赖、可直接在浏览器独立运行、可接入在线演示馆拖拽时间轴、且同时兼容 `window.__renderTime(t)` 离线 60fps 渲染**的独立动效配方。

> **在线交互预览馆**：[https://iheytang.github.io/vibe-reel/](https://iheytang.github.io/vibe-reel/)（支持时间轴拖动、倍速与 `16:9 / 9:16` 一键切换）

| 预览动图 | 动效范式与文件 | 最佳使用位置 | 核心技巧 | 在线演示 |
| :---: | :--- | :--- | :--- | :---: |
| ![01-elastic-dot-intro](./previews/01-elastic-dot-intro.gif) | [01-elastic-dot-intro.html](./01-elastic-dot-intro.html)<br/>墨滴弹跳 + 棱镜光环开场 | 视频开场前 4 秒（Hook 点火） | Squash & Stretch、棱镜光圈徽标、双光环旋转推进 | [▶ 演示](https://iheytang.github.io/vibe-reel/#01-elastic-dot-intro) |
| ![02-beat-flashcut](./previews/02-beat-flashcut.gif) | [02-beat-flashcut.html](./02-beat-flashcut.html)<br/>踩点高频闪切秀 | 黄金前 3 秒或副歌高潮 | 居中锚点锁死、6 套原创矢量主题、节拍脉冲环与水印联动 | [▶ 演示](https://iheytang.github.io/vibe-reel/#02-beat-flashcut) |
| ![03-morph-and-hud](./previews/03-morph-and-hud.gif) | [03-morph-and-hud.html](./03-morph-and-hud.html)<br/>参数实时形变 + HUD 滑块联动 | 核心技术/能力证明幕 | 数学平滑插值、蓝图标尺、RGB 渐变插值、等宽数字 `tnum` | [▶ 演示](https://iheytang.github.io/vibe-reel/#03-morph-and-hud) |
| ![04-bento-stagger](./previews/04-bento-stagger.gif) | [04-bento-stagger.html](./04-bento-stagger.html)<br/>错峰多卡 Bento + 聚光灯扫光 | 产品能力/功能矩阵展示 | Stagger 错峰、`easeOutBack`、扫光高光与 120 BPM 节拍微抬 | [▶ 演示](https://iheytang.github.io/vibe-reel/#04-bento-stagger) |
| ![05-cursor-interact](./previews/05-cursor-interact.gif) | [05-cursor-interact.html](./05-cursor-interact.html)<br/>光标巡航 + 3D 光学磁吸三连击 | 交互体验特写幕 | 极坐标轨迹、3D 磁吸倾角跟踪、双涟漪 + 火花三连击爆发 | [▶ 演示](https://iheytang.github.io/vibe-reel/#05-cursor-interact) |
| ![06-mosaic-finale](./previews/06-mosaic-finale.gif) | [06-mosaic-finale.html](./06-mosaic-finale.html)<br/>15 格视觉海报合集墙收束 | 结尾高潮合集 → 主标定格 | 对角线延迟 `(col+row)*0.075s`、径向飞散退场、竖屏自动切 `3×5` | [▶ 演示](https://iheytang.github.io/vibe-reel/#06-mosaic-finale) |

## 如何沉淀新动效配方（自动接入演示馆）

新增 `07-<your-pattern>.html` 时遵循 4 步即可让**本地双击、GitHub README、在线演示馆、离线 60fps 渲染**全部自动生效：

1. **实现确定性渲染与 `?embed=1` 受控协议**：
   - 暴露纯函数 `window.__renderTime(t)`（不依赖 `Date.now()`）并设置 `window.__stageReady = true`；
   - 监听 `postMessage({ type: "render", t })`；当 URL 带 `?embed=1` 时停止内部 `requestAnimationFrame` 循环并由演示馆统一驱动，直接打开文件时自动循环播放；
   - 补充 `@media (max-aspect-ratio: 1/1)` 响应式样式，保证演示馆切换 `9:16 竖屏` 时排版自然。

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

2. **登记到清单**：在 [manifest.json](./manifest.json) 的 `recipes` 数组中追加一条配置（含 `id`、`file`、`preview`、`title`、`enTitle`、`category`、`duration`、`bpm`、`bestFor`、`techniques`）。保存后根目录下 [index.html](../../index.html) 会自动加载该模版。
3. **自动生成动态预览 GIF**：
   ```sh
   node scripts/build_previews.mjs --id 07-your-pattern
   ```
   （如果 Playwright 安装在其他项目目录下，追加 `--playwright-root /path/to/project/package.json`。）
4. **更新本表并推送 `main`**：GitHub Actions 会自动将最新演示馆部署到 GitHub Pages。
