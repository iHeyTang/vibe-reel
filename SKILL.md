---
name: vibe-reel
description: >-
  End-to-end programmatic video production toolkit for turning web apps, interactive
  code, SVG/Canvas/WebGL demos, and UI workflows into polished 1080p 60fps promo videos
  with synced voiceover, procedural beat-locked BGM/SFX, multi-ratio layouts (16:9, 9:16,
  3:4), and covers. Use when the user asks to create a promotional video, product demo
  reel, launch teaser, animated showcase, vertical short video, or video cover directly
  from code or a web application.
---

# Vibe Reel

Turn live web code, animations, shaders, and interactive UIs into broadcast-ready 60fps promo videos using an **audio-first, deterministic frame-rendering pipeline** (Playwright + headless Chrome + FFmpeg + procedural Python/NumPy audio + neural TTS).

## Core Principles

1. **Audio-First Beat Locking**: Generate voiceover first, measure exact durations with `ffprobe`, lock every act to integer musical bars (e.g., 120 BPM = 0.5s/beat, 2.0s/bar = exact 30 frames/beat at 60fps), then drive visuals to those timestamps.
2. **Deterministic Time Function**: Never rely on flaky screen recording or real wall-clock timers. Every stage exposes `window.__renderTime(t)` (seconds in -> exact frame out), guaranteeing zero dropped frames even under heavy WebGL2 software shaders.
3. **Real Engine Footage**: Render the project's actual runtime (ESM/Canvas/SVG/WebGL2) and real built UI (using a virtual `requestAnimationFrame` clock) rather than faking mockups.
4. **Preview-Before-Render**: Always render 8–12 hero preview keyframes (`--preview`), visually inspect every scene for safe-zone/overlap/contrast defects, and only then run the full 60fps pipe render.
5. **Universal Delivery**: Encode final MP4s to `H.264 High`, `yuv420p`, `bt709` (`tv` range), `AAC 48kHz 192k`, `+faststart`, with `-14 LUFS` loudness normalization.
6. **Motion-Skin Decoupling (No Aesthetic Lock-In)**: Recipes in `examples/motion-recipes/` are **mathematical motion skeletons**, never a fixed visual template. Do NOT blindly copy their placeholder dot-grid, rounded badges, or icons into a real video—always derive the palette, typography, lighting, surface language, and visual assets from the target product's own identity (or pick/extend a distinct visual language from [resources/palettes.json](./resources/palettes.json), such as light studio paper, dark obsidian tech, warm serif editorial, or neo-brutalist pop).

---

## Standard 6-Step Production Workflow

### Step 1: Audit Target & Plan Storyboard
- Inspect the target project's real visual hooks (live animations, themes, shaders, interactive states, mobile/desktop UI).
- Choose aspect ratio & safe zones from [resources/safe-zones.json](./resources/safe-zones.json) (`16:9` desktop/Bilibili/YouTube, `9:16` Douyin/WeChat Channels/Reels, `3:4` Xiaohongshu covers).
- Draft a punchy, retention-first storyboard (hook in the first 3 seconds!) following [references/04-motion-design-system.md](./references/04-motion-design-system.md) and [references/05-layout-and-composition.md](./references/05-layout-and-composition.md).

### Step 2: Generate Voiceover, Pronunciation QA & Lock Timeline
- Follow [references/02-audio-voiceover.md](./references/02-audio-voiceover.md) to write snappy segmented copy (8–10 short lines, leaving 0.5–1.2s breathing room for visual beats).
- Run [scripts/tts_generate.py](./scripts/tts_generate.py) (optionally with `--write-captions captions.json --strict-audit`) to synthesize clean 48kHz WAV lines, output `durations.json`, capture word-level `WordBoundary` timestamps, and run the built-in **Chinese tokenizer split-word & polyphone QA audit**.
- **Listen-Before-Mix (Mandatory Audio QA)**: Always inspect `[TTS QA WARN]` output AND directly listen to generated `vo_*.wav` files (via multimodal audio read) BEFORE locking `timeline.json` and rendering video! If neural TTS splits a Chinese compound (e.g., `整屏丝|滑转场`, `纯代|码`, `横屏母|版`) or misreads a polyphone (`转` as 4th tone), fix it with **natural phrasing or a prosodic comma** (`整屏，丝滑转场`) via optional `spokenText` in `script.json` (never bare spaces between Chinese chars, which sound choppy).
- Map every act and VO clip onto exact bar boundaries in `timeline.json` (see schema in [examples/project-starter/timeline.json](./examples/project-starter/timeline.json)).

### Step 3: Synthesize Multi-Genre BGM (or Mix External BGM), SFX & Master Mix
- Follow [references/03-audio-bgm-sfx.md](./references/03-audio-bgm-sfx.md). **Never reuse the same BGM preset blindly across projects!** Choose a matching genre engine (`--list-presets` lists 8 presets across 6 independent DSP engines: `minimal-tech`, `synthwave`, `future-bass`, `lofi-hop`, `cinematic`, `nu-disco`) and pass a fresh `--seed` for a unique call-and-response melodic hook — **OR** pass `--bgm-file <track.mp3|wav>` (e.g. Suno, Lyria, or royalty-free music) with optional `--bgm-offset`.
- Run [scripts/audio_synth.py](./scripts/audio_synth.py) (optionally with `--write-fft audio_fft.json` for 60fps audio-reactive visuals) to synthesize or mix BGM, frame-exact SFX (`boing`, `pop`, `click`, `whoosh`, `sparkle`, `riser`), automatic voiceover sidechain ducking, and `-14 LUFS` mastering.
- **Verify audio** before rendering video (listen or inspect `volumedetect` for zero clipping and crisp vocal clarity).

### Step 4: Capture Real Web App UI (If Applicable)
- Follow [references/06-ui-capture-and-webgl.md](./references/06-ui-capture-and-webgl.md).
- Use [scripts/capture_webapp.mjs](./scripts/capture_webapp.mjs) to serve the target app's static `dist/` via Playwright `page.route` (on `127.0.0.1` for secure-context APIs like `crypto.randomUUID()`), lock `requestAnimationFrame` to a virtual clock, inject cursor/touch indicators, and capture jitter-free 60fps UI frames.

### Step 5: Assemble Stage & Inspect Preview Keyframes
- Copy or adapt [examples/project-starter/](./examples/project-starter/), load [examples/motion-recipes/motion-core.js](./examples/motion-recipes/motion-core.js) for zero-dependency 2nd-order `spring()`, OKLCH colors, `noise2D()`, SVG `evolvePath()/followPath()/morphPointsToPath()`, and `sampleFFT()`, and pick animation building blocks from [examples/motion-recipes/](./examples/motion-recipes/).
- Run [scripts/render_video.mjs](./scripts/render_video.mjs) with `--preview` to capture representative keyframes across all acts in ~2–3 seconds.
- Visually inspect every preview image. Fix any text wrapping, safe-zone collisions, card spacing, or contrast issues before full rendering.

### Step 6: Render 60fps Master MP4, Covers & QA
- Run [scripts/render_video.mjs](./scripts/render_video.mjs) with `--fps 60` (and optional `--motion-blur 4 --shutter-angle 180` for true temporal optical shutter blur) to pipe frames directly into FFmpeg (no temp frame clutter).
- Run [scripts/qa_inspect.sh](./scripts/qa_inspect.sh) to verify codec, `yuv420p` BT.709 color metadata, exact A/V duration match, and extract a contact sheet for final visual sign-off.
- Follow [references/07-publishing-and-qa.md](./references/07-publishing-and-qa.md) to render platform covers (`3:4`, `9:16`, `16:9`) and craft platform-tailored titles, captions, and tags.

---

## Reference Map (Load On Demand)

| Topic | Reference File | Key Scripts / Assets |
| :--- | :--- | :--- |
| End-to-end architecture | [01-pipeline-architecture.md](./references/01-pipeline-architecture.md) | [examples/project-starter/](./examples/project-starter/) |
| Voiceover & TTS | [02-audio-voiceover.md](./references/02-audio-voiceover.md) | [scripts/tts_generate.py](./scripts/tts_generate.py) |
| Procedural BGM & SFX | [03-audio-bgm-sfx.md](./references/03-audio-bgm-sfx.md) | [scripts/audio_synth.py](./scripts/audio_synth.py), [resources/chord-progressions.json](./resources/chord-progressions.json) |
| Motion design & physics | [04-motion-design-system.md](./references/04-motion-design-system.md) | [examples/motion-recipes/](./examples/motion-recipes/) |
| Multi-ratio layout & typography | [05-layout-and-composition.md](./references/05-layout-and-composition.md) | [resources/palettes.json](./resources/palettes.json), [resources/safe-zones.json](./resources/safe-zones.json) |
| Real UI capture & WebGL2 | [06-ui-capture-and-webgl.md](./references/06-ui-capture-and-webgl.md) | [scripts/capture_webapp.mjs](./scripts/capture_webapp.mjs) |
| QA, encoding & publishing | [07-publishing-and-qa.md](./references/07-publishing-and-qa.md) | [scripts/render_video.mjs](./scripts/render_video.mjs), [scripts/qa_inspect.sh](./scripts/qa_inspect.sh) |
| Full-screen scene transitions | [08-scene-transitions.md](./references/08-scene-transitions.md) | `19`–`24` full-screen transitions + multi-act compositor |

---

## Extending This Skill

This repository is structured for continuous expansion:
- **New motion patterns**: Keep every recipe **atomically independent** (one distinct motion job per file—never bundle unrelated entrance, showcase, and exit effects together). Add a standalone HTML recipe to `examples/motion-recipes/` implementing `window.__renderTime(t)`, the `?embed=1` controllable message protocol, and responsive `16:9`/`9:16` CSS; register its metadata in `examples/motion-recipes/manifest.json` (auto-discovered by the interactive gallery `index.html`); and run `node scripts/build_previews.mjs --id <recipe-id>` to generate its README preview GIF.
- **New music genres**: Add a chord/tempo/drum preset to `resources/chord-progressions.json` and extend instrument voices in `scripts/audio_synth.py`.
- **New TTS providers**: Add a provider function in `scripts/tts_generate.py` (e.g., Gemini TTS, ElevenLabs, Azure, CosyVoice) and document flags in `references/02-audio-voiceover.md`.
- **New visual themes**: Add palettes to `resources/palettes.json` and safe-zone specs to `resources/safe-zones.json`.
