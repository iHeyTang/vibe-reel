#!/usr/bin/env python3
"""
Config-driven Voiceover Generator for Vibe Reel.

Usage:
  uvx --with edge-tts python3 scripts/tts_generate.py --script script.json --out-dir ./work/vo
  python3 scripts/tts_generate.py --script script.json --out-dir ./work/vo --provider say

script.json format:
{
  "provider": "edge-tts",
  "voice": "zh-CN-XiaoyiNeural",
  "rate": "+12%",
  "pitch": "+3Hz",
  "lines": [
    { "id": "vo_01", "text": "你好，来认识一下 Mofli！" }
  ]
}
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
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


async def synth_edge_tts(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str]]:
    import edge_tts

    voice = cfg.get("voice", "zh-CN-XiaoyiNeural")
    rate = cfg.get("rate", "+12%")
    pitch = cfg.get("pitch", "+3Hz")
    raw_files = []
    for line in lines:
        raw_mp3 = os.path.join(out_dir, f"{line['id']}.mp3")
        comm = edge_tts.Communicate(
            line["text"],
            voice=line.get("voice", voice),
            rate=line.get("rate", rate),
            pitch=line.get("pitch", pitch),
        )
        await comm.save(raw_mp3)
        raw_files.append((line, raw_mp3))
    return raw_files


def synth_macos_say(lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str]]:
    voice = cfg.get("sayVoice", "Tingting")
    rate_wpm = str(cfg.get("sayRate", 215))
    raw_files = []
    for line in lines:
        raw_aiff = os.path.join(out_dir, f"{line['id']}.aiff")
        subprocess.run(
            ["say", "-v", line.get("sayVoice", voice), "-r", rate_wpm, "-o", raw_aiff, line["text"]],
            check=True,
        )
        raw_files.append((line, raw_aiff))
    return raw_files


# Extension point: register additional providers (e.g. gemini-tts, elevenlabs, cosyvoice)
def run_provider(provider: str, lines: list[dict], out_dir: str, cfg: dict) -> list[tuple[dict, str]]:
    if provider == "edge-tts":
        return asyncio.run(synth_edge_tts(lines, out_dir, cfg))
    if provider == "say":
        return synth_macos_say(lines, out_dir, cfg)
    raise ValueError(f"Unsupported TTS provider: {provider}. Add a handler in scripts/tts_generate.py.")


def main():
    parser = argparse.ArgumentParser(description="Generate cleaned 48kHz voiceover WAVs and durations.json")
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--out-dir", required=True, help="Directory for output WAVs and durations.json")
    parser.add_argument("--provider", default=None, help="Override TTS provider (edge-tts | say)")
    args = parser.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    provider = args.provider or cfg.get("provider", "edge-tts")
    lines = cfg["lines"]

    raw_items = run_provider(provider, lines, args.out_dir, cfg)
    durations = []
    for line, raw_path in raw_items:
        out_wav = os.path.join(args.out_dir, f"{line['id']}.wav")
        dur = clean_and_measure_wav(raw_path, out_wav)
        durations.append({
            "id": line["id"],
            "text": line["text"],
            "duration": round(dur, 4),
            "wav": out_wav,
        })
        print(f"{line['id']}: {dur:.3f}s -> {out_wav}")

    dur_path = os.path.join(args.out_dir, "durations.json")
    with open(dur_path, "w", encoding="utf-8") as f:
        json.dump(durations, f, ensure_ascii=False, indent=2)
    print(f"Wrote durations summary: {dur_path}")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        print(f"Missing dependency ({exc}). For edge-tts, run with: uvx --with edge-tts python3 ...", file=sys.stderr)
        sys.exit(2)
