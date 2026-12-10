# 03 · Audio: Multi-Genre BGM, External Track Mixing, SFX & Mastering

`scripts/audio_synth.py` 支持 **两套无缝互补的配乐管线**，无论纯代码零依赖原创编曲，还是导入外部现成曲库 / AI 作曲（Suno、Udio、Gemini Lyria 等），都能统一完成 **帧级拟音 SFX 叠加 + 人声自动侧链闪避 + `-14 LUFS` 广电母带 + 60fps 真实 FFT 频谱导出**。

---

## 一、多曲风纯代码 DSP 编曲引擎（6 大独立引擎 × 8 套预设）

不要给每条视频都盲目复用同一个预设！先查看全部内置曲风：

```sh
python3 scripts/audio_synth.py --list-presets
```

| 预设 ID (`preset`) | 独立引擎 (`engine`) | 默认 BPM / 调式 | 标志性乐器与鼓组律动 | 最佳适配画面 |
| :--- | :--- | :--- | :--- | :--- |
| `apple-minimal` | `minimal-tech` | 120 BPM · D Major | 音乐厅木质马林巴 + 柔和无刺耳点击底鼓 + 木质 Rimshot + 切分沙锤 | 硬件/开发工具发布会、极简浅纸风、Apple/Linear 演示 |
| `bright-tech` | `minimal-tech` | 124 BPM · C Major | 清脆钟琴马林巴 + 轻盈切分打击乐 | 现代 SaaS、效率应用、产品更新日志 |
| `synthwave-drive` | `synthwave` | 120 BPM · A Minor | 80 年代门控大混响军鼓 + 8 分锯齿波驱动贝斯 + 宽立体声 Supersaw + 复古模拟主音 | 暗黑科技、AI 算力、GPU/WebGL 视觉秀 |
| `future-bass` | `future-bass` | 120 BPM · F Minor | 半拍重击军鼓 + 808 滑音超低音 + LFO 律动 Supersaw 大和弦 + 1/32 踩镲 Roll | 高能闪切、视觉大片、强 Drop 节奏短视频 |
| `cyber-pulse` | `future-bass` | 128 BPM · A Minor | 高速 128 BPM 电子 808 + 强泵感超级锯齿波 | 极客硬核快剪、高密度动效合集 |
| `lofi-warm` | `lofi-hop` | 96 BPM · Eb Major | 磁带微颤音电钢 + `swing=0.16` 摇摆 Boom-Bap 鼓点 + 轻微黑胶空气底噪 | 独立工作室、手作治愈、创作者故事 |
| `cinematic-pulse` | `cinematic` | 110 BPM · D Minor | 太鼓重击 + 16 分精准时钟滴答 + 跳弓弦乐脉冲 + 宏大弦乐铺底 | 旗舰发布预告、AI 里程碑、电影感片头 |
| `upbeat-pop` | `nu-disco` | 120 BPM · F Major | 四拍迪斯科底鼓 + 多层立体声拍手 + 弹性八度合成贝斯 + 电钢拨弦 | 潮流活泼、萌系角色、百变皮肤换装 |

### 生成式呼应主旋律（`--seed` 与 `--variation`）
即使使用同一套预设，传入不同的 `--seed`（或在 `timeline.json` 的 `music.seed` 中指定整数），引擎都会在当前调式的协和五声音阶上生成一段 **独一无二的 4 小节呼应式主旋律（Call-and-Response Hook）**，并保证同 seed 100% 比特级确定复现：

```sh
python3 scripts/audio_synth.py \
  --timeline ./work/timeline.json \
  --vo-dir ./work/vo \
  --preset apple-minimal \
  --seed 2026 \
  --variation auto \
  --out ./work/master_audio.wav \
  --write-fft ./work/audio_fft.json
```

- `--variation auto`（默认）：副歌与律动段融入 seed 主旋律 Hook。
- `--variation minimal`：大幅精简主旋律，为高密度口播留出干净中频。
- `--variation preset`：严格使用 `chord-progressions.json` 里的经典固定琶音。

---

## 二、外挂任意 BGM 混音模式（`--bgm-file`）

当你已有满意的配乐（如免版权音乐库、Suno / Udio / Gemini Lyria 生成的原创纯音乐 `.mp3 / .wav / .m4a / .flac`），直接传入 `--bgm-file`（或在 `timeline.json` 的 `music.bgmFile` 中声明）：

```sh
python3 scripts/audio_synth.py \
  --timeline ./work/timeline.json \
  --vo-dir ./work/vo \
  --bgm-file ./assets/my_custom_bgm.mp3 \
  --bgm-offset 14.5 \
  --bgm-gain 0.58 \
  --duck-amount 0.48 \
  --out ./work/master_audio.wav \
  --write-fft ./work/audio_fft.json
```

脚本会自动完成全部后期处理：
1. **任意格式无损解码**：通过 FFmpeg 管道直接解码为 `48kHz Stereo float64`（零临时文件）。
2. **智能起止与等功率循环淡接**：支持 `--bgm-offset` 直接从副歌高潮切入；若原曲短于视频时长，自动以 `2.0s` 等功率正余弦交叉淡入淡出无缝循环（加 `--no-bgm-loop` 可关闭）；结尾自动柔和音乐淡出。
3. **自动 RMS 响度校准**：先将任意来源的 BGM 校准到统一基准床底（`-16 dBFS RMS`），再叠入 `sfx` 与 `voClips`，避免不同外挂曲目音量忽大忽小。
4. **保留完整拟音、闪避与频谱**：照常叠加帧级 SFX、执行人声侧链闪避、输出 `-14 LUFS` 母带，并从最终成品混音抽出真实 60fps FFT 频谱 JSON 驱动画面律动。

---

## 三、常用音乐段落编排模板（Section Map）

在 `timeline.json` 的 `music.sections` 中指定每个小节的能量等级（纯代码模式下生效）：

| 段落类型 | 编配意图 | 适用画面 |
| :--- | :--- | :--- |
| `intro` | 精简和弦 + 轻打击乐 / 响指 / 时钟滴答 | 墨滴弹跳、简洁问候、悬念开场 |
| `build` | 军鼓/鼓边由 4 分 → 16 分加密滚奏 + 上升 Riser | 光环蓄力、进入高潮闪切前的 1 小节铺垫 |
| `chorus` | 全频段能量全开（鼓组 + 主旋律 Hook + 宽声场 Pad / Supersaw） | 高频闪切、整屏转场秀、核心高潮段 |
| `groove` | 稳健底鼓与贝斯推进，中频给口播留空间 | 真实 UI 演示、技术原理拆解、旁白密集段 |
| `outro` | 下拍收束 + 开放镲 / 太鼓 + 温暖大九/小九终止和弦长音 | 品牌 Logo 定格 + CTA 指令尾板 |

---

## 四、定制动效音效（SFX）速查表

在 `timeline.json` 的 `sfx` 数组中按秒数自由配置（纯代码与外挂 BGM 模式均生效）：

| `type` | 声学特征 | 适用画面动作 |
| :--- | :--- | :--- |
| `boing` | 低→高频弹性滑音 + 轻微抖动泛音 | 圆点落地弹跳、角色 Q 弹按压、连击反馈 |
| `pop` | 极短快速上扫气泡音（80–110ms） | 轮廓形变、卡片弹出、闪切切换、属性变更 |
| `click` | 高频清脆双谐波短脉冲（45ms） | 皮肤切换、鼠标/手指点击 UI 按钮、故障快切 |
| `whoosh` | 带通噪声正弦包络扫过（300ms） | 大幕转场、镜头甩镜推拉、页面飞入 |
| `sparkle` | 上行五声音阶钟琴串音 + 高八度泛音 | 星光特效、光环开启、渲染 100% 完成、CTA 扫光 |
| `riser` | 指数上扬音高 + 渐强滤波噪声 | 重大高潮前的 1–1.5 秒能量蓄力 |

---

## 五、人声自动闪避（Sidechain Ducking）与母带标准化

为了让旁白**字字清晰**，同时音乐**动感不发虚**：
1. 统计所有配音片段激活区间（前扩 `60ms`、后扩 `140ms`）；
2. 用 `90ms` 滑动平均窗口平滑包络 `duck_env`；
3. 对 BGM 乘以 `1 - duck_amount * duck_env`（默认 `0.46`，人声出现时平滑下压约 `-5.3 dB`，话音间隙瞬间弹回）；
4. 混音总轨经 `0.85` 软膝限幅器（`tanh`）防削波；
5. 最终经 FFmpeg 做 `3200Hz +1.2dB` 轻微空气感提亮 + `loudnorm=I=-14:TP=-1.2:LRA=7` 标准化到短视频 / B站 / YouTube 通用广播响度。

---

## 六、导出 60fps 真实音频 FFT 频谱（驱动声浪与光环律动）

在混音命令后追加 `--write-fft`，`scripts/audio_synth.py` 会在混音完成后用 NumPy 对最终立体声主轨跑 2048 点 Hann 窗对数分频 FFT（`40Hz – 14kHz`，默认 `24` 频段、`60fps`），带起音/释音平滑包络，直接输出轻量 JSON。舞台页面引入 [motion-core.js](../examples/motion-recipes/motion-core.js) 后调用 `VibeMotion.sampleFFT(fftData, t)` 即可拿到当前秒数的 24 段频谱及 `bass / mid / treble / energy` 标量（参考 [35-audio-fft-reactive.html](../examples/motion-recipes/35-audio-fft-reactive.html)）。
