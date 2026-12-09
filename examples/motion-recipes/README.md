# Motion Recipes (动效实现示例库)

每个 `.html` 文件都是**零依赖、可直接在浏览器打开播放/拖动预览、且同时兼容 `window.__renderTime(t)` 离线渲染**的独立动效配方。

| 文件 | 动效范式 | 最佳使用位置 | 核心技巧 |
| :--- | :--- | :--- | :--- |
| [01-elastic-dot-intro.html](./01-elastic-dot-intro.html) | 墨滴弹跳 + 弹簧弹出 + 星芒光环 | 视频开场前 4 秒（Hook 点火） | Squash & Stretch、`springPop`、能量光环推进 |
| [02-beat-flashcut.html](./02-beat-flashcut.html) | 踩点高频闪切秀 | 黄金前 3 秒或副歌高潮 | 居中锚点锁死、超大水印字、色晕实时联动 |
| [03-morph-and-hud.html](./03-morph-and-hud.html) | 参数实时形变 + HUD 滑块联动 | 核心技术/能力证明幕 | 数学平滑插值、等宽数字 `tnum`、状态芯片联动 |
| [04-bento-stagger.html](./04-bento-stagger.html) | 错峰多卡 Bento + 聚光灯扫光 | 材质/主题/功能矩阵展示 | Stagger 错峰、`easeOutBack`、120 BPM 节拍微抬 |
| [05-cursor-interact.html](./05-cursor-interact.html) | 光标巡航 + 视线跟随 + 三连击反馈 | 交互体验特写幕 | 极坐标轨迹、实时眼珠朝向、点击涟漪 + 连击徽章 |
| [06-mosaic-finale.html](./06-mosaic-finale.html) | 15 格合集墙波浪舞动 + 中心收束 | 结尾千人千面高潮 → Logo 定格 | 对角线延迟 `(col+row)*0.07s`、径向飞散退场 |

## 如何沉淀新动效配方

新增 `07-<your-pattern>.html` 时遵循 3 条约定：
1. 暴露 `window.__renderTime(t)`（纯函数，无 `Date.now()` 依赖）并设置 `window.__stageReady = true`；
2. 浏览器直接打开时自动循环播放，便于人眼快速挑选；
3. 顶部注释写明适用场景、推荐时长与核心曲线参数，并登记到本表。
