# 08 · Full-Screen Scene Transitions & Multi-Act Compositor (整屏转场与多幕合成编排)

单个元素动效决定「这一幕好不好看」，而**整屏转场（Full-Screen Scene Transitions）**决定「整支片子像不像电影」。本手册定义 6 套确定性整屏转场选型规范，以及在 `stage.html` 中把多套原子模版无缝串成完整多幕宣传片的标准合成架构。

---

## 一、6 大整屏转场选型矩阵

| 配方 | 转场技法 | 建议时长 | 最佳配对音效 (`audio_synth.py`) | 最适用叙事节点 |
| :--- | :--- | :---: | :--- | :--- |
| **19 · 光圈传送门** ([19-iris-portal-wipe.html](../examples/motion-recipes/19-iris-portal-wipe.html)) | 从焦点元素发射 `clip-path: circle(0 → maxR)` + 前沿发光环 | `0.75–0.90s` | `click` + `whoosh` | 点击按钮进入新空间、浅色主题一键切换暗夜模式 |
| **20 · 一镜到底穿屏** ([20-match-cut-zoom.html](../examples/motion-recipes/20-match-cut-zoom.html)) | 镜头锁定卡片锚点同步缩放 + `border-radius` 归零铺满全屏 | `0.85–1.05s` | `riser` → `pop` | 总览矩阵切入单一核心功能特写（Apple / Linear 风） |
| **21 · 高速甩镜模糊** ([21-whip-pan-blur.html](../examples/motion-recipes/21-whip-pan-blur.html)) | 速度曲线实时驱动 SVG `<feGaussianBlur stdDeviation="vx,0">` + 过冲刹车 | `0.42–0.55s` | 短促强 `whoosh` | 高能切段、副歌进场、同级特性连贯快剪 |
| **22 · 错峰百叶窗** ([22-louver-blinds-wipe.html](../examples/motion-recipes/22-louver-blinds-wipe.html)) | 7 条微重叠竖向条带错峰 `clip-path: inset(...)` 掀幕 + 边缘流光 | `0.75–0.95s` | 鼓点滚奏 / `sparkle` | 时尚杂志、建筑感设计展演、章节大切换 |
| **23 · 3D 立方体翻转** ([23-cube-prism-flip.html](../examples/motion-recipes/23-cube-prism-flip.html)) | 真 3D `rotateY / rotateX` + 物理面光阴影衰减 + 中段镜头微撤 | `0.80–0.95s` | 低频 `whoosh` | 横屏左右翻面、竖屏上下翻折、视角/维度大跨越 |
| **24 · 故障切片色散** ([24-glitch-rgb-cut.html](../examples/motion-recipes/24-glitch-rgb-cut.html)) | 确定性伪随机水平切片 + RGB 红青色散偏移 + 2 帧白闪硬切 | `0.32–0.42s` | 重击 `kick` + 瞬态 `click` | AI 算力爆发、黑客终端切入、强节拍 Drop 爆点 |

---

## 二、整屏转场 4 条工程铁律

1. **永远让 A/B 两幕保持明度或色相强对比**：
   - 转场本质上靠**视觉边界的运动**产生快感。浅纸幕切入暗黑极光幕、暗黑极客幕切入暖金/高亮幕，比“白切白”或“黑切黑”冲击力高一个数量级。
2. **必须踩在音乐小节边界（Bar Boundary）**：
   - 在 `120 BPM`（`0.5s/拍`，`2.0s/小节`）下，把转场的**视觉高潮点（过半点 / 硬切帧）**精确对齐小节第一拍 `t = bar * 2.0`。
   - 例：`21-whip-pan-blur` 全长 `0.50s`，从 `t = bar*2.0 - 0.25s` 起甩，`t = bar*2.0` 达到最大动态模糊并切换画面，`t = bar*2.0 + 0.25s` 过冲定格。
3. **100% 确定性数学，严禁 `Math.random()`**：
   - 像 `24-glitch-rgb-cut` 这类需要随机切片错位的转场，必须使用纯函数确定性哈希 `detRand(Math.floor(t * 24) + sliceIdx)`，保证拖拽预览与 60fps 离线导出的每一帧完全一致。
4. **防亚像素接缝与边缘裁切**：
   - 百叶窗/分片类转场（如 `22`）相邻条带增加 `0.25%` 微重叠消除缩放时的 1px 细缝；
   - 3D 立方体翻转（如 `23`）在中段 45° 时让镜头沿 Z 轴轻微后撤 `sin(p * π) * 0.18 * depth`，避免角点撞穿近裁剪面；竖屏 `9:16` 自动切换为 `rotateX` 垂直翻转，更契合手机观感。

---

## 三、标准多幕转场合成器范式（Multi-Act Compositor）

制作完整多幕宣传片时，无需手写一堆 `if/else` 淡入淡出。直接在主舞台 `stage.html` 中把每一幕挂载为全屏 `<section class="act">`，由统一合成函数按 `timeline.json` 的转场声明驱动：

```js
/**
 * 声明式多幕时间轴：每个幕次指定入场转场与重叠窗口（overlap）
 */
const ACTS = [
  { id: "act-1", start: 0.0,  end: 4.0,  transition: "none",   overlap: 0.00 },
  { id: "act-2", start: 4.0,  end: 10.0, transition: "iris",   overlap: 0.80 },
  { id: "act-3", start: 10.0, end: 16.0, transition: "whip",   overlap: 0.48 },
  { id: "act-4", start: 16.0, end: 22.0, transition: "louver", overlap: 0.80 },
  { id: "act-5", start: 22.0, end: 28.0, transition: "cube",   overlap: 0.85 },
];

const clamp01 = (v) => Math.max(0, Math.min(1, v));
const easeInOutQuart = (u) => {
  const x = clamp01(u);
  return x < 0.5 ? 8 * x * x * x * x : 1 - Math.pow(-2 * x + 2, 4) / 2;
};

/**
 * 将单个转场曲线作用于 outgoing（旧幕）与 incoming（新幕）两个全屏容器
 * @param {string} type   "iris" | "whip" | "cube" | "fade"
 * @param {number} p      归一化转场进度 [0, 1]
 * @param {HTMLElement} outEl
 * @param {HTMLElement} inEl
 */
function applyTransition(type, p, outEl, inEl) {
  const u = easeInOutQuart(p);
  if (type === "iris") {
    const r = (u * 145).toFixed(2);
    outEl.style.clipPath = "none";
    inEl.style.clipPath = `circle(${r}% at 50% 50%)`;
  } else if (type === "whip") {
    outEl.style.transform = `translate3d(${(-100 * u).toFixed(2)}%, 0, 0)`;
    inEl.style.transform = `translate3d(${(100 - 100 * u).toFixed(2)}%, 0, 0)`;
    // 可选：同步驱动全局 SVG <feGaussianBlur stdDeviation="vel*36, 0">
  } else if (type === "cube") {
    const deg = u * 90;
    outEl.style.transformOrigin = "right center";
    outEl.style.transform = `perspective(1400px) rotateY(${(-deg).toFixed(2)}deg)`;
    inEl.style.transformOrigin = "left center";
    inEl.style.transform = `perspective(1400px) rotateY(${(90 - deg).toFixed(2)}deg)`;
  } else {
    inEl.style.opacity = u.toFixed(3);
  }
}
```

### 音频联动最佳实践
在 `scripts/audio_synth.py` 的 `sfx` 列表中，为每一次 `ACTS[i].start` 同步打入对应瞬态音效：
- **`iris` / `match-cut`**：在 `start - 0.15s` 放置 `whoosh`，在 `start + 0.10s` 放置轻脆 `pop`；
- **`whip`**：在 `start - 0.12s` 放置高扫频 `whoosh`；
- **`glitch`**：在 `start` 正点放置 `click` + 低频重拍 `kick` 叠层。
