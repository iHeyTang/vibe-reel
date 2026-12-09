# 04 · Motion Design System (动效编导、物理曲线与黄金前 3 秒)

## 一、核心运动数学原语（所有动效都基于这 5 个函数）

在 `window.__renderTime(t)` 中永远不要用 CSS `transition`（离线跳帧渲染下 CSS transition 不可控且无法按虚拟时间精确定位），而是用纯数学函数计算 `transform` 与 `opacity`：

```js
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const lerp = (a, b, u) => a + (b - a) * u;

// 1. 丝滑减速（镜头推拉、文字滑入、UI 窗口入场）
const easeOutCubic = (u) => 1 - Math.pow(1 - clamp01(u), 3);

// 2. 轻微过冲回弹（卡片登场、图标弹出、徽章出现）
const easeOutBack = (u) => {
  const x = clamp01(u), c1 = 1.70158;
  return 1 + (c1 + 1) * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};

// 3. 阻尼物理弹簧（角色蹦出、闪切撞击、按压回弹）
const springPop = (age) => {
  if (age <= 0) return 0.001;
  if (age > 0.7) return 1;
  return 1 - Math.exp(-9.5 * age) * Math.cos(17 * age);
};

// 4. 瞬时受击微抖（饰品吸附、参数切换时的微弹性反馈）
const snapPulse = (age, amp = 0.09) =>
  age < 0 ? 1 : 1 + amp * Math.exp(-age * 12) * Math.sin(age * 25);

// 5. 音乐节拍脉冲（挂钩 BPM，让背景/卡片/角色隐约踩点呼吸）
const beatBump = (t, bpm = 120, offset = 0) => {
  const beat = 60 / bpm;
  const phase = (((t + offset) % beat) + beat) % beat / beat;
  return Math.exp(-phase * 8.0);
};
```

## 二、高留存宣传片的“黄金 6 幕叙事曲线”

无论是做交互组件、AI 工具还是创意网站，这套结构在 30–55 秒内完播率最高：

| 幕次 | 建议时长 | 核心任务 | 推荐动效配方 |
| :--- | :--- | :--- | :--- |
| **1. Hook 钩子开场** | 4–10s | **3 秒内锁住眼球**：极简点火 → 视觉爆发/高频闪切 | `01-elastic-dot-intro` + `02-beat-flashcut` |
| **2. 核心魔法演示** | 6–8s | 证明“这是活的代码”：实时形变/参数联动/实时生成 | `03-morph-and-hud` |
| **3. 丰富度/质感矩阵** | 6–8s | 用多宫格/Bento 呈现材质、主题、模板或能力广度 | `04-bento-stagger` |
| **4. 互动/细节特写** | 5–6s | 模拟真实用户操作：光标跟随、点击波纹、连击反馈 | `05-cursor-interact` |
| **5. 真实产品工作台** | 5–6s | 消除“PPT 宣传片”怀疑：实机录制桌面/手机端操作 | `scripts/capture_webapp.mjs` |
| **6. 千人千面高潮 + 收束** | 6–10s | 信息密度拉满的大合集墙 → 向中心收束为干净品牌定格 | `06-mosaic-finale` |

## 三、短视频“黄金前 3 秒”两种顶级开场策略

1. **方案 A：0 秒直球爆点（纯信息流极速抓眼）**
   - `0.0s` 直接副歌满鼓点 + 0.35s/帧高频闪切，适合抖音/Reels 极强竞争流。
2. **方案 B：极简点火 → 蓄力 → 闪切炸裂（高级感 + 高留存兼得）**
   - `0.0s – 0.6s`：极简小圆点/图标弹性落地压扁回弹（挤压拉伸 Squash & Stretch：`scale(1.5, 0.6)`）；
   - `0.6s – 2.5s`：主角蹦出问候（1 句极短旁白，不超过 2 秒）；
   - `2.5s – 4.0s`：光环/能量圈绽放 + 镜头推进 `1.0 → 1.28` + 军鼓滚奏蓄力；
   - `4.0s`：**BOOM！副歌落下直接接 8–12 套百变高频闪切**。

## 四、让画面“高级不廉价”的 5 条视觉编导法则

1. **视觉锚点统一**：闪切时把所有切换对象严格锚定在屏幕同一视觉中心（如 `top: 45%`），只变造型、背景径向色晕、背后超大低透明度英文水印字与底部胶囊标签——眼动距离最小，看得爽且不晕。
2. **交替错峰（Stagger）**：多卡片或 15 宫格出场绝不同时出现，按对角线延迟 `delay = (col + row) * 0.065s` 波浪弹出，退场时外围卡片沿 `(col - centerCol, row - centerRow)` 径向散开，中心卡片放大承接下一幕。
3. **动态环境光随主角变色**：背景不要死白或死黑，用双径向渐变 `--glow-a / --glow-b`（透明度 `0.15–0.24`）实时跟随当前主角主题色，画面瞬间有“摄影棚柔光箱”氛围。
4. **动作先于或同步于声音**：视觉弹出与 `pop`/`click` 音效保持 `0ms` 对齐；字幕比旁白提前 `80ms` 淡入、晚 `180ms` 淡出，阅读最顺滑。
5. **收尾留呼吸**：最后 `0.5s` 配合音乐尾音做柔和的全局幕布淡出（`#fafaf8` 或主题背景色，而非生硬黑屏）。

## 五、直接查阅可运行动效配方

前往 [examples/motion-recipes/README.md](../examples/motion-recipes/README.md)，所有 6 个范式都可以直接双击在浏览器里拖动时间轴实时预览和复制改写。
