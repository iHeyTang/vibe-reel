#!/usr/bin/env python3
"""
Procedural Beat-Locked BGM + Custom SFX + Sidechain-Ducked Voiceover Mixer.

Usage:
  python3 scripts/audio_synth.py \
    --timeline ./work/timeline.json \
    --vo-dir ./work/vo \
    --out ./work/master_audio.wav
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import wave
import numpy as np

SR = 48000
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PRESETS_PATH = os.path.join(SCRIPT_DIR, "..", "resources", "chord-progressions.json")


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def one_pole_lp(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    X = np.fft.rfft(x)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(20.0, cutoff_hz)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def bandpass_fft(x: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    X = np.fft.rfft(x)
    H_hp = 1.0 / np.sqrt(1.0 + (lo_hz / np.maximum(freqs, 1.0)) ** 4)
    H_lp = 1.0 / np.sqrt(1.0 + (freqs / hi_hz) ** 4)
    return np.fft.irfft(X * H_hp * H_lp, n=len(x))


def pan_stereo(mono: np.ndarray, pan: float):
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi * 0.25
    return mono * math.cos(angle), mono * math.sin(angle)


def add_stereo(buf: np.ndarray, total_n: int, start_s: float, sig_l: np.ndarray, sig_r: np.ndarray | None = None, gain: float = 1.0):
    if sig_r is None:
        sig_r = sig_l
    i0 = int(round(start_s * SR))
    if i0 >= total_n:
        return
    if i0 < 0:
        sig_l = sig_l[-i0:]
        sig_r = sig_r[-i0:]
        i0 = 0
    i1 = min(total_n, i0 + len(sig_l))
    seg = i1 - i0
    if seg <= 0:
        return
    buf[0, i0:i1] += sig_l[:seg] * gain
    buf[1, i0:i1] += sig_r[:seg] * gain


# ---------------- INSTRUMENT VOICES ----------------
def make_kick(dur=0.28):
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = 48.0 + 110.0 * np.exp(-t * 36.0)
    body = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 10.5)
    click = np.sin(2.0 * np.pi * 920.0 * t) * np.exp(-t * 220.0) * 0.24
    return np.tanh((body + click) * 1.35) * np.minimum(1.0, (dur - t) / 0.01)


def make_clap(rng: np.random.Generator, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for d_ms in (0.0, 9.0, 19.0):
        d_s = d_ms / 1000.0
        mask = t >= d_s
        env[mask] += np.exp(-(t[mask] - d_s) * 90.0) * 0.45
    env += np.exp(-t * 20.0) * 0.55
    cl_l = bandpass_fft(rng.standard_normal(n) * env, 950.0, 6200.0)
    cl_r = bandpass_fft(rng.standard_normal(n) * env, 950.0, 6200.0)
    body = np.sin(2.0 * np.pi * (195.0 + 60.0 * np.exp(-t * 80.0)) * t) * np.exp(-t * 34.0) * 0.25
    return cl_l * 0.65 + body, cl_r * 0.65 + body


def make_hat(rng: np.random.Generator, open_hat=False):
    dur = 0.24 if open_hat else 0.075
    n = int(dur * SR)
    t = np.arange(n) / SR
    metal = (np.sin(2 * np.pi * 6420 * t) + np.sin(2 * np.pi * 8310 * t) + np.sin(2 * np.pi * 10170 * t)) * 0.08
    env = np.exp(-t * (14.0 if open_hat else 62.0)) * np.minimum(1.0, t / 0.0015)
    return bandpass_fft((rng.standard_normal(n) + metal) * env, 6500.0, 15500.0)


def make_snap(rng: np.random.Generator, dur=0.10):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n) * np.exp(-t * 85.0)
    tone = np.sin(2 * np.pi * (2400.0 + 700.0 * np.exp(-t * 120.0)) * t) * np.exp(-t * 65.0)
    return bandpass_fft(noise * 0.7 + tone * 0.35, 1400.0, 5200.0)


def make_rhodes_note(midi: float, dur: float):
    n = int((dur + 0.35) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    tine = np.sin(2 * np.pi * f * 7.0 * t) * np.exp(-t * 24.0) * 0.45
    carrier = np.sin(2 * np.pi * f * t + tine)
    h2 = 0.22 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3.8)
    h3 = 0.07 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 7.0)
    atk = np.minimum(1.0, t / 0.008)
    rel = np.where(t < dur, np.exp(-t * 1.4), np.exp(-dur * 1.4) * np.exp(-(t - dur) * 14.0))
    return (carrier + h2 + h3) * atk * rel


def make_pluck(midi: float, dur: float = 0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    w1 = np.sin(2 * np.pi * f * t) * np.exp(-t * 9.5)
    w2 = 0.32 * np.sin(2 * np.pi * (f * 2.0) * t) * np.exp(-t * 22.0)
    w3 = 0.16 * np.sin(2 * np.pi * (f * 3.98) * t) * np.exp(-t * 48.0)
    return (w1 + w2 + w3) * np.minimum(1.0, t / 0.003)


def make_bass_note(midi: float, dur: float):
    n = int((dur + 0.06) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    sig = np.sin(2 * np.pi * f * t) * 0.85
    for k in range(2, 8):
        if k * f < 6000:
            sig += (0.55 / k) * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (4.0 + k * 5.2))
    atk = np.minimum(1.0, t / 0.005)
    rel = np.where(t < dur, 1.0, np.exp(-(t - dur) * 45.0))
    return np.tanh(sig * 1.15) * atk * rel


def make_sparkle_pad(chord_midis: list[float], dur: float):
    n = int((dur + 0.4) * SR)
    t = np.arange(n) / SR
    left = np.zeros(n)
    right = np.zeros(n)
    for m in chord_midis:
        f = midi_to_hz(m)
        for det, pan in ((-0.004, -0.7), (0.0, 0.0), (0.004, 0.7)):
            fd = f * (1.0 + det)
            w = np.sin(2 * np.pi * fd * t) + 0.35 * np.sin(2 * np.pi * 2 * fd * t) + 0.14 * np.sin(2 * np.pi * 3 * fd * t)
            l, r = pan_stereo(w, pan)
            left += l
            right += r
    env = np.minimum(1.0, t / 0.12) * np.where(t < dur, 1.0, np.exp(-(t - dur) * 6.0))
    return one_pole_lp(left * env, 2400.0) * 0.18, one_pole_lp(right * env, 2400.0) * 0.18


def make_riser(rng: np.random.Generator, dur: float = 1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    freq = 320.0 * (2.0 ** (3.2 * u))
    shimmer = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.20 * (u ** 1.5)
    sw = bandpass_fft(rng.standard_normal(n), 400.0, 5600.0) * (u ** 2.0) * 0.38
    return (sw + shimmer) * np.minimum(1.0, (dur - t) / 0.02)


# ---------------- SFX FOLEY GENERATORS ----------------
def sfx_pop(f0=440.0, f1=1060.0, dur=0.10):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (1.0 - np.exp(-t * 48.0))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38.0) * np.minimum(1.0, t / 0.002)


def sfx_boing(f0=220.0, f1=540.0, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (1.0 - np.exp(-t * 22.0)) + 45.0 * np.sin(2 * np.pi * 24 * t) * np.exp(-t * 14.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t * 12.0) * np.minimum(1.0, t / 0.004)


def sfx_whoosh(rng: np.random.Generator, dur=0.30, up=True):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * (t / dur)) ** 1.5
    lo, hi = (450.0, 4200.0) if up else (260.0, 2600.0)
    return bandpass_fft(rng.standard_normal(n) * env, lo, hi) * 0.45


def sfx_click(f=1900.0, dur=0.045):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t * 125.0)


def sfx_sparkle(midis=(77, 81, 84, 88, 91), spacing=0.048):
    total = spacing * len(midis) + 0.75
    n = int(total * SR)
    left = np.zeros(n)
    right = np.zeros(n)
    for idx, m in enumerate(midis):
        note = make_pluck(m, 0.7) * 0.55
        tn = np.arange(len(note)) / SR
        note += np.sin(2 * np.pi * midi_to_hz(m + 12) * tn) * np.exp(-tn * 9.0) * 0.18
        pan = -0.5 + idx / max(1, len(midis) - 1)
        l, r = pan_stereo(note, pan)
        i0 = int(idx * spacing * SR)
        i1 = min(n, i0 + len(note))
        left[i0:i1] += l[: i1 - i0]
        right[i0:i1] += r[: i1 - i0]
    return left, right


def add_stereo_delay(buf: np.ndarray, total_n: int, delay_l_s=0.375, delay_r_s=0.25, fb=0.25, wet=0.20):
    out = buf.copy()
    dl = int(delay_l_s * SR)
    dr = int(delay_r_s * SR)
    g = wet
    for tap in range(1, 4):
        sh_l = dl * tap
        sh_r = dr * tap
        if sh_l < total_n:
            out[0, sh_l:] += buf[1, : total_n - sh_l] * g
        if sh_r < total_n:
            out[1, sh_r:] += buf[0, : total_n - sh_r] * g
        g *= fb
    return out


def section_for_bar(bar: int, sections: list[dict]) -> str:
    for s in sections:
        if s["fromBar"] <= bar < s["toBar"]:
            return s["type"]
    return "groove"


def export_fft_json(mix: np.ndarray, dur: float, out_path: str, fps: int = 60, bands: int = 24):
    """Extract log-spaced 60fps FFT spectrum bands for audio-reactive visuals (VibeMotion.sampleFFT)."""
    mono = 0.5 * (mix[0] + mix[1])
    total_frames = max(1, int(round(dur * fps)))
    n_fft = 2048
    half = n_fft // 2
    window = np.hanning(n_fft)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / SR)
    edges = np.geomspace(40.0, 14000.0, bands + 1)

    band_slices = []
    for b in range(bands):
        idx = np.where((freqs >= edges[b]) & (freqs < edges[b + 1]))[0]
        if len(idx) == 0:
            nearest = int(np.argmin(np.abs(freqs - 0.5 * (edges[b] + edges[b + 1]))))
            idx = np.array([nearest])
        band_slices.append(idx)

    raw = np.zeros((total_frames, bands), dtype=np.float64)
    padded = np.pad(mono, (half, half), mode="constant")
    for f in range(total_frames):
        center = int(round((f / fps) * SR)) + half
        seg = padded[center - half : center + half]
        if len(seg) < n_fft:
            seg = np.pad(seg, (0, n_fft - len(seg)))
        mag = np.abs(np.fft.rfft(seg * window)) / (n_fft * 0.25)
        for b, idx in enumerate(band_slices):
            raw[f, b] = float(np.sqrt(np.mean(mag[idx] ** 2)))

    # Perceptual log compression + smooth attack/release envelope + peak normalization
    comp = np.log1p(raw * 18.0)
    peak = float(np.percentile(comp, 99.5)) if comp.size else 1.0
    norm = np.clip(comp / max(peak, 1e-6), 0.0, 1.0)
    smoothed = np.zeros_like(norm)
    for f in range(total_frames):
        if f == 0:
            smoothed[f] = norm[f]
        else:
            prev = smoothed[f - 1]
            cur = norm[f]
            smoothed[f] = np.where(cur > prev, 0.65 * cur + 0.35 * prev, 0.28 * cur + 0.72 * prev)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    payload = {
        "fps": fps,
        "bands": bands,
        "duration": round(dur, 4),
        "frames": [[round(float(v), 3) for v in row] for row in smoothed],
    }
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, separators=(",", ":"))
    print(f"Audio FFT spectrum written: {out_path} ({total_frames} frames x {bands} bands @ {fps}fps)")


def main():
    parser = argparse.ArgumentParser(description="Synthesize beat-locked BGM, SFX, and ducked VO master WAV")
    parser.add_argument("--timeline", required=True, help="Path to timeline.json")
    parser.add_argument("--vo-dir", default=None, help="Directory containing <vo>.wav files")
    parser.add_argument("--presets", default=DEFAULT_PRESETS_PATH, help="Path to chord-progressions.json")
    parser.add_argument("--out", required=True, help="Output master WAV path")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--write-fft", default=None, help="Optional JSON path to export 60fps FFT spectrum bands")
    parser.add_argument("--fft-fps", type=int, default=60, help="Frame rate for exported FFT spectrum (default 60)")
    parser.add_argument("--fft-bands", type=int, default=24, help="Number of log-spaced FFT bands (default 24)")
    args = parser.parse_args()

    tl = json.load(open(args.timeline, "r", encoding="utf-8"))
    all_presets = json.load(open(args.presets, "r", encoding="utf-8"))["presets"]

    music_cfg = tl.get("music", {})
    preset_id = music_cfg.get("preset", "upbeat-pop")
    preset = all_presets[preset_id]

    bpm = float(tl.get("bpm", preset["bpm"]))
    beat = 60.0 / bpm
    bar_dur = 4.0 * beat
    dur = float(tl["duration"])
    total_bars = int(math.ceil(dur / bar_dur))
    N = int(round(dur * SR))

    rng = np.random.default_rng(args.seed)

    drums_buf = np.zeros((2, N), dtype=np.float64)
    bass_buf = np.zeros((2, N), dtype=np.float64)
    chords_buf = np.zeros((2, N), dtype=np.float64)
    melody_buf = np.zeros((2, N), dtype=np.float64)
    sfx_buf = np.zeros((2, N), dtype=np.float64)

    kick = make_kick()
    clap_l, clap_r = make_clap(rng)
    hat_closed = make_hat(rng, open_hat=False)
    hat_open = make_hat(rng, open_hat=True)
    snap = make_snap(rng)

    sections = music_cfg.get("sections", [
        {"fromBar": 0, "toBar": 2, "type": "intro"},
        {"fromBar": 2, "toBar": max(3, total_bars - 2), "type": "groove"},
        {"fromBar": max(3, total_bars - 2), "toBar": total_bars, "type": "outro"},
    ])
    riser_bars = set(music_cfg.get("riserBars", []))

    chords = preset["chords"]
    bass_roots = preset["bassRoots"]
    arps = preset["arps"]
    outro_started = False
    groove_start_s = None
    outro_start_s = dur

    for bar in range(total_bars):
        bar_t = bar * bar_dur
        sec = section_for_bar(bar, sections)
        ci = bar % len(chords)
        chord = chords[ci]
        root = bass_roots[ci]
        arp = arps[ci]

        if sec not in ("intro", "outro") and groove_start_s is None:
            groove_start_s = bar_t
        if sec == "outro" and not outro_started:
            outro_started = True
            outro_start_s = bar_t
            # Warm resolving chord + pad + kick
            pl, pr = make_sparkle_pad(preset["resolvePad"], 3.2)
            add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.85)
            for idx, m in enumerate(preset["resolveChord"]):
                l, r = pan_stereo(make_rhodes_note(m, 3.2), -0.35 + idx * 0.14)
                add_stereo(chords_buf, N, bar_t + idx * 0.022, l, r, gain=0.14)
            add_stereo(bass_buf, N, bar_t, make_bass_note(preset["resolveBass"], 2.2), gain=0.24)
            add_stereo(drums_buf, N, bar_t, kick, gain=0.42)
            add_stereo(drums_buf, N, bar_t, hat_open, gain=0.18)
            continue

        if sec == "outro":
            continue

        is_intro = sec in ("intro", "build")
        is_chorus = sec == "chorus"

        # CHORDS
        stabs = ((0.0, 0.85), (2.0, 0.65)) if is_intro else ((0.0, 0.72), (1.5, 0.42), (2.5, 0.65))
        for st_b, st_d in stabs:
            for idx, m in enumerate(chord):
                l, r = pan_stereo(make_rhodes_note(m, st_d * beat), -0.45 + idx * 0.3)
                add_stereo(chords_buf, N, bar_t + st_b * beat, l, r, gain=0.085 if is_intro else 0.115)
        if is_chorus:
            pl, pr = make_sparkle_pad([m + 12 for m in chord[:3]], 3.85 * beat)
            add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.58)

        # BASS
        if not is_intro:
            for b_off, bm, b_dur, vel in (
                (0.0, root, 0.40, 0.95),
                (0.75, root, 0.22, 0.72),
                (1.5, root + 12, 0.28, 0.80),
                (2.0, root, 0.35, 0.90),
                (2.75, root + 7, 0.22, 0.72),
                (3.5, root + 12, 0.25, 0.85),
            ):
                add_stereo(bass_buf, N, bar_t + b_off * beat, make_bass_note(bm, b_dur * beat), gain=0.25 * vel)

        # MELODY
        if is_intro:
            for step in (0, 2, 3, 5, 6):
                l, r = pan_stereo(make_pluck(arp[step % len(arp)], 0.36), -0.35 if step % 2 == 0 else 0.35)
                add_stereo(melody_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.16)
        elif is_chorus:
            for step in range(8):
                l, r = pan_stereo(make_pluck(arp[step % len(arp)], 0.32), -0.48 + (step % 4) * 0.32)
                add_stereo(melody_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.15 * (1.0 if step % 2 == 0 else 0.72))
        else:
            for step in (0, 3, 6):
                l, r = pan_stereo(make_pluck(arp[step % len(arp)], 0.36), -0.4 if step == 0 else (0.4 if step == 3 else 0.0))
                add_stereo(melody_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.12)

        # DRUMS
        if sec == "intro":
            for b in (1, 3):
                l, r = pan_stereo(snap, 0.15 if b == 1 else -0.15)
                add_stereo(drums_buf, N, bar_t + b * beat, l, r, gain=0.45)
        elif sec == "build":
            for sub in (1.5, 2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                g = 0.24 + 0.18 * ((sub - 1.5) / 2.25)
                add_stereo(drums_buf, N, bar_t + sub * beat, clap_l, clap_r, gain=g)
            add_stereo(sfx_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.44)
        else:
            for b in range(4):
                add_stereo(drums_buf, N, bar_t + b * beat, kick, gain=0.46 if is_chorus else 0.40)
            for b in (1, 3):
                add_stereo(drums_buf, N, bar_t + b * beat, clap_l, clap_r, gain=0.35 if is_chorus else 0.28)
            for s16 in range(16):
                t16 = bar_t + s16 * 0.25 * beat
                if s16 in (2, 6, 10, 14):
                    h = hat_open if (is_chorus and s16 in (6, 14)) else hat_closed
                    l, r = pan_stereo(h, 0.22 if s16 % 4 == 2 else -0.22)
                    add_stereo(drums_buf, N, t16, l, r, gain=0.16 if is_chorus else 0.13)
                elif s16 % 2 == 1:
                    l, r = pan_stereo(hat_closed, -0.18 if s16 % 4 == 1 else 0.18)
                    add_stereo(drums_buf, N, t16, l, r, gain=0.065)
            if bar in riser_bars:
                for sub in (3.0, 3.25, 3.5, 3.75):
                    add_stereo(drums_buf, N, bar_t + sub * beat, clap_l, clap_r, gain=0.30)
                add_stereo(sfx_buf, N, bar_t + 0.55, make_riser(rng, 1.4), gain=0.34)

    # Beat-synced sidechain pump
    if groove_start_s is not None:
        t_all = np.arange(N) / SR
        beat_phase = (t_all % beat) / beat
        mask = (t_all >= groove_start_s) & (t_all < outro_start_s)
        chords_buf[:, mask] *= (1.0 - 0.30 * np.exp(-beat_phase[mask] * 9.0))
        bass_buf[:, mask] *= (1.0 - 0.22 * np.exp(-beat_phase[mask] * 10.0))

    melody_buf = add_stereo_delay(melody_buf, N)

    # ---------------- SFX CUE SHEET ----------------
    for cue in tl.get("sfx", []):
        ct = float(cue["t"])
        kind = cue["type"]
        gain = float(cue.get("gain", 0.25))
        pan = float(cue.get("pan", 0.0))
        if kind == "pop":
            l, r = pan_stereo(sfx_pop(cue.get("f0", 440), cue.get("f1", 1060), cue.get("dur", 0.09)), pan)
            add_stereo(sfx_buf, N, ct, l, r, gain=gain)
        elif kind == "boing":
            l, r = pan_stereo(sfx_boing(cue.get("f0", 220), cue.get("f1", 560), cue.get("dur", 0.20)), pan)
            add_stereo(sfx_buf, N, ct, l, r, gain=gain)
        elif kind == "click":
            l, r = pan_stereo(sfx_click(cue.get("f", 1900)), pan)
            add_stereo(sfx_buf, N, ct, l, r, gain=gain)
        elif kind == "whoosh":
            w = sfx_whoosh(rng, cue.get("dur", 0.30), cue.get("up", True))
            add_stereo(sfx_buf, N, ct, w, w, gain=gain)
        elif kind == "sparkle":
            sl, sr = sfx_sparkle(tuple(cue.get("midis", preset["chimeMidis"])), cue.get("spacing", 0.048))
            add_stereo(sfx_buf, N, ct, sl, sr, gain=gain)
        elif kind == "riser":
            r_sig = make_riser(rng, cue.get("dur", 1.2))
            add_stereo(sfx_buf, N, ct, r_sig, r_sig, gain=gain)

    # ---------------- VOICEOVER + SIDECHAIN DUCKING ----------------
    vo_buf = np.zeros((2, N), dtype=np.float64)
    vo_presence = np.zeros(N, dtype=np.float64)

    if args.vo_dir:
        for clip in tl.get("voClips", []):
            wav_path = os.path.join(args.vo_dir, f"{clip['vo']}.wav")
            if not os.path.exists(wav_path):
                continue
            with wave.open(wav_path, "rb") as wf:
                samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
            samples = samples * (0.82 / (np.max(np.abs(samples)) + 1e-9))
            t0 = float(clip["voStart"])
            add_stereo(vo_buf, N, t0, samples, samples, gain=1.0)
            i0 = int(round(t0 * SR))
            i1 = min(N, i0 + len(samples))
            if i1 > i0:
                vo_presence[max(0, i0 - int(0.06 * SR)): min(N, i1 + int(0.14 * SR))] = 1.0

    win = int(0.09 * SR)
    duck_env = np.convolve(vo_presence, np.ones(win) / win, mode="same")
    duck_gain = 1.0 - 0.44 * duck_env

    bgm = drums_buf * 0.92 + bass_buf * 0.90 + chords_buf * 0.95 + melody_buf * 0.92
    fade_n = min(N, int(0.70 * SR))
    bgm[:, -fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    sfx_fade = min(N, int(0.25 * SR))
    sfx_buf[:, -sfx_fade:] *= np.linspace(1.0, 0.0, sfx_fade)

    mix = bgm * duck_gain[None, :] * 0.56 + sfx_buf * 0.58 + vo_buf * 0.96
    mix = np.where(np.abs(mix) <= 0.85, mix, np.sign(mix) * (0.85 + 0.13 * np.tanh((np.abs(mix) - 0.85) / 0.13)))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    raw_wav = args.out + ".raw.wav"
    pcm = np.clip(mix.T * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", raw_wav,
            "-af", "equalizer=f=3200:t=q:w=1.2:g=1.2,loudnorm=I=-14:TP=-1.2:LRA=7",
            "-ar", "48000", "-ac", "2",
            args.out,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    os.remove(raw_wav)
    print(f"Master audio created: {args.out} ({dur:.3f}s @ {bpm} BPM, preset={preset_id})")
    if args.write_fft:
        export_fft_json(mix, dur, args.write_fft, fps=args.fft_fps, bands=args.fft_bands)


if __name__ == "__main__":
    main()
