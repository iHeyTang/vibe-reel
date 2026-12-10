# 03 · Audio: Procedural BGM, SFX & Mastering (配乐、音效与混音母带)

## 一、为什么程序化合成 BGM 在代码视频里特别香？

1. **零版权风险**：100% 数学波形原创生成，直接发商业/开源/各大平台无下架隐患。
2. **绝对帧同步**：固定 BPM 后，每一拍、每一小节都是视频帧率的精确整数倍：
   - **120 BPM**（最推荐）：`1 beat = 0.500s = 30 frames @ 60fps`，`1 bar = 2.000s = 120 frames`。
   - **125 BPM**：`1 beat = 0.480s`，`1 bar = 1.920s`。
   - **128 BPM**：`1 beat = 0.46875s`，`1 bar = 1.875s`（偏舞曲高能）。
   - **96 BPM**：`1 beat = 0.625s`，`1 bar = 2.500s`（Lo-Fi 轻松手作感）。
3. **情绪结构随画面定制**：哪一小节进 Intro、哪一拍滚军鼓蓄力（Build-up）、哪一帧副歌炸裂（Drop）、哪一小节收尾解和弦，完全由 `timeline.json` 里的分段标记控制。

## 二、让 NumPy 合成音乐听起来像“唱片”而不是“红白机”的秘诀

纯方波/锯齿波会刺耳发廉价，以下 5 个声学技巧能让合成音轨立刻拥有现代商业广告质感：

1. **底鼓（Kick）用快速频率下扫 + 软削波**：`150Hz → 48Hz` 指数下滑 + `2ms` 瞬态点击 + `tanh(x * 1.35)` 温暖饱和，干净有弹性不浑浊。
2. **拍手/军鼓（Clap/Snare）用多段微延迟立体声噪声**：把左右声道独立白噪声错开 `0ms / 9ms / 19ms` 叠加，再过 `950Hz–6200Hz` 带通滤波 + `195Hz` 鼓腔余韵。
3. **温暖和声用 FM 电钢（Rhodes Tine）**：基频正弦波叠加快速衰减的 7 倍频 FM 钟声泛音（`index * exp(-24t)`）+ 左右声相展开（Pan `-0.45 → +0.45`）。
4. **合成贝斯做“滤波包络”**：高次谐波按 `exp(-t * (4 + 5.2*k))` 快速衰减，模拟真实模拟合成器低通滤波器“Duang-”的弹性拨奏感，同时给中频人声留出空间。
5. **节拍泵感 + 乒乓延迟**：在非 Intro/Outro 小节给和弦与贝斯施加轻微底鼓侧链泵感（`1 - 0.30 * exp(-9 * beat_phase)`）；给马林巴主旋律加 `0.375s / 0.25s` 立体声乒乓回声（Ping-Pong Delay），空间感瞬间拉满。

## 三、常用音乐段落编排模板（Section Map）

在 `timeline.json` 的 `music.sections` 中指定每个小节的能量等级：

| 段落类型 | 乐器编配 | 适用画面 |
| :--- | :--- | :--- |
| `intro` | 轻盈马林巴 + 2/4 拍响指 + 柔和电钢 | 墨滴弹跳、简洁问候、悬念开场 |
| `build` | 军鼓由 4 分 → 8 分 → 16 分加密滚奏 + 噪声/音高上升 Riser | 光环绽放、进入高潮闪切前的 1 小节蓄力 |
| `chorus` | 全套四拍底鼓 + 拍手 + 16 分律动开闭踩镲 + 弹性贝斯 + 宽声场 Pad + 8 分马林巴琶音 | 高频闪切、百变展示、合集墙大合唱 |
| `groove` | 扎实底鼓/拍手/闭镲 + 弹性贝斯 + 点缀式马林巴（中频留空） | 功能演示、UI 录制、旁白密集说明段 |
| `outro` | 下拍底鼓 + 开放镲收束 + 温暖大九和弦长音 + 结尾五声钟琴 | 品牌 Logo 定格 + 命令/网址展示 |

## 四、定制动效音效（SFX）速查表

在 `timeline.json` 的 `sfx` 数组中按秒数自由配置，每种音效都有明确视觉语义：

| `type` | 声学特征 | 适用画面动作 |
| :--- | :--- | :--- |
| `boing` | 低→高频弹性滑音 + 轻微抖动泛音 | 圆点落地弹跳、角色 Q 弹按压、连击反馈 |
| `pop` | 极短快速上扫气泡音（80–110ms） | 轮廓形变、卡片弹出、闪切切换、属性变更 |
| `click` | 高频清脆双谐波短脉冲（45ms） | 饰品吸附、鼠标/手指点击 UI 按钮、随机骰子 |
| `whoosh` | 带通噪声正弦包络扫过（300ms） | 大幕切换、镜头推拉、页面飞入 |
| `sparkle` | 上行五声音阶钟琴串音 + 高八度泛音 | 星光特效、光环开启、保存成功、结尾收束 |
| `riser` | 指数上扬音高 + 渐强滤波噪声 | 重大高潮前的 1–1.5 秒能量蓄力 |

## 五、人声自动闪避（Sidechain Ducking）与母带标准化

为了让旁白**字字清晰**，同时音乐**动感不发虚**：
1. 统计所有配音片段激活区间（前扩 `60ms`、后扩 `140ms`）；
2. 用 `90ms` 滑动平均窗口平滑包络 `duck_env`；
3. 对 BGM 乘以 `1 - 0.44 * duck_env`（人声出现时平滑下压约 `-5 dB`，话音间隙瞬间弹回）；
4. 混合比例参考：`BGM * 0.56 + SFX * 0.58 + VO * 0.96`，过 `0.85` 软膝限幅器（`tanh`）；
5. 最终经 FFmpeg 做 `3200Hz +1.2dB` 轻微空气感提亮 + `loudnorm=I=-14:TP=-1.2:LRA=7` 标准化到短视频/B站/YouTube 通用响度。

## 六、扩展新曲风

打开 [resources/chord-progressions.json](../resources/chord-progressions.json)，复制一份预设修改 `bpm`、`chords`（MIDI 音高数组）、`bassRoots`、`arps` 即可无缝生效；在 `scripts/audio_synth.py` 中还可继续扩展 808 Sub Bass、Trap Hi-Hat Rolls、Lofi Vinyl Crackle 等新乐器函数。

## 六、导出 60fps 真音频 FFT 频谱（驱动声浪与光环律动）

在混音命令后追加 `--write-fft`，`scripts/audio_synth.py` 会在混音完成后用 NumPy 对最终立体声主轨跑 2048 点 Hann 窗对数分频 FFT（`40Hz – 14kHz`，默认 `24` 频段、`60fps`），带起音/释音平滑包络，直接输出轻量 JSON：

```sh
python3 scripts/audio_synth.py \
  --timeline ./work/timeline.json \
  --vo-dir ./work/vo \
  --out ./work/master_audio.wav \
  --write-fft ./work/audio_fft.json \
  --fft-fps 60 --fft-bands 24
```

舞台页面引入 [motion-core.js](../examples/motion-recipes/motion-core.js) 后，只需调用 `VibeMotion.sampleFFT(fftData, t)` 即可拿到当前秒数的 24 段频谱及 `bass / mid / treble / energy` 标量（参考示例 [35-audio-fft-reactive.html](../examples/motion-recipes/35-audio-fft-reactive.html)）。
