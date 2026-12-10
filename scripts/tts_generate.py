#!/usr/bin/env python3
"""
Config-driven Voiceover Generator for Vibe Reel (with Word-Level Caption Timestamps
and Built-in Chinese WordBoundary / Polyphone Pronunciation QA Auditor).

Usage:
  uvx --with edge-tts python3 scripts/tts_generate.py \
    --script script.json --out-dir ./work/vo --write-captions ./work/captions.json
  python3 scripts/tts_generate.py \
    --script script.json --out-dir ./work/vo --provider say --write-captions ./work/captions.json

script.json format:
{
  "provider": "edge-tts",
  "voice": "zh-CN-YunxiNeural",
  "rate": "+12%",
  "pitch": "+2Hz",
  "lines": [
    {
      "id": "vo_01",
      "text": "百叶窗、甩镜模糊、3D翻转、故障快切，整屏丝滑转场！",
      "spokenText": "百叶窗、甩镜模糊、3D翻转、故障快切，整屏，丝滑转场！"
    }
  ]
}
Note: `spokenText` is optional. When provided, TTS speaks `spokenText` (e.g., adding a
natural comma to prevent tokenizer glueing or polyphone misreads) while `captions.json`
preserves clean display `text`.
"""
from __future__ import annotations

import argparse
import asyncio
import inspect
import json
import os
import re
import subprocess
import sys

# Common 2-char Chinese words frequently split by neural TTS tokenizers inside dense 4-6 char tech phrases
PROTECTED_ZH_WORDS = {
    "丝滑", "转场", "代码", "母版", "横屏", "竖屏", "整屏", "全屏", "爆款", "动效", "动画",
    "特效", "配乐", "配音", "字幕", "高亮", "逐词", "词级", "切换", "一键", "直出", "渲染",
    "精准", "可控", "物理", "弹簧", "切线", "飞行", "翻转", "模糊", "故障", "快切", "极简",
    "电影", "大片", "宣传", "设计", "引擎", "皮肤", "美术", "原子", "框架", "曲线", "声场",
    "律动", "极光", "颗粒", "尾板", "指令", "时间", "节点", "流光", "边框", "对比", "拉帘",
    "揭幕", "牌堆", "视差", "空间", "聚焦", "提示", "生成", "交互", "体验", "合集", "收尾",
    "入场", "节奏", "闪切", "矩阵", "演示", "数据", "图表", "标题", "遮罩", "滚轮", "软件",
    "剪辑", "原生", "依赖", "风格", "模板", "模版", "音画", "同步", "母带", "频谱",
}

# Common 3-char dictionary words that legitimately contain a polyphone and should not trigger noise
SAFE_3CHAR_ZH = {"宣传片", "电影级", "设计师", "发布会", "时间轴", "工作流", "分辨率", "高帧率"}

# High-risk Chinese polyphones prone to tone/reading errors when glued into non-dictionary tokens
POLYPHONE_CHARS = set("转重长乐行弹切调数着差参模露藏处率量传还发觉空难间")


def clean_and_measure_wav(src_audio: str, out_wav: str) -> float:
    """Trim silence, high-pass at 85Hz, apply gentle vocal compression, convert to 48kHz mono WAV."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", src_audio,
            "-af",
            (
                "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,"
                "areverse,"
                "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,"
                "areverse,"
                "highpass=f=85,"
                "acompressor=threshold=-16dB:ratio=2.8:attack=5:release=60:makeup=2"
            ),
            "-ar", "48000", "-ac", "1",
            out_wav,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1",
            out_wav,
        ]
    ).decode().strip()
    return float(out)


def estimate_word_timings(text: str, duration: float) -> list[dict]:
    """Proportional fallback word tokenizer when a provider does not emit WordBoundary events."""
    tokens = re.findall(r"[A-Za-z0-9]+(?:['.-][A-Za-z0-9]+)*|[\u4e00-\u9fff]{1,2}", text)
    if not tokens:
        return [{"text": text.strip(), "start": 0.0, "end": round(duration, 4)}] if text.strip() else []
    weights = [max(1.0, len(tok) * (0.55 if tok.isascii() else 1.0)) for tok in tokens]
    total_w = sum(weights)
    cursor = 0.0
    words = []
    for tok, w in zip(tokens, weights):
        seg = duration * (w / total_w)
        end = min(duration, cursor + seg)
        words.append({"text": tok, "start": round(cursor, 4), "end": round(end, 4)})
        cursor = end
    if words:
        words[-1]["end"] = round(duration, 4)
    return words


def normalize_word_boundaries(raw_words: list[dict], clean_duration: float) -> list[dict]:
    """Align raw TTS WordBoundary offsets onto the silence-trimmed WAV span [0, clean_duration]."""
    if not raw_words:
        return []
    first_start = raw_words[0]["start"]
    last_end = max(w["end"] for w in raw_words)
    raw_span = max(0.05, last_end - first_start)
    scale = clean_duration / raw_span if raw_span > 0 else 1.0
    aligned = []
    for w in raw_words:
        s = max(0.0, (w["start"] - first_start) * scale)
        e = min(clean_duration, max(s + 0.03, (w["end"] - first_start) * scale))
        aligned.append({"text": w["text"], "start": round(s, 4), "end": round(e, 4)})
    return aligned


def audit_chinese_tokens(line_id: str, spoken_text: str, words: list[dict]) -> list[str]:
    """
    Detect Chinese TTS tokenizer mis-segmentations (e.g. '整屏丝 | 滑转场' splitting '丝滑',
    or '纯代 | 码' splitting '代码') and glued polyphone hazards before audio is mixed.
    """
    warnings: list[str] = []
    toks = [w["text"] for w in words]

    # 1. Check adjacent token seams for split 2-char Chinese words (skip valid 1+1 morpheme pairs like 逐|词)
    for i in range(len(toks) - 1):
        a, b = toks[i], toks[i + 1]
        if not a or not b or (len(a) == 1 and len(b) == 1):
            continue
        seam = a[-1] + b[0]
        if seam in PROTECTED_ZH_WORDS:
            if seam in spoken_text:
                warnings.append(
                    f"[{line_id}] Split Chinese word '{seam}' across '{a} | {b}'! "
                    f"Fix via natural rephrasing or a prosodic comma in `spokenText` (avoid bare spaces)."
                )

    # 2. Check 3+ char glued Chinese tokens containing polyphones (e.g. '滑转场' -> '转' misread as 4th tone!)
    for tok in toks:
        if tok in SAFE_3CHAR_ZH:
            continue
        zh_only = re.findall(r"[\u4e00-\u9fff]", tok)
        if len(zh_only) >= 3:
            risky = [c for c in zh_only if c in POLYPHONE_CHARS]
            if risky:
                warnings.append(
                    f"[{line_id}] Long glued token '{tok}' contains polyphone(s) {''.join(risky)}; "
                    f"listen directly to the WAV to confirm tone/reading."
                )

    # 3. Warn if bare spaces were inserted between adjacent Chinese chars (causes choppy robotic pauses)
    if re.search(r"[\u4e00-\u9fff]\s+[\u4e00-\u9fff]", spoken_text):
        warnings.append(
            f"[{line_id}] Bare whitespace between Chinese characters in spokenText can create choppy pauses; "
            f"prefer natural rephrasing or Chinese punctuation (，/、)."
        )

    return warnings


async def synth_edge_tts(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, str, list[dict]]]:
    import edge_tts

    voice = cfg.get("voice", "zh-CN-XiaoyiNeural")
    rate = cfg.get("rate", "+12%")
    pitch = cfg.get("pitch", "+3Hz")
    supports_boundary = "boundary" in inspect.signature(edge_tts.Communicate.__init__).parameters

    raw_files = []
    for line in lines:
        raw_mp3 = os.path.join(out_dir, f"{line['id']}.mp3")
        spoken = line.get("spokenText", line["text"])
        kwargs = {
            "voice": line.get("voice", voice),
            "rate": line.get("rate", rate),
            "pitch": line.get("pitch", pitch),
        }
        if supports_boundary:
            kwargs["boundary"] = "WordBoundary"
        comm = edge_tts.Communicate(spoken, **kwargs)

        raw_words: list[dict] = []
        with open(raw_mp3, "wb") as audio_f:
            async for chunk in comm.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    audio_f.write(chunk["data"])
                elif ctype == "WordBoundary":
                    start_s = chunk.get("offset", 0) / 1e7
                    dur_s = chunk.get("duration", 0) / 1e7
                    tok = str(chunk.get("text", "")).strip()
                    if tok:
                        raw_words.append({"text": tok, "start": start_s, "end": start_s + dur_s})
        raw_files.append((line, spoken, raw_mp3, raw_words))
    return raw_files


def synth_macos_say(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, str, list[dict]]]:
    voice = cfg.get("sayVoice", "Tingting")
    rate_wpm = str(cfg.get("sayRate", 215))
    raw_files = []
    for line in lines:
        raw_aiff = os.path.join(out_dir, f"{line['id']}.aiff")
        spoken = line.get("spokenText", line["text"])
        subprocess.run(
            ["say", "-v", line.get("sayVoice", voice), "-r", rate_wpm, "-o", raw_aiff, spoken],
            check=True,
        )
        raw_files.append((line, spoken, raw_aiff, []))
    return raw_files


# Extension point: register additional providers (e.g. gemini-tts, elevenlabs, cosyvoice)
def run_provider(provider: str, lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, str, list[dict]]]:
    if provider == "edge-tts":
        return asyncio.run(synth_edge_tts(lines, out_dir, cfg))
    if provider == "say":
        return synth_macos_say(lines, out_dir, cfg)
    raise ValueError(f"Unsupported TTS provider: {provider}. Add a handler in scripts/tts_generate.py.")


def main():
    parser = argparse.ArgumentParser(
        description="Generate cleaned 48kHz voiceover WAVs, durations.json, word captions & pronunciation QA audit"
    )
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--out-dir", required=True, help="Directory for output WAVs and durations.json")
    parser.add_argument("--provider", default=None, help="Override TTS provider (edge-tts | say)")
    parser.add_argument("--write-captions", default=None, help="Optional output path for karaoke word-level captions JSON")
    parser.add_argument(
        "--strict-audit",
        action="store_true",
        help="Exit with non-zero code if Chinese tokenizer split-word warnings are detected",
    )
    args = parser.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    provider = args.provider or cfg.get("provider", "edge-tts")
    lines = cfg["lines"]

    raw_items = run_provider(provider, lines, args.out_dir, cfg)
    durations = []
    caption_lines = []
    all_warnings: list[str] = []

    for line, spoken, raw_path, raw_words in raw_items:
        out_wav = os.path.join(args.out_dir, f"{line['id']}.wav")
        dur = clean_and_measure_wav(raw_path, out_wav)
        if raw_words:
            words = normalize_word_boundaries(raw_words, dur)
            timing_source = "edge-tts"
        else:
            words = estimate_word_timings(line["text"], dur)
            timing_source = "estimated"

        line_warnings = audit_chinese_tokens(line["id"], spoken, words)
        all_warnings.extend(line_warnings)

        entry = {
            "id": line["id"],
            "text": line["text"],
            "spokenText": spoken,
            "duration": round(dur, 4),
            "wav": out_wav,
            "wordTimingSource": timing_source,
            "words": words,
        }
        durations.append(entry)
        caption_lines.append({
            "id": line["id"],
            "text": line["text"],
            "duration": round(dur, 4),
            "wordTimingSource": timing_source,
            "words": words,
        })
        tok_preview = " | ".join(w["text"] for w in words)
        print(f"{line['id']}: {dur:.3f}s ({len(words)} words, {timing_source}) -> {out_wav}")
        print(f"   tokens: {tok_preview}")

    dur_path = os.path.join(args.out_dir, "durations.json")
    with open(dur_path, "w", encoding="utf-8") as f:
        json.dump(durations, f, ensure_ascii=False, indent=2)
    print(f"Wrote durations summary: {dur_path}")

    if args.write_captions:
        cap_dir = os.path.dirname(os.path.abspath(args.write_captions))
        if cap_dir:
            os.makedirs(cap_dir, exist_ok=True)
        with open(args.write_captions, "w", encoding="utf-8") as f:
            json.dump({"lines": caption_lines}, f, ensure_ascii=False, indent=2)
        print(f"Wrote karaoke captions: {args.write_captions}")

    if all_warnings:
        print("\n=== TTS PRONUNCIATION & SEGMENTATION QA WARNINGS ===")
        for w in all_warnings:
            print(f"  [TTS QA WARN] {w}")
        if args.strict_audit:
            sys.exit(1)
    else:
        print("\n[TTS QA OK] Zero Chinese split-word or glued-polyphone hazards detected.")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        print(f"Missing dependency ({exc}). For edge-tts, run with: uvx --with edge-tts python3 ...", file=sys.stderr)
        sys.exit(2)
