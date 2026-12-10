# 07 · Encoding Standards, Visual QA & Publishing Kit (编码规范、质检与宣发包)

## 一、全平台兼容的黄金 FFmpeg 压制参数

通过 `image2pipe` 输入 MJPEG（全范围 `yuvj420p`）时，**必须显式转为标准广播电视范围 `yuv420p` + `bt709`**，否则在 Apple QuickTime、Safari、微信 iOS 端可能出现画面发灰或对比度偏移！

标准参数（已内置于 [scripts/render_video.mjs](../scripts/render_video.mjs)）：

```sh
ffmpeg -y \
  -f image2pipe -vcodec mjpeg -framerate 60 -i - \
  -i master_audio.wav \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" \
  -c:v libx264 -preset medium -crf 17 \
  -pix_fmt yuv420p -profile:v high -level 4.2 \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart \
  -shortest output.mp4
```

### 可选增强：电影光学快门动态模糊（`--motion-blur`）
当影片包含高速旋转、弧线飞牌或大幅 3D 翻镜时，可给 `render_video.mjs` 传入 `--motion-blur 4`（或 `8`）与 `--shutter-angle 180`（经典电影 180° 快门角）：渲染器会在每一帧的快门窗口内采集多个确定性子帧，经由 FFmpeg 原生 `tmix` 光学均值混合后输出标准 60fps，获得真正物理准确的旋转/弧线/缩放运动模糊（不限于直线方向）。

```sh
node scripts/render_video.mjs \
  --stage-dir ./work --stage stage.html \
  --fps 60 --duration 12.0 \
  --motion-blur 4 --shutter-angle 180 \
  --audio ./work/master_audio.wav --out ./out/promo_blur.mp4
```

## 二、发布前必跑 QA 质检清单

使用 [scripts/qa_inspect.sh](../scripts/qa_inspect.sh) 一键完成：

```sh
bash scripts/qa_inspect.sh ./out/promo.mp4 ./work/qa
```

核验要点：
1. **流参数核验（`ffprobe`）**：
   - `codec_name=h264`, `pix_fmt=yuv420p`, `color_space=bt709`, `color_range=tv`
   - `r_frame_rate=60/1`（或指定帧率）
   - 视频流与音频流 `duration` 误差 `< 0.05s`
2. **音频响度核验（`volumedetect`）**：
   - `max_volume <= -1.0 dB`（绝不削波破音）
   - `mean_volume` 在 `-14 dB ~ -18 dB` 之间（饱满不炸耳）
3. **视觉抽帧网格核验（Contact Sheet）**：
   - 脚本自动等间隔抽取 12 帧拼成 `contact_sheet.jpg`，Agent/创作者打开大图检查：有无空白帧、有无文字溢出、有无 UI 遮挡、字幕是否居中清晰。

## 三、高点击率封面图公式（直接用同一套代码引擎渲染）

不要截模糊的视频帧当封面，专门用 `cover.html` 实机渲染无损 PNG，提供 3 种尺寸：
- **小红书 3:4**（`1242×1656`）：顶品牌+纯代码标签 → 2 行超大对比主标题 → `3×2` 产品高光卡片墙 → 底部 3 个核心数字卖点。
- **抖音 / 视频号 9:16**（`1080×1920`）：上下增加 `136px / 150px` 安全留白，防止信息流裁切。
- **B站 / YouTube / GitHub 16:9**（`1920×1080`）：左文右图 4:6 构图，展示核心命令或一句话定位。

## 四、社媒宣发文案结构模板

每次交付视频时，按平台差异一次性给出可直接复制的宣发包：
1. **标题（4–6 个备选）**：
   - **反差吸睛型**（小红书/抖音）：`不画一张图！我用纯代码写了个 [核心卖点] 网站，[最强质感] 绝了✨`
   - **硬核实用型**（B站/GitHub）：`【开源】纯代码实现 [核心能力]！[技术栈]，[数量亮点] 一键接入`
2. **正文描述**：
   - 第 1 句制造好奇心（零素材/纯代码/一行接入）；
   - 中间 3–4 条带 Emoji 的硬核特性清单；
   - 结尾给出**可执行的体验方式**（网址 / `npx` 命令 / GitHub 地址）+ 一句引导评论互动的问题。
3. **标签（6–10 个）**：泛流量大词（`#独立开发 #开源项目 #宝藏网站`）+ 垂直技术/设计词（`#前端开发 #WebGL #创意编程 #交互设计`）。
