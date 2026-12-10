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

### 进阶物理与图形内核：`motion-core.js`（零依赖 Remotion 级算法库）

当需要超越基础缓动曲线的高级手感与矢量物理能力时，直接引入 [examples/motion-recipes/motion-core.js](../examples/motion-recipes/motion-core.js)（暴露 `window.VibeMotion`）：

| 原语接口 | 核心能力 | 典型演示配方 |
| :--- | :--- | :--- |
| `spring()` / `measureSpring()` | 真二阶谐振微分方程解析解，支持 `critical`（Apple 零过冲）/ `snappy` / `bouncy` / `heavy` 与精确静止时长计算 | `32-spring-physics-lab` |
| `interpolate()` / `interpolateOKLCH()` | 声明式多段关键帧映射 + **OKLCH 感知色域恒亮色彩插值**（告别 RGB 中间段发灰） | `34-organic-morph-noise` |
| `evolvePath()` / `followPath()` | SVG 路径精准描边、激光彗尾，以及沿任意三次贝塞尔曲线**自动对齐切线角飞行** | `33-svg-path-flight` |
| `samplePathPoints()` / `morphPointsToPath()` | 任意闭合矢量路径等弧长重采样 + 平滑二次样条形态变形（SVG Morphing） | `34-organic-morph-noise` |
| `noise2D()` / `handheldCamera()` | 确定性有机梯度噪声，实现自然飘浮微粒与纪录片级**手持摄影机微呼吸运镜** | `34-organic-morph-noise` |
| `sampleFFT()` / `synthBeatSpectrum()` | 消费 `audio_synth.py --write-fft` 导出的 60fps 真音频频谱 JSON（含 `bass/mid/treble`） | `35-audio-fft-reactive` |

## 二、高留存宣传片的“黄金 6 幕叙事曲线”

无论是做交互组件、AI 工具还是创意网站，这套结构在 30–55 秒内完播率最高：

| 幕次 | 建议时长 | 核心任务 | 推荐原子动效配方 |
| :--- | :--- | :--- | :--- |
| **1. Hook 钩子开场** | 4–10s | **3 秒内锁住眼球**：极简弹跳点火 / 模糊或遮罩滚轮金句 → 光环蓄力 → 高频闪切 | `01`, `11`, `29`, `07`, `02` |
| **2. 核心魔法演示** | 6–8s | 证明“这是活的代码”：参数联动、对比拉帘、代码演进、AI 流式对话或架构光束 | `03`, `14`, `15`, `17`, `26` |
| **3. 丰富度/数据矩阵** | 6–8s | 多宫格 Bento、聚光扫光、牌堆洗牌、里程碑进度或逐位滚动核心 KPI 指标冲击 | `04`, `10`, `12`, `27`, `28` |
| **4. 互动/细节特写** | 5–6s | 3D 空间景深视差、灵动岛状态融合、点击涟漪三连击 | `05`, `13`, `08` |
| **5. 真实产品工作台** | 5–6s | 消除“PPT 宣传片”怀疑：Screen Studio 推拉聚焦运镜 + 实机录制 + 卡拉 OK 字幕 | `25`, `scripts/capture_webapp.mjs`, `18` |
| **6. 视觉合集 + 商业收口** | 6–10s | 极光颗粒氛围垫底 + 双排跑马灯 / 15 格波浪墙 → 径向收束或商业 CTA 尾板 | `30`, `16`, `06`, `09`, `31` |
| **幕间整屏转场** | 0.35–1.0s/次 | 光圈传送门、穿屏匹配、高速甩镜模糊、错峰百叶窗、3D 立方体翻转、故障色散快切 | `19`, `20`, `21`, `22`, `23`, `24`（详见 [08-scene-transitions.md](./08-scene-transitions.md)） |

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

## 五、动效审美红线与质检清单（借鉴 Emil Kowalski & Remotion 最佳实践）

写出“高级、克制、不廉价”的程序化动效，每次预览抽帧前逐条自检这 6 条铁律：

1. **合成层优先（Zero Layout Thrash）**：动画只驱动 `transform`、`opacity`、`clip-path` 与短时 `filter: blur()`；严禁动画 `margin`、`padding`、`font-size`、`top/left` 触发布局抖动（唯一例外是灵动岛/参数形变这类刻意展示容器尺寸变化的特写，且必须纯数学插值、严禁 CSS `transition`）。
2. **退场永远快于入场（Asymmetric Timing）**：入场用 `0.30–0.45s easeOutCubic` 留出优雅减速；切换或退场压短到 `0.14–0.24s`（如 `13-dynamic-island-morph` 切态时旧文案 `0.14s` 利落退场、新文案 `0.24s` 柔和浮现），画面才显得干脆利落。
3. **阻尼克制，拒绝廉价果冻感**：触地挤压、按钮按压一律做面积守恒微幅形变（最大压扁控制在 `10%–14%` 以内，如 `01` 与 `08`），绝不用生硬开关或夸张扁平缩放。
4. **起源一致性（Transform Origin）**：弹层、高亮条、下划线必须从逻辑起源生长（如下划线 `transform-origin: left`、高亮胶囊从上一词丝滑滑向下一词），不凭空原地突兀缩放。
5. **原子独立性（One Job Per Recipe）**：每个动效配方只做好一种单一动效，便于按音乐小节像乐高一样自由拼接。
6. **字幕与排版呼吸感**：中文短视频单行字幕不超过 **14 个汉字**，优先用 `tts_generate.py --write-captions` 词级时间戳驱动逐词高亮，严禁大段密密麻麻的文字墙。

## 六、动效骨架与美术皮肤解耦（防止风格锚定）

`examples/motion-recipes/` 里的图标、点阵背景与色板仅仅是**占位演示皮肤**。同一个数学动效骨架（如 `01` 弹性弹跳、`05` 3D 视差、`11` 模糊文字、`14` 节点流光）在实战中必须根据目标产品换上完全不同的美术外衣：

- **禁止照搬示例皮肤**：不要默认套用浅灰点阵背景、圆角玻璃卡片或蓝紫渐变，先审计目标项目自己的品牌色、字体气质、明暗基调与真实界面资产；
- **4 种内建风格示范**（均可在演示馆一键切换对比）：
  1. `studio-paper`（浅纸极简）：适合设计工具、组件库、轻量创意应用；
  2. `obsidian-tech`（暗黑极客）：适合开发者工具、AI 引擎、数据库、终端/IDE 插件；
  3. `warm-editorial`（暖调杂志衬线）：适合内容平台、写作/阅读/播客、生活方式品牌；
  4. `dopamine-pop`（多巴胺新粗野主义）：适合潮玩、快闪营销、年轻化社交与短视频爆点。

## 七、直接查阅可运行原子动效配方

前往 [examples/motion-recipes/README.md](../examples/motion-recipes/README.md)，全部 **35 个独立原子动效、整屏转场与物理算法示范**都支持在线切换 4 套美术皮肤、`16:9 / 9:16` 画幅与拖动时间轴实时预览。多幕整屏转场编排规范见 [08-scene-transitions.md](./08-scene-transitions.md)。
