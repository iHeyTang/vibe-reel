# 02 · Audio: Voiceover & TTS (配音脚本、引擎与人声精修)

## 一、如何写适合“动感明快”宣传片的旁白脚本

1. **短句断气，节奏感优先**：每句控制在 **12–28 个汉字**（约 2.0–5.5 秒），用逗号/顿号制造清晰停顿，方便画面卡点切换。
2. **前 3 秒必须有钩子**：
   - 开场问候式（品牌建立）：`你好，来认识一下，[产品名]！`（约 2 秒）→ 紧接转场爆点；
   - 痛点/反差开场：`不画一张图！全是纯代码写出来的！`；
   - 列举式闪切：`一秒百变！小巫师、音乐家、奶团子、小狐仙——全都是纯代码写的！`（列举词与画面闪切一一对应）。
3. **为音乐和视觉留白**：相邻两句旁白之间预留 **0.5s – 1.4s** 的呼吸间隙，让鼓点过门（Drum Fill）、视觉大爆点或音效（Sparkle/Whoosh）完整露出来。
4. **中英混排与中文分词/多音字避坑（极其重要！）**：
   - 英文品牌名/专业词前后加逗号或空格（如 `认识一下，Mofli！`、`打开 Mofli Studio，`），防止中文 TTS 吞音连读；
   - 阿拉伯数字有时会被读偏，关键数字写成中文（如 `四十六款`、`十二色`）更稳妥；
   - **严防中文新词粘连错分与多音字读偏**：`edge-tts` 遇到高密度 4–6 字科技组合词（如 `整屏丝滑转场`、`纯代码`、`横屏母版`）时，分词器可能错误拆成 `整屏丝 | 滑转场`、`纯代 | 码`、`横屏母 | 版`，不仅把「丝滑/代码/母版」拆开读，还会诱发多音字读错（如「转场」的「转」被读成 4 声 `zhuàn`）；
   - **正确修法**：用 **自然顺口短词替换**（如 `纯代码` → `只用代码`，`横屏母版` → `横屏大片`）或加 **自然停顿逗号**（`整屏，丝滑转场！`），并在 `script.json` 里用可选字段 **`spokenText`** 把发音文本与屏幕展示文本 `text` 解耦。**切忌在汉字中间插普通空格或零宽空格**，那会导致 `edge-tts` 在字间生硬卡顿！
   - **听音必检（Listen-Before-Mix）**：跑完 `tts_generate.py` 后务必检查终端打印的 `tokens:` 与 `[TTS QA WARN]` 告警（支持 `--strict-audit` 门禁），并在进入混音和视频渲染前直接抽听（多模态 `read_file` 听音）所有 `vo_*.wav` 干声，确保零断词、零多音字跑调。

## 二、TTS 引擎选型矩阵（可扩展）

| 引擎 | 音质与表现力 | 依赖与成本 | 推荐场景 |
| :--- | :--- | :--- | :--- |
| **`edge-tts`（默认首选）** | 神经网络音质，自然活泼，中英混排极佳 | 免费，需联网（`uvx --with edge-tts`） | 绝大多数中英文产品宣传片 |
| **Gemini TTS (`gemini-api tts`)** | 极高表现力，支持多角色对话与风格提示 | 需 Gemini API Key | 需要情绪演绎、双人对话或广播级质感 |
| **macOS `say`（离线兜底）** | 机械感偏重（除非本机已下载 Enhanced/Siri 语音） | 100% 离线零依赖 | 无网环境快速出样片测试节奏 |
| **ElevenLabs / CosyVoice / FishAudio** | 电影级/音色克隆 | 需 API 或本地 GPU | 品牌专属固定声优 IP |

### `edge-tts` 常用高表现力中文音色推荐

| 风格定位 | Voice ID | 推荐参数 |
| :--- | :--- | :--- |
| **动感明快女声（商业科技/潮玩首选）** | `zh-CN-XiaoyiNeural` | `rate="+12%"`, `pitch="+3Hz"` |
| **温暖亲切女声（效率工具/生活方式）** | `zh-CN-XiaoxiaoNeural` | `rate="+8%"`, `pitch="+1Hz"` |
| **阳光活力男声（极客/游戏/开发者工具）** | `zh-CN-YunxiNeural` | `rate="+10%"`, `pitch="+2Hz"` |
| **沉稳专业男声（企业级/硬核技术发布）** | `zh-CN-YunyangNeural` | `rate="+6%"`, `pitch="+0Hz"` |
| **英文科技发布会感** | `en-US-AvaNeural` / `en-US-AndrewNeural` | `rate="+8%"`, `pitch="+0Hz"` |

## 三、人声干声精修链（FFmpeg 标准管线）

TTS 原始 MP3 往往带有首尾多余静音、轻微低频轰鸣和句间音量起伏。`scripts/tts_generate.py` 会自动执行标准处理链：

```text
silenceremove(去开头静音: -45dB / 0.02s)
  ──▶ areverse + silenceremove + areverse (去尾部静音: -45dB / 0.04s)
  ──▶ highpass=f=85 (切除 85Hz 以下无用次低频，给贝斯和底鼓让位)
  ──▶ acompressor=threshold=-16dB:ratio=2.8:attack=5:release=60:makeup=2 (让字字饱满贴耳)
  ──▶ 统一重采样为 48000 Hz Mono WAV
```

## 四、使用 `scripts/tts_generate.py`

准备一个 JSON 台词表 `script.json`：

```json
{
  "provider": "edge-tts",
  "voice": "zh-CN-XiaoyiNeural",
  "rate": "+12%",
  "pitch": "+3Hz",
  "lines": [
    { "id": "vo_01", "text": "你好，来认识一下，Mofli！" },
    { "id": "vo_02", "text": "一秒百变！全都是纯代码写的！" }
  ]
}
```

执行生成并测量时长（若使用 `edge-tts` 需联网；用 `--provider say` 可纯离线运行；加 `--write-captions` 可同步导出词级时间戳直接驱动卡拉 OK 字幕）：

```sh
uvx --with edge-tts python3 scripts/tts_generate.py \
  --script script.json \
  --out-dir ./work/vo \
  --write-captions ./work/captions.json
```

脚本会在 `./work/vo/` 输出每句精修后的 `.wav` 文件以及含 `words` 词级时间戳的 `durations.json`（`edge-tts` 原生捕获 `WordBoundary` 并自动对齐去静音后的时长；离线 `say` 自动按字符占比估算），可直接用于编排 `timeline.json` 和驱动 `18-karaoke-captions.html`。

## 五、扩展新配音引擎

在 `scripts/tts_generate.py` 中新增一个 `synth_<provider>(text, out_path, cfg)` 函数并注册到 `PROVIDERS` 字典即可，所有去静音、压缩、重采样和 `durations.json` 测时逻辑自动复用。
