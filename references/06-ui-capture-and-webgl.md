# 06 · Real Web UI Capture & Headless WebGL2 (实景录制与无头 WebGL2 工程指南)

这是纯代码视频制作中最容易踩坑、但做好后最惊艳的环节。

## 一、无头 Chrome 开启真实 WebGL2（兼容沙箱与 CI）

在 macOS 沙箱或无头 Linux 环境中，直接运行 `chromium.launch({ channel: "chrome" })` 往往导致 `canvas.getContext("webgl2")` 返回 `null`（GPU 子进程权限被拦截）。

经过实战验证的通用软件 WebGL2 启动参数：

```js
const browser = await chromium.launch({
  channel: "chrome", // 若无本机 Chrome，可省略使用 Playwright 自带 Chromium
  headless: true,
  args: [
    "--use-gl=angle",
    "--use-angle=swiftshader-webgl",
    "--enable-unsafe-swiftshader",
    "--disable-gpu-sandbox",
  ],
});
```

启动前可用 3 行代码做自检：
```js
const renderer = await page.evaluate(() => {
  const gl = document.createElement("canvas").getContext("webgl2");
  return gl ? gl.getParameter(gl.RENDERER) : null;
});
// 期望输出非 null（例如 "WebKit WebGL" 或 "Google SwiftShader"）
```

## 二、为什么必须用 `http://127.0.0.1:<port>/` 做本地虚拟路由？

通过 `page.route("http://127.0.0.1:41999/**", ...)` 从磁盘直接返回 `dist/` 文件，有三大优势：
1. **零端口占用**：根本不需要启动真实的 HTTP Server，在禁止端口绑定的沙箱里也能 100% 运行。
2. **满足浏览器安全上下文（Secure Context）**：像 `http://app.local/` 这样的假域名会被 Chrome 判为非安全上下文，导致 `crypto.randomUUID()`、`navigator.clipboard` 等 API 直接为 `undefined` 报错；而 `127.0.0.1` 是官方白名单安全上下文。
3. **支持现代 ESM + JSON Import Attributes**：返回 `.js/.mjs` 时设置 `application/javascript; charset=utf-8`，返回 `.json` 时设置 `application/json; charset=utf-8`，浏览器原生 `import ... with { type: "json" }` 和 `<script type="importmap">` 均可无缝工作。

## 三、虚拟 `requestAnimationFrame` 时钟：如何 60fps 零抖动录制真实前端应用

直接录屏 React/Vue/Canvas 应用时，截图耗时（约 30–60ms/帧）会导致真实时钟跳变、动画抽搐。

标准解法（已封装在 [scripts/capture_webapp.mjs](../scripts/capture_webapp.mjs)）：
1. 在页面加载前通过 `page.addInitScript(...)` 预埋一个可切换的虚拟时钟；
2. 等应用完成首次加载与初始状态准备后，调用 `window.__enableVirtualClock()` 接管 `performance.now` 与 `requestAnimationFrame`；
3. 主循环每帧执行：
   - 触发该时间点对应的脚本点击/输入事件（如 `await page.locator("#shuffle").click()`）；
   - 更新覆盖层里的平滑指针/触控圆点与点击波纹；
   - 调用 `window.__stepFrames(1000 / 60, 1)` 精确推进 **16.6667ms**；
   - 通过 `cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 94 })` 抓下当前帧。

## 四、桌面端 vs 手机端双形态录制技巧

- **桌面端**：`viewport: { width: 1440, height: 860 }, deviceScaleFactor: 1`，注入精致黑白描边矢量鼠标指针 + 点击扩散蓝环。
- **手机端**：`viewport: { width: 390, height: 800 }, deviceScaleFactor: 2`（输出 `780×1600` 视网膜级高清帧！），自动触发应用的 `@media (max-width: 800px)` 移动端布局，指针换成半透明毛玻璃圆形触控点（Touch Dot），外层套上带灵动岛的手机画框。
- **按钮坐标预测量**：在进入虚拟时钟循环前，用 `locator.boundingBox()` 提前量好所有要点击的按钮中心点，用三次贝塞尔缓动（Ease-In-Out Cubic）插值生成丝滑路径，点击瞬间触发缩放按压态（`scale(0.8)`）+ 涟漪扩散。
