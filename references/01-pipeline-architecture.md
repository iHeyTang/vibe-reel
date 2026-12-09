# 01 · Pipeline Architecture (总体流水线架构)

## 为什么不用“实时录屏”，而用“离线确定性逐帧渲染”？

| 维度 | 实时录屏（OBS / MediaRecorder） | 离线确定性逐帧渲染（本 Skill 方案） |
| :--- | :--- | :--- |
| 帧率稳定性 | WebGL/复杂动画容易掉帧、卡顿 | **绝对恒定 60fps**，渲染慢也能出丝滑成片 |
| 音画卡点精度 | 手动剪辑微调，难以精确到帧 | **毫秒/单帧级卡点**，与 120 BPM 节拍严丝合缝 |
| 可复用与修改成本 | 改一句文案或一个镜头要重录重剪 | 改一行 JSON/代码即可全自动重渲，支持横竖屏复用 |
| 真实感 | 真实 | **100% 真实运行目标项目代码**（ESM / WebGL2 / 真实 UI） |

## 端到端数据流

```text
[1. 脚本与分镜] ──▶ [2. 分段 TTS 生成 + ffprobe 测时]
                              │
                              ▼
                  [3. timeline.json 锁节拍]
                   (整数小节 + 精确 VO/SFX 时间点)
                              │
             ┌────────────────┴────────────────┐
             ▼                                 ▼
[4A. Python+NumPy 合成音轨]        [4B. 真实 WebApp 虚拟时钟抓帧]
  BGM 分轨 + SFX + 自动闪避            (仅当片中需要真实 UI 镜头)
  ──▶ master_audio.wav (48kHz)        ──▶ app_frames/frame_XXXX.jpg
             │                                 │
             └────────────────┬────────────────┘
                              ▼
             [5. 编导舞台 stage.html + stage.mjs]
               暴露 window.__renderTime(t)
                              │
          ┌───────────────────┴───────────────────┐
          ▼                                       ▼
 [--preview 关键帧抽样核验]            [--fps 60 CDP image2pipe]
  10-12 张静帧人工/AI 视觉质检            实时管道直喂 FFmpeg 压制
          │                                       │
          └────── 修正排版/安全区后 ───────────────┘
                                                  ▼
                             [6. 成片 MP4 + qa_inspect.sh + 封面图]
```

## 五大架构铁律

1. **Audio-First（音频先行）**：永远先生成配音并量出实际时长，再确定每个 Act 的起止小节，切忌凭空猜测语速写死时间轴。
2. **纯时间函数驱动**：编导舞台必须暴露 `async window.__renderTime(t)`，且尽量做到幂等/单调可定位——这样 `--preview` 跳帧抽检只需 2 秒，全量渲染也绝不依赖 `Date.now()` 或真实时钟。
3. **只渲染当前可见场景**：如果舞台同时包含 15 个 WebGL2/Canvas 实例，只对当前激活 Act 内的实例调用渲染函数，避免后台隐藏场景白白吃掉 GPU/SwiftShader 算力。
4. **本地虚拟路由（`127.0.0.1`）**：通过 Playwright `page.route("http://127.0.0.1:<port>/**", ...)` 拦截提供本地文件，既无需起真实监听端口，又能满足浏览器的 **Secure Context** 要求（确保 `crypto.randomUUID()`、ESM ImportMap、WebGL2 全部正常工作）。
5. **零临时大图落盘**：主渲染用 `CDP Page.captureScreenshot` 拿到 JPEG/PNG Buffer 后直接 `ff.stdin.write(buf)` 管道喂给 FFmpeg，避免磁盘写入数千张临时帧文件。
