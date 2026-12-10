#!/usr/bin/env python3
"""
Config-driven Voiceover Generator for Vibe Reel (with Word-Level Caption Timestamps).

Usage:
  uvx --with edge-tts python3 scripts/tts_generate.py --script script.json --out-dir ./work/vo --write-captions ./work/captions.json
  python3 scripts/tts_generate.py --script script.json --out-dir ./work/vo --provider say --write-captions ./work/captions.json

script.json format:
{
  "provider": "edge-tts",
  "voice": "zh-CN-XiaoyiNeural",
  "rate": "+12%",
  "pitch": "+3Hz",
  "lines": [
    { "id": "vo_01", "text": "纯代码也能做出电影级宣传片！" }
  ]
}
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


async def synth_edge_tts(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, list[dict]]]:
    import edge_tts

    voice = cfg.get("voice", "zh-CN-XiaoyiNeural")
    rate = cfg.get("rate", "+12%")
    pitch = cfg.get("pitch", "+3Hz")
    supports_boundary = "boundary" in inspect.signature(edge_tts.Communicate.__init__).parameters

    raw_files = []
    for line in lines:
        raw_mp3 = os.path.join(out_dir, f"{line['id']}.mp3")
        kwargs = {
            "voice": line.get("voice", voice),
            "rate": line.get("rate", rate),
            "pitch": line.get("pitch", pitch),
        }
        if supports_boundary:
            kwargs["boundary"] = "WordBoundary"
        comm = edge_tts.Communicate(line["text"], **kwargs)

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
        raw_files.append((line, raw_mp3, raw_words))
    return raw_files


def synth_macos_say(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, list[dict]]]:
    voice = cfg.get("sayVoice", "Tingting")
    rate_wpm = str(cfg.get("sayRate", 215))
    raw_files = []
    for line in lines:
        raw_aiff = os.path.join(out_dir, f"{line['id']}.aiff")
        subprocess.run(
            ["say", "-v", line.get("sayVoice", voice), "-r", rate_wpm, "-o", raw_aiff, line["text"]],
            check=True,
        )
        raw_files.append((line, raw_aiff, []))
    return raw_files


# Extension point: register additional providers (e.g. gemini-tts, elevenlabs, cosyvoice)
def run_provider(provider: str, lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str, list[dict]]]:
    if provider == "edge-tts":
        return asyncio.run(synth_edge_tts(lines, out_dir, cfg))
    if provider == "say":
        return synth_macos_say(lines, out_dir, cfg)
    raise ValueError(f"Unsupported TTS provider: {provider}. Add a handler in scripts/tts_generate.py.")


def main():
    parser = argparse.ArgumentParser(description="Generate cleaned 48kHz voiceover WAVs, durations.json, and word captions")
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--out-dir", required=True, help="Directory for output WAVs and durations.json")
    parser.add_argument("--provider", default=None, help="Override TTS provider (edge-tts | say)")
    parser.add_argument("--write-captions", default=None, help="Optional output path for karaoke word-level captions JSON")
    args = parser.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    provider = args.provider or cfg.get("provider", "edge-tts")
    lines = cfg["lines"]

    raw_items = run_provider(provider, lines, args.out_dir, cfg)
    durations = []
    caption_lines = []
    for line, raw_path, raw_words in raw_items:
        out_wav = os.path.join(args.out_dir, f"{line['id']}.wav")
        dur = clean_and_measure_wav(raw_path, out_wav)
        if raw_words:
            words = normalize_word_boundaries(raw_words, dur)
            timing_source = "edge-tts"
        else:
            words = estimate_word_timings(line["text"], dur)
            timing_source = "estimated"

        entry = {
            "id": line["id"],
            "text": line["text"],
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
        print(f"{line['id']}: {dur:.3f}s ({len(words)} words, {timing_source}) -> {out_wav}")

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


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        print(f"Missing dependency ({exc}). For edge-tts, run with: uvx --with edge-tts python3 ...", file=sys.stderr)
        sys.exit(2)
