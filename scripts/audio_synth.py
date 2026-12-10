#!/usr/bin/env python3
"""
Multi-Genre Procedural Beat-Locked BGM + External BGM Mixer + Custom SFX +
Sidechain-Ducked Voiceover & 60fps FFT Exporter for vibe-reel.

Supports TWO seamless BGM workflows:
  1. Zero-dependency Procedural Multi-Genre DSP Engine (6 distinct genre engines +
     seed-driven generative call-and-response melodic hooks).
  2. External BGM Mixing Mode (--bgm-file track.mp3|wav|m4a|flac) with auto RMS
     leveling, crossfade looping, VO sidechain ducking, frame-exact SFX, -14 LUFS
     mastering, and 60fps FFT spectrum export.

Usage:
  # Procedural multi-genre BGM:
  python3 scripts/audio_synth.py \
    --timeline ./work/timeline.json \
    --vo-dir ./work/vo \
    --preset apple-minimal --seed 108 \
    --out ./work/master_audio.wav \
    --write-fft ./work/audio_fft.json

  # External BGM track (Suno / Lyria / Royalty-free MP3/WAV):
  python3 scripts/audio_synth.py \
    --timeline ./work/timeline.json \
    --vo-dir ./work/vo \
    --bgm-file ./my_track.mp3 --bgm-offset 12.5 \
    --out ./work/master_audio.wav \
    --write-fft ./work/audio_fft.json

  # List all built-in genre presets:
  python3 scripts/audio_synth.py --list-presets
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


# ---------------- DSP & MIXING UTILITIES ----------------
def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def one_pole_lp(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    X = np.fft.rfft(x)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(20.0, cutoff_hz)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def highpass_fft(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    X = np.fft.rfft(x)
    H = 1.0 / np.sqrt(1.0 + (max(20.0, cutoff_hz) / np.maximum(freqs, 1.0)) ** 4)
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


def add_stereo(
    buf: np.ndarray,
    total_n: int,
    start_s: float,
    sig_l: np.ndarray,
    sig_r: np.ndarray | None = None,
    gain: float = 1.0,
):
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


def add_stereo_delay(
    buf: np.ndarray,
    total_n: int,
    delay_l_s: float = 0.375,
    delay_r_s: float = 0.25,
    fb: float = 0.25,
    wet: float = 0.20,
) -> np.ndarray:
    out = buf.copy()
    dl = max(1, int(delay_l_s * SR))
    dr = max(1, int(delay_r_s * SR))
    g = wet
    for tap in range(1, 5):
        sh_l = dl * tap
        sh_r = dr * tap
        if sh_l < total_n:
            out[0, sh_l:] += buf[1, : total_n - sh_l] * g
        if sh_r < total_n:
            out[1, sh_r:] += buf[0, : total_n - sh_r] * g
        g *= fb
    return out


# ---------------- PERCUSSION & DRUM VOICES ----------------
def make_kick(dur=0.28, f_end=48.0, f_sweep=110.0, decay=10.5, click_gain=0.24, drive=1.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = f_end + f_sweep * np.exp(-t * 36.0)
    body = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * decay)
    click = np.sin(2.0 * np.pi * 920.0 * t) * np.exp(-t * 220.0) * click_gain
    return np.tanh((body + click) * drive) * np.minimum(1.0, (dur - t) / 0.01)


def make_soft_kick(dur=0.24):
    """Warm muted Apple-Keynote style sub-kick without harsh top click."""
    return one_pole_lp(
        make_kick(dur=dur, f_end=52.0, f_sweep=78.0, decay=13.0, click_gain=0.06, drive=1.12),
        1400.0,
    )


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


def make_gated_snare(rng: np.random.Generator, dur=0.26):
    """Iconic 80s Synthwave punchy snare with wide stereo gated reverb tail."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    shell_f = 165.0 + 95.0 * np.exp(-t * 65.0)
    shell = np.sin(2.0 * np.pi * np.cumsum(shell_f) / SR) * np.exp(-t * 20.0) * 0.65
    gate = np.where(t < 0.175, 1.0, np.exp(-(t - 0.175) * 65.0))
    verb_env = (0.72 + 0.28 * np.exp(-t * 14.0)) * gate * np.minimum(1.0, t / 0.002)
    nl = bandpass_fft(rng.standard_normal(n) * verb_env, 650.0, 7800.0)
    nr = bandpass_fft(rng.standard_normal(n) * verb_env, 650.0, 7800.0)
    return np.tanh((shell + nl * 0.62) * 1.2), np.tanh((shell + nr * 0.62) * 1.2)


def make_crack_snare(rng: np.random.Generator, dur=0.24):
    """Modern Future Bass / Trap heavy half-time crack snare."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 190.0 + 140.0 * np.exp(-t * 85.0)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 24.0) * 0.70
    wire_env = np.exp(-t * 16.0) * np.minimum(1.0, t / 0.0015)
    wl = bandpass_fft(rng.standard_normal(n) * wire_env, 1600.0, 10500.0)
    wr = bandpass_fft(rng.standard_normal(n) * wire_env, 1600.0, 10500.0)
    return np.tanh((body + wl * 0.72) * 1.25), np.tanh((body + wr * 0.72) * 1.25)


def make_lofi_snare(rng: np.random.Generator, dur=0.16):
    """Dry, dusty, warm boom-bap Lo-Fi snare."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = np.sin(2.0 * np.pi * (175.0 + 60.0 * np.exp(-t * 90.0)) * t) * np.exp(-t * 32.0) * 0.55
    dust = bandpass_fft(rng.standard_normal(n) * np.exp(-t * 36.0), 750.0, 3400.0) * 0.58
    sig = one_pole_lp(body + dust, 3200.0)
    return sig, sig * 0.96


def make_rimshot(rng: np.random.Generator, dur=0.09):
    """Crisp tactile woody rimshot / woodblock for Apple Minimal Tech grooves."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    wood = (
        np.sin(2 * np.pi * 860.0 * t) * np.exp(-t * 68.0) * 0.60
        + np.sin(2 * np.pi * 1690.0 * t) * np.exp(-t * 95.0) * 0.36
        + np.sin(2 * np.pi * 3150.0 * t) * np.exp(-t * 140.0) * 0.16
    )
    snap_n = bandpass_fft(rng.standard_normal(n) * np.exp(-t * 150.0), 1800.0, 6200.0) * 0.28
    return (wood + snap_n) * np.minimum(1.0, t / 0.001)


def make_shaker(rng: np.random.Generator, dur=0.085):
    """Silky organic shaker pulse."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.minimum(1.0, t / 0.022)) * np.exp(-t * 38.0)
    return bandpass_fft(rng.standard_normal(n) * env, 4600.0, 11800.0) * 0.55


def make_hat(rng: np.random.Generator, open_hat=False, warm=False):
    dur = 0.24 if open_hat else 0.075
    n = int(dur * SR)
    t = np.arange(n) / SR
    metal = (
        np.sin(2 * np.pi * 6420 * t)
        + np.sin(2 * np.pi * 8310 * t)
        + np.sin(2 * np.pi * 10170 * t)
    ) * 0.08
    env = np.exp(-t * (14.0 if open_hat else 62.0)) * np.minimum(1.0, t / 0.0015)
    lo, hi = (4200.0, 9500.0) if warm else (6500.0, 15500.0)
    return bandpass_fft((rng.standard_normal(n) + metal) * env, lo, hi)


def make_snap(rng: np.random.Generator, dur=0.10):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n) * np.exp(-t * 85.0)
    tone = np.sin(2 * np.pi * (2400.0 + 700.0 * np.exp(-t * 120.0)) * t) * np.exp(-t * 65.0)
    return bandpass_fft(noise * 0.7 + tone * 0.35, 1400.0, 5200.0)


def make_taiko(rng: np.random.Generator, dur=0.65):
    """Deep cinematic orchestral boom / taiko impact."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = 36.0 + 78.0 * np.exp(-t * 18.0)
    sub = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 4.8)
    rumble = one_pole_lp(rng.standard_normal(n) * np.exp(-t * 6.5), 260.0) * 0.52
    skin = bandpass_fft(rng.standard_normal(n) * np.exp(-t * 45.0), 180.0, 900.0) * 0.35
    sig = np.tanh((sub + rumble + skin) * 1.35) * np.minimum(1.0, (dur - t) / 0.02)
    return sig, sig * 0.98


def make_clock_tick(rng: np.random.Generator, dur=0.04):
    """Razor-crisp Hans-Zimmer style cinematic ticking pulse."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    tick = np.sin(2 * np.pi * 2900.0 * t) * np.exp(-t * 180.0) * 0.45
    noise = bandpass_fft(rng.standard_normal(n) * np.exp(-t * 210.0), 3200.0, 9200.0) * 0.55
    return (tick + noise) * np.minimum(1.0, t / 0.0008)


# ---------------- MELODIC & HARMONIC VOICES ----------------
def make_rhodes_note(midi: float, dur: float, lofi: bool = False):
    n = int((dur + 0.35) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    if lofi:
        # Subtle nostalgic tape wow-and-flutter pitch drift
        f_inst = f * (1.0 + 0.0035 * np.sin(2.0 * np.pi * 1.8 * t))
        ph = 2.0 * np.pi * np.cumsum(f_inst) / SR
    else:
        ph = 2.0 * np.pi * f * t
    tine = np.sin(7.0 * ph) * np.exp(-t * 24.0) * (0.28 if lofi else 0.45)
    carrier = np.sin(ph + tine)
    h2 = 0.22 * np.sin(2.0 * ph) * np.exp(-t * 3.8)
    h3 = 0.07 * np.sin(3.0 * ph) * np.exp(-t * 7.0)
    atk = np.minimum(1.0, t / (0.014 if lofi else 0.008))
    rel = np.where(t < dur, np.exp(-t * 1.4), np.exp(-dur * 1.4) * np.exp(-(t - dur) * 14.0))
    sig = (carrier + h2 + h3) * atk * rel
    return one_pole_lp(sig, 2400.0) if lofi else sig


def make_marimba(midi: float, dur: float = 0.42):
    """Concert wooden marimba: woody mallet strike + classic 3.98x 4th harmonic."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    fund = np.sin(2 * np.pi * f * t) * np.exp(-t * 9.0)
    overtone = 0.28 * np.sin(2 * np.pi * (f * 3.98) * t) * np.exp(-t * 34.0)
    knock = 0.14 * np.sin(2 * np.pi * (f * 9.2) * t) * np.exp(-t * 120.0)
    atk = np.minimum(1.0, t / 0.0025)
    return (fund + overtone + knock) * atk * np.minimum(1.0, (dur - t) / 0.015)


def make_pluck(midi: float, dur: float = 0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    w1 = np.sin(2 * np.pi * f * t) * np.exp(-t * 9.5)
    w2 = 0.32 * np.sin(2 * np.pi * (f * 2.0) * t) * np.exp(-t * 22.0)
    w3 = 0.16 * np.sin(2 * np.pi * (f * 3.98) * t) * np.exp(-t * 48.0)
    return (w1 + w2 + w3) * np.minimum(1.0, t / 0.003)


def make_bell_lead(midi: float, dur: float = 0.65):
    """Crystalline Future Bass / Keynote chime lead."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    fm = np.sin(2 * np.pi * (f * 3.0) * t) * np.exp(-t * 16.0) * 0.85
    sig = (
        np.sin(2 * np.pi * f * t + fm) * np.exp(-t * 5.2)
        + 0.22 * np.sin(2 * np.pi * (f * 2.0) * t) * np.exp(-t * 10.5)
    )
    return sig * np.minimum(1.0, t / 0.003) * np.minimum(1.0, (dur - t) / 0.02)


def make_analog_lead(midi: float, dur: float = 0.55):
    """Warm dual-detuned retro Synthwave analog lead with expressive vibrato."""
    n = int((dur + 0.14) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    vib = 1.0 + 0.0045 * np.sin(2.0 * np.pi * 5.4 * t) * np.minimum(1.0, t / 0.16)
    sig = np.zeros(n)
    for det in (-0.005, 0.005):
        ph = 2.0 * np.pi * np.cumsum(f * (1.0 + det) * vib) / SR
        for k in range(1, 9):
            if k * f < 6800:
                sig += (0.5 / k) * np.sin(k * ph) * np.exp(-t * (0.4 + k * 0.7))
    atk = np.minimum(1.0, t / 0.015)
    rel = np.where(t < dur, 1.0, np.exp(-(t - dur) * 24.0))
    return one_pole_lp(np.tanh(sig * 0.75) * atk * rel, 3600.0)


def make_bass_note(midi: float, dur: float):
    """Funky filtered Nu-Disco synth bass."""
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


def make_sub_bass(midi: float, dur: float):
    """Clean warm round sine+2nd-harmonic bass for Minimal Tech & Lo-Fi."""
    n = int((dur + 0.08) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    sig = np.sin(2 * np.pi * f * t) * 0.90 + 0.24 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4.5)
    atk = np.minimum(1.0, t / 0.010)
    rel = np.where(t < dur, np.exp(-t * 1.2), np.exp(-dur * 1.2) * np.exp(-(t - dur) * 28.0))
    return sig * atk * rel


def make_analog_saw_bass(midi: float, dur: float):
    """Pumping 80s Synthwave driving sawtooth bass with punchy harmonic envelope."""
    n = int((dur + 0.04) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    sig = np.zeros(n)
    for k in range(1, 13):
        if k * f < 5200:
            sig += (1.0 / k) * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (2.5 + k * 2.4))
    sub = 0.55 * np.sin(2 * np.pi * f * t)
    atk = np.minimum(1.0, t / 0.004)
    rel = np.where(t < dur, 1.0, np.exp(-(t - dur) * 55.0))
    return one_pole_lp(np.tanh((sig * 0.72 + sub) * 1.35) * atk * rel, 1850.0)


def make_808_bass(midi_start: float, midi_end: float, dur: float, glide_s: float = 0.09):
    """Booming Future Bass / Trap 808 sub with smooth exponential pitch glide & warm saturation."""
    n = int((dur + 0.08) * SR)
    t = np.arange(n) / SR
    f0 = midi_to_hz(midi_start)
    f1 = midi_to_hz(midi_end)
    f = f1 + (f0 - f1) * np.exp(-t / max(0.005, glide_s))
    # Subtle initial pitch punch
    f = f + 38.0 * np.exp(-t * 48.0)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) * 0.92 + 0.25 * np.sin(2.0 * ph) * np.exp(-t * 2.2)
    atk = np.minimum(1.0, t / 0.006)
    rel = np.where(t < dur, np.exp(-t * 1.15), np.exp(-dur * 1.15) * np.exp(-(t - dur) * 32.0))
    return one_pole_lp(np.tanh(sig * 1.45) * atk * rel, 900.0)


def make_sparkle_pad(chord_midis: list[float], dur: float):
    n = int((dur + 0.4) * SR)
    t = np.arange(n) / SR
    left = np.zeros(n)
    right = np.zeros(n)
    for m in chord_midis:
        f = midi_to_hz(m)
        for det, pan in ((-0.004, -0.7), (0.0, 0.0), (0.004, 0.7)):
            fd = f * (1.0 + det)
            w = (
                np.sin(2 * np.pi * fd * t)
                + 0.35 * np.sin(2 * np.pi * 2 * fd * t)
                + 0.14 * np.sin(2 * np.pi * 3 * fd * t)
            )
            l, r = pan_stereo(w, pan)
            left += l
            right += r
    env = np.minimum(1.0, t / 0.12) * np.where(t < dur, 1.0, np.exp(-(t - dur) * 6.0))
    return one_pole_lp(left * env, 2400.0) * 0.18, one_pole_lp(right * env, 2400.0) * 0.18


def make_supersaw_chord(
    chord_midis: list[float],
    dur: float,
    wobble_hz: float = 0.0,
    cutoff_hz: float = 3400.0,
    attack_s: float = 0.035,
):
    """Wide lush 5-detune stereo Supersaw ensemble for Future Bass & Synthwave."""
    n = int((dur + 0.35) * SR)
    t = np.arange(n) / SR
    left = np.zeros(n)
    right = np.zeros(n)
    detunes = ((-0.008, -0.82), (-0.004, -0.42), (0.0, 0.0), (0.004, 0.42), (0.008, 0.82))
    for m in chord_midis:
        f = midi_to_hz(m)
        for det, pan in detunes:
            fd = f * (1.0 + det)
            w = np.zeros(n)
            for k in range(1, 8):
                if k * fd < 7200:
                    w += (0.62 / k) * np.sin(2.0 * np.pi * k * fd * t)
            l, r = pan_stereo(w, pan)
            left += l
            right += r
    env = np.minimum(1.0, t / attack_s) * np.where(t < dur, 1.0, np.exp(-(t - dur) * 9.0))
    if wobble_hz > 0.0:
        lfo = 0.56 + 0.44 * (0.5 - 0.5 * np.cos(2.0 * np.pi * wobble_hz * t))
        env = env * lfo
    scale = 0.095 / max(1.0, math.sqrt(len(chord_midis)))
    return one_pole_lp(left * env, cutoff_hz) * scale, one_pole_lp(right * env, cutoff_hz) * scale


def make_string_ostinato(midi: float, dur: float = 0.18):
    """Tight spiccato cinematic string ostinato stab."""
    n = int((dur + 0.06) * SR)
    t = np.arange(n) / SR
    f = midi_to_hz(midi)
    sig = np.zeros(n)
    for k in range(1, 9):
        if k * f < 5600:
            sig += (0.7 / k) * np.sin(2 * np.pi * k * f * t)
    env = np.minimum(1.0, t / 0.016) * np.exp(-t * 11.5)
    return one_pole_lp(sig * env, 2600.0) * 0.55


def make_vinyl_bed(rng: np.random.Generator, total_n: int):
    """Subtle authentic Lo-Fi tape air + sparse soft vinyl crackle."""
    air = bandpass_fft(rng.standard_normal(total_n), 400.0, 3200.0) * 0.008
    crackle = np.zeros(total_n)
    num_pops = max(4, int((total_n / SR) * 3.5))
    pop_idx = rng.integers(0, max(1, total_n - 64), size=num_pops)
    for idx in pop_idx:
        crackle[idx : idx + 12] += rng.uniform(0.012, 0.032) * np.exp(-np.arange(12) * 0.45)
    crackle = highpass_fft(crackle, 2200.0)
    return air + crackle, air * 0.95 + np.roll(crackle, 18)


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


# ---------------- SEED-DRIVEN GENERATIVE MELODIC HOOK ENGINE ----------------
RHYTHM_TEMPLATES = {
    "nu-disco": [
        [(0.0, 0.45), (0.5, 0.40), (1.5, 0.45), (2.0, 0.45), (3.0, 0.40), (3.5, 0.40)],
        [(0.0, 0.45), (0.75, 0.35), (1.5, 0.45), (2.5, 0.45), (3.25, 0.40)],
        [(0.0, 0.40), (1.0, 0.40), (1.5, 0.45), (2.25, 0.40), (3.0, 0.45), (3.5, 0.35)],
    ],
    "minimal-tech": [
        [(0.0, 0.38), (0.75, 0.36), (1.5, 0.42), (2.5, 0.38), (3.25, 0.38)],
        [(0.0, 0.36), (1.0, 0.36), (1.75, 0.36), (2.5, 0.42), (3.5, 0.36)],
        [(0.5, 0.36), (1.25, 0.36), (2.0, 0.40), (2.75, 0.36), (3.5, 0.42)],
    ],
    "synthwave": [
        [(0.0, 0.90), (1.5, 0.55), (2.0, 0.90), (3.5, 0.45)],
        [(0.0, 0.65), (1.0, 0.65), (2.0, 1.15), (3.5, 0.45)],
        [(0.0, 0.90), (1.0, 0.45), (1.5, 0.85), (3.0, 0.75)],
    ],
    "future-bass": [
        [(0.0, 0.55), (0.75, 0.45), (1.5, 0.70), (2.5, 0.55), (3.25, 0.55)],
        [(0.0, 0.75), (1.25, 0.50), (2.0, 0.65), (3.0, 0.75)],
        [(0.5, 0.55), (1.5, 0.55), (2.25, 0.45), (2.75, 0.65), (3.5, 0.45)],
    ],
    "lofi-hop": [
        [(0.0, 0.75), (1.5, 0.60), (2.75, 0.75)],
        [(0.5, 0.65), (1.75, 0.60), (2.5, 0.85)],
        [(0.0, 0.65), (1.0, 0.55), (2.25, 0.85), (3.5, 0.45)],
    ],
    "cinematic": [
        [(0.0, 1.35), (2.0, 1.35)],
        [(0.0, 1.00), (1.5, 0.85), (2.5, 1.25)],
        [(0.0, 0.90), (1.0, 0.90), (2.0, 1.60)],
    ],
}


def nearest_scale_idx(scale: list[int], midi: float) -> int:
    return min(range(len(scale)), key=lambda i: abs(scale[i] - midi))


def generate_seed_melody(
    rng: np.random.Generator,
    scale: list[int],
    chords: list[list[int]],
    engine: str,
) -> list[list[tuple[float, int, float, float]]]:
    """
    Generate a deterministic, harmonically consonant 4-bar Call-and-Response hook.
    Returns 4 bars, each a list of (beat_offset, midi_note, dur_beats, velocity).
    """
    templates = RHYTHM_TEMPLATES.get(engine, RHYTHM_TEMPLATES["nu-disco"])
    r_call = templates[int(rng.integers(0, len(templates)))]
    r_resp = templates[int(rng.integers(0, len(templates)))]

    n_scale = len(scale)
    # Build contour offsets (stepwise intervals in scale degrees, never jarring leaps)
    call_steps = [0] + [int(rng.choice([-2, -1, 1, 2])) for _ in range(len(r_call) - 1)]
    resp_steps = [0] + [int(rng.choice([-2, -1, 0, 1, 2])) for _ in range(len(r_resp) - 1)]

    bars = []
    for ci in range(len(chords)):
        chord = chords[ci]
        # Pick a strong chord tone transposed into the upper melodic register
        anchor_tone = chord[int(rng.integers(0, len(chord)))] + 12
        idx = nearest_scale_idx(scale, anchor_tone)
        is_response = ci % 2 == 1
        rhythm = r_resp if is_response else r_call
        steps = resp_steps if is_response else call_steps

        # Bar 2 climbs slightly for melodic climax; bar 3 resolves gently downward
        if ci == 2:
            idx = min(n_scale - 2, idx + 1)
        elif ci == 3:
            idx = max(1, idx - 1)

        events = []
        cur = idx
        for e_i, (b_off, b_dur) in enumerate(rhythm):
            if e_i > 0:
                cur = max(0, min(n_scale - 1, cur + steps[e_i]))
            midi = scale[cur]
            vel = 1.0 if (e_i == 0 or b_off in (0.0, 2.0)) else float(rng.uniform(0.68, 0.88))
            events.append((b_off, int(midi), b_dur, vel))
        bars.append(events)
    return bars


def swing_offset(b_off: float, swing: float) -> float:
    """Delay off-beat 8th/16th subdivisions for organic Lo-Fi / Minimal groove."""
    if swing <= 0.0:
        return b_off
    frac = b_off - math.floor(b_off)
    if abs(frac - 0.5) < 0.06 or abs(frac - 0.75) < 0.06 or abs(frac - 0.25) < 0.06:
        return b_off + swing * 0.25
    return b_off


def section_for_bar(bar: int, sections: list[dict]) -> str:
    for s in sections:
        if s["fromBar"] <= bar < s["toBar"]:
            return s["type"]
    return "groove"


# ---------------- PROCEDURAL MULTI-GENRE BGM SYNTHESIZER ----------------
def synthesize_procedural_bgm(
    preset: dict,
    bpm: float,
    dur: float,
    sections: list[dict],
    riser_bars: set[int],
    rng: np.random.Generator,
    variation: str = "auto",
) -> tuple[np.ndarray, np.ndarray]:
    """
    Synthesize stereo (bgm_buf, riser_sfx_buf) using the preset's dedicated genre engine.
    Returns (bgm_buf, riser_buf), each shape (2, N).
    """
    engine = preset.get("engine", "nu-disco")
    swing = float(preset.get("swing", 0.0))
    beat = 60.0 / bpm
    bar_dur = 4.0 * beat
    total_bars = int(math.ceil(dur / bar_dur))
    N = int(round(dur * SR))

    drums_buf = np.zeros((2, N), dtype=np.float64)
    bass_buf = np.zeros((2, N), dtype=np.float64)
    chords_buf = np.zeros((2, N), dtype=np.float64)
    melody_buf = np.zeros((2, N), dtype=np.float64)
    riser_buf = np.zeros((2, N), dtype=np.float64)

    # Pre-bake drum kit tailored to the active genre engine
    kick_disco = make_kick()
    kick_soft = make_soft_kick()
    kick_heavy = make_kick(dur=0.34, f_end=42.0, f_sweep=130.0, decay=9.0, click_gain=0.30, drive=1.45)
    kick_lofi = one_pole_lp(make_kick(dur=0.26, f_end=50.0, f_sweep=85.0, decay=11.5, click_gain=0.10, drive=1.25), 1100.0)
    clap_l, clap_r = make_clap(rng)
    gated_l, gated_r = make_gated_snare(rng)
    crack_l, crack_r = make_crack_snare(rng)
    lofi_sn_l, lofi_sn_r = make_lofi_snare(rng)
    rimshot = make_rimshot(rng)
    shaker = make_shaker(rng)
    hat_closed = make_hat(rng, open_hat=False, warm=(engine == "lofi-hop"))
    hat_open = make_hat(rng, open_hat=True, warm=(engine == "lofi-hop"))
    snap = make_snap(rng)
    taiko_l, taiko_r = make_taiko(rng)
    clock_tick = make_clock_tick(rng)

    chords = preset["chords"]
    bass_roots = preset["bassRoots"]
    arps = preset["arps"]
    scale = preset.get("scale", sorted({m for a in arps for m in a}))

    # Seed-driven unique 4-bar melodic hook (different every --seed!)
    hook_bars = generate_seed_melody(rng, scale, chords, engine)

    outro_started = False
    groove_start_s = None
    outro_start_s = dur

    for bar in range(total_bars):
        bar_t = bar * bar_dur
        sec = section_for_bar(bar, sections)
        ci = bar % len(chords)
        next_ci = (bar + 1) % len(chords)
        chord = chords[ci]
        root = bass_roots[ci]
        next_root = bass_roots[next_ci]
        arp = arps[ci]
        hook = hook_bars[ci]

        if sec not in ("intro", "outro") and groove_start_s is None:
            groove_start_s = bar_t

        # ---- OUTRO RESOLVE ----
        if sec == "outro" and not outro_started:
            outro_started = True
            outro_start_s = bar_t
            if engine in ("synthwave", "future-bass", "cinematic"):
                pl, pr = make_supersaw_chord(preset["resolvePad"], 3.4, cutoff_hz=2200.0, attack_s=0.12)
                add_stereo(chords_buf, N, bar_t, pl, pr, gain=1.05)
            else:
                pl, pr = make_sparkle_pad(preset["resolvePad"], 3.2)
                add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.85)
            for idx, m in enumerate(preset["resolveChord"]):
                voice = make_marimba(m + 12, 1.1) if engine == "minimal-tech" else make_rhodes_note(m, 3.2, lofi=(engine == "lofi-hop"))
                l, r = pan_stereo(voice, -0.35 + idx * 0.14)
                add_stereo(chords_buf, N, bar_t + idx * 0.025, l, r, gain=0.14)
            if engine == "future-bass":
                add_stereo(bass_buf, N, bar_t, make_808_bass(preset["resolveBass"] + 7, preset["resolveBass"], 2.4), gain=0.30)
            elif engine == "cinematic":
                add_stereo(drums_buf, N, bar_t, taiko_l, taiko_r, gain=0.58)
                add_stereo(bass_buf, N, bar_t, make_sub_bass(preset["resolveBass"], 2.8), gain=0.30)
            else:
                add_stereo(bass_buf, N, bar_t, make_sub_bass(preset["resolveBass"], 2.4), gain=0.25)
                add_stereo(drums_buf, N, bar_t, kick_soft if engine == "minimal-tech" else kick_disco, gain=0.40)
            add_stereo(drums_buf, N, bar_t, hat_open, gain=0.16)
            continue

        if sec == "outro":
            continue

        is_intro = sec in ("intro", "build")
        is_chorus = sec == "chorus"

        # =====================================================================
        # ENGINE 1: APPLE MINIMAL TECH (Marimba + Soft Kick + Rimshot + Shaker)
        # =====================================================================
        if engine == "minimal-tech":
            # Soft warm chord pads & glassy stabs
            stabs = ((0.0, 1.4), (2.0, 1.4)) if is_intro else ((0.0, 1.2), (1.5, 0.8), (2.5, 1.1))
            for st_b, st_d in stabs:
                for idx, m in enumerate(chord):
                    l, r = pan_stereo(make_rhodes_note(m, st_d * beat), -0.4 + idx * 0.26)
                    add_stereo(chords_buf, N, bar_t + st_b * beat, l, r, gain=0.075 if is_intro else 0.095)
            if is_chorus:
                pl, pr = make_sparkle_pad([m + 12 for m in chord[:3]], 3.8 * beat)
                add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.48)

            # Warm rounded sub-bass with syncopated keynote bounce
            if not is_intro:
                for b_off, bm, b_dur, vel in (
                    (0.0, root, 0.85, 0.95),
                    (1.5, root, 0.65, 0.82),
                    (2.5, root + 7, 0.55, 0.76),
                    (3.25, root + 12, 0.45, 0.72),
                ):
                    add_stereo(bass_buf, N, bar_t + b_off * beat, make_sub_bass(bm, b_dur * beat), gain=0.32 * vel)

            # Iconic wooden Marimba rhythm + seed-generated counter-melody
            if variation == "preset":
                for step in (0, 2, 3, 5, 6) if not is_chorus else range(8):
                    t_s = bar_t + swing_offset(step * 0.5, swing) * beat
                    l, r = pan_stereo(make_marimba(arp[step % len(arp)], 0.36), -0.45 + (step % 4) * 0.3)
                    add_stereo(melody_buf, N, t_s, l, r, gain=0.22)
            else:
                # Subtle marimba pulse bed + catchy seed-generated hook
                pulse_steps = (0, 3, 6) if not is_chorus else (0, 2, 3, 5, 6, 7)
                for step in pulse_steps:
                    t_s = bar_t + swing_offset(step * 0.5, swing) * beat
                    l, r = pan_stereo(make_marimba(arp[step % len(arp)] - 12, 0.28), -0.38 if step % 2 == 0 else 0.38)
                    add_stereo(melody_buf, N, t_s, l, r, gain=0.14 if is_intro else 0.16)
                if variation != "minimal" and (is_chorus or not is_intro):
                    for b_off, midi, b_dur, vel in hook:
                        t_s = bar_t + swing_offset(b_off, swing) * beat
                        voice = make_bell_lead(midi, b_dur * beat) if is_chorus else make_marimba(midi, b_dur * beat)
                        l, r = pan_stereo(voice, -0.22 if b_off < 2.0 else 0.22)
                        add_stereo(melody_buf, N, t_s, l, r, gain=(0.18 if is_chorus else 0.14) * vel)

            # Syncopated tactile percussion (NOT 4-on-the-floor dance!)
            if sec == "intro":
                for b in (1.0, 3.0):
                    l, r = pan_stereo(snap, 0.18 if b == 1.0 else -0.18)
                    add_stereo(drums_buf, N, bar_t + b * beat, l, r, gain=0.38)
            elif sec == "build":
                for sub in (1.5, 2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                    g = 0.24 + 0.22 * ((sub - 1.5) / 2.25)
                    add_stereo(drums_buf, N, bar_t + sub * beat, rimshot, rimshot, gain=g)
                add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.38)
            else:
                for kb in (0.0, 1.5, 2.5):
                    add_stereo(drums_buf, N, bar_t + kb * beat, kick_soft, gain=0.56 if is_chorus else 0.48)
                for rb in (1.0, 3.0):
                    l, r = pan_stereo(rimshot, -0.12 if rb == 1.0 else 0.12)
                    add_stereo(drums_buf, N, bar_t + rb * beat, l, r, gain=0.42 if is_chorus else 0.34)
                for s16 in range(16):
                    t16 = bar_t + swing_offset(s16 * 0.25, swing) * beat
                    g = 0.15 if s16 % 4 == 2 else (0.08 if s16 % 2 == 0 else 0.05)
                    l, r = pan_stereo(shaker, -0.26 if s16 % 2 == 0 else 0.26)
                    add_stereo(drums_buf, N, t16, l, r, gain=g * (1.2 if is_chorus else 0.95))

        # =====================================================================
        # ENGINE 2: SYNTHWAVE DRIVE (Rolling Saw Bass + 80s Gated Snare + Supersaw)
        # =====================================================================
        elif engine == "synthwave":
            # Lush detuned retro supersaw pad across whole bar
            pl, pr = make_supersaw_chord(chord, 3.9 * beat, cutoff_hz=2900.0 if is_chorus else 1850.0, attack_s=0.06)
            add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.95 if is_chorus else 0.65)

            # Iconic pumping 8th-note driving analog sawtooth bassline!
            if not is_intro:
                for step8 in range(8):
                    bm = root + (12 if (step8 in (3, 7) and is_chorus) else 0)
                    vel = 1.0 if step8 % 2 == 0 else 0.78
                    add_stereo(bass_buf, N, bar_t + step8 * 0.5 * beat, make_analog_saw_bass(bm, 0.38 * beat), gain=0.31 * vel)

            # Retro arpeggiator shimmer + soaring analog lead hook in chorus
            arp_steps = (0, 2, 4, 6) if is_intro else range(8)
            for step in arp_steps:
                l, r = pan_stereo(make_pluck(arp[step % len(arp)], 0.26), -0.52 + (step % 4) * 0.34)
                add_stereo(melody_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.11 if not is_chorus else 0.13)
            if variation != "minimal" and (is_chorus or (not is_intro and bar % 2 == 0)):
                for b_off, midi, b_dur, vel in hook:
                    l, r = pan_stereo(make_analog_lead(midi, b_dur * beat), 0.15)
                    add_stereo(melody_buf, N, bar_t + b_off * beat, l, r, gain=(0.24 if is_chorus else 0.16) * vel)

            # Big 80s Outrun drums: heavy punch kick + MASSIVE gated-reverb snare on 2 & 4
            if sec == "intro":
                for step8 in range(8):
                    l, r = pan_stereo(hat_closed, -0.25 if step8 % 2 == 0 else 0.25)
                    add_stereo(drums_buf, N, bar_t + step8 * 0.5 * beat, l, r, gain=0.10)
            elif sec == "build":
                for sub in (2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                    g = 0.28 + 0.24 * ((sub - 2.0) / 1.75)
                    add_stereo(drums_buf, N, bar_t + sub * beat, gated_l, gated_r, gain=g)
                add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.46)
            else:
                for kb in (0.0, 2.0) if not is_chorus else (0.0, 1.0, 2.0, 3.0):
                    add_stereo(drums_buf, N, bar_t + kb * beat, kick_heavy, gain=0.50 if is_chorus else 0.44)
                for sb in (1.0, 3.0):
                    add_stereo(drums_buf, N, bar_t + sb * beat, gated_l, gated_r, gain=0.46 if is_chorus else 0.36)
                for step8 in range(8):
                    h = hat_open if (is_chorus and step8 in (3, 7)) else hat_closed
                    l, r = pan_stereo(h, 0.24 if step8 % 2 == 0 else -0.24)
                    add_stereo(drums_buf, N, bar_t + step8 * 0.5 * beat, l, r, gain=0.14 if is_chorus else 0.10)

        # =====================================================================
        # ENGINE 3: FUTURE BASS (Half-Time Crack Snare + 808 Glide + Wobble Supersaw)
        # =====================================================================
        elif engine == "future-bass":
            # Massive LFO-wobbled stereo supersaw chords in chorus; glassy Rhodes in intro/groove
            if is_chorus:
                wobble_hz = (bpm / 60.0) * 1.5  # Triplet-feel Future Bass LFO swell!
                pl, pr = make_supersaw_chord(chord, 3.85 * beat, wobble_hz=wobble_hz, cutoff_hz=3800.0, attack_s=0.025)
                add_stereo(chords_buf, N, bar_t, pl, pr, gain=1.18)
            else:
                for st_b, st_d in ((0.0, 1.6), (2.0, 1.6)):
                    for idx, m in enumerate(chord[:4]):
                        l, r = pan_stereo(make_rhodes_note(m, st_d * beat), -0.42 + idx * 0.28)
                        add_stereo(chords_buf, N, bar_t + st_b * beat, l, r, gain=0.09)

            # Booming 808 Sub-Bass with authentic glide into the next chord root!
            if not is_intro:
                add_stereo(bass_buf, N, bar_t, make_808_bass(root, root, 1.75 * beat), gain=0.38)
                add_stereo(bass_buf, N, bar_t + 2.5 * beat, make_808_bass(root, root + 12 if is_chorus else root, 0.9 * beat), gain=0.34)
                add_stereo(bass_buf, N, bar_t + 3.5 * beat, make_808_bass(root, next_root, 0.48 * beat, glide_s=0.14), gain=0.30)

            # Crystalline bell lead hook
            if variation != "minimal":
                events = hook if variation != "preset" else [(s * 0.5, arp[s % len(arp)], 0.45, 0.85) for s in (0, 2, 4, 6)]
                if is_chorus or is_intro:
                    for b_off, midi, b_dur, vel in events:
                        l, r = pan_stereo(make_bell_lead(midi, b_dur * beat), -0.35 if b_off < 2.0 else 0.35)
                        add_stereo(melody_buf, N, bar_t + b_off * beat, l, r, gain=(0.20 if is_chorus else 0.14) * vel)

            # Half-time Trap / Future Bass drums: heavy syncopated kick, huge crack snare on beat 2.0, 1/32 hat rolls!
            if sec == "intro":
                for b in (1.0, 3.0):
                    l, r = pan_stereo(snap, 0.2 if b == 1.0 else -0.2)
                    add_stereo(drums_buf, N, bar_t + b * beat, l, r, gain=0.40)
            elif sec == "build":
                for sub in (1.5, 2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                    g = 0.26 + 0.26 * ((sub - 1.5) / 2.25)
                    add_stereo(drums_buf, N, bar_t + sub * beat, crack_l, crack_r, gain=g)
                add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.48)
            else:
                for kb in (0.0, 1.5, 2.75) if is_chorus else (0.0, 2.5):
                    add_stereo(drums_buf, N, bar_t + kb * beat, kick_heavy, gain=0.54 if is_chorus else 0.44)
                # Half-time huge snare right on beat 2.0 (the signature Future Bass weight!)
                add_stereo(drums_buf, N, bar_t + 2.0 * beat, crack_l, crack_r, gain=0.52 if is_chorus else 0.38)
                for step8 in range(8):
                    l, r = pan_stereo(hat_closed, -0.22 if step8 % 2 == 0 else 0.22)
                    add_stereo(drums_buf, N, bar_t + step8 * 0.5 * beat, l, r, gain=0.14 if is_chorus else 0.10)
                # Signature Trap 1/32 hi-hat roll right before bar turnaround!
                if is_chorus or bar % 2 == 1:
                    for r_i in range(4):
                        l, r = pan_stereo(hat_closed, -0.3 + r_i * 0.2)
                        add_stereo(drums_buf, N, bar_t + (3.5 + r_i * 0.125) * beat, l, r, gain=0.13 + r_i * 0.02)

        # =====================================================================
        # ENGINE 4: LO-FI HIP-HOP (Tape Rhodes + Swing Boom-Bap + Vinyl Dust)
        # =====================================================================
        elif engine == "lofi-hop":
            # Warm tape-flutter Rhodes chords with lazy strum
            for st_b, st_d in ((0.0, 1.9), (2.25, 1.5)):
                for idx, m in enumerate(chord):
                    l, r = pan_stereo(make_rhodes_note(m, st_d * beat, lofi=True), -0.45 + idx * 0.3)
                    add_stereo(chords_buf, N, bar_t + st_b * beat + idx * 0.018, l, r, gain=0.125)

            # Warm round upright sub-bass
            if not is_intro:
                for b_off, bm, b_dur, vel in (
                    (0.0, root, 1.2, 0.95),
                    (1.75, root + 5, 0.55, 0.72),
                    (2.5, root, 1.1, 0.88),
                ):
                    add_stereo(bass_buf, N, bar_t + swing_offset(b_off, swing) * beat, make_sub_bass(bm, b_dur * beat), gain=0.30 * vel)

            # Lazy swung Rhodes/marimba top melody
            if variation != "minimal":
                for b_off, midi, b_dur, vel in hook:
                    t_s = bar_t + swing_offset(b_off, swing) * beat
                    l, r = pan_stereo(make_rhodes_note(midi, b_dur * beat, lofi=True), 0.25 if b_off < 2.0 else -0.25)
                    add_stereo(melody_buf, N, t_s, l, r, gain=(0.15 if is_chorus else 0.11) * vel)

            # Swung Boom-Bap drums
            if not is_intro:
                for kb in (0.0, 1.75, 2.5):
                    add_stereo(drums_buf, N, bar_t + swing_offset(kb, swing) * beat, kick_lofi, gain=0.52)
                for sb in (1.0, 3.0):
                    add_stereo(drums_buf, N, bar_t + sb * beat, lofi_sn_l, lofi_sn_r, gain=0.44)
                for step8 in range(8):
                    t_s = bar_t + swing_offset(step8 * 0.5, swing) * beat
                    l, r = pan_stereo(hat_closed, -0.18 if step8 % 2 == 0 else 0.18)
                    add_stereo(drums_buf, N, t_s, l, r, gain=0.12 if step8 % 2 == 0 else 0.08)

        # =====================================================================
        # ENGINE 5: CINEMATIC PULSE (Taiko Boom + Clock Ticks + String Ostinato)
        # =====================================================================
        elif engine == "cinematic":
            # Deep sweeping orchestral string pad
            pl, pr = make_supersaw_chord(chord, 3.95 * beat, cutoff_hz=1750.0 if not is_chorus else 2600.0, attack_s=0.18)
            add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.90 if is_chorus else 0.58)

            # Driving 8th-note spiccato string ostinato!
            ost_steps = (0, 2, 4, 6) if is_intro else range(8)
            for step in ost_steps:
                m = chord[step % len(chord)]
                l, r = pan_stereo(make_string_ostinato(m, 0.20 * beat), -0.45 + (step % 4) * 0.3)
                add_stereo(chords_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.22 if is_chorus else 0.16)

            # Deep sub bass pedal
            if not is_intro:
                add_stereo(bass_buf, N, bar_t, make_sub_bass(root, 3.8 * beat), gain=0.34)

            # Soaring chime/piano keynote motif
            if variation != "minimal" and (is_chorus or not is_intro):
                for b_off, midi, b_dur, vel in hook:
                    l, r = pan_stereo(make_bell_lead(midi, b_dur * beat), -0.18 if b_off < 2.0 else 0.18)
                    add_stereo(melody_buf, N, bar_t + b_off * beat, l, r, gain=(0.22 if is_chorus else 0.15) * vel)

            # Clockwork ticking 16ths + booming Taiko downbeats
            for s16 in range(16):
                if s16 % 2 == 0 or is_chorus:
                    l, r = pan_stereo(clock_tick, -0.35 if s16 % 2 == 0 else 0.35)
                    add_stereo(drums_buf, N, bar_t + s16 * 0.25 * beat, l, r, gain=0.16 if s16 % 4 == 0 else 0.09)
            if sec == "build":
                for sub in (0.0, 1.0, 2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                    add_stereo(drums_buf, N, bar_t + sub * beat, taiko_l, taiko_r, gain=0.35 + 0.25 * (sub / 3.75))
                add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.45)
            elif not is_intro:
                add_stereo(drums_buf, N, bar_t, taiko_l, taiko_r, gain=0.62 if is_chorus else 0.45)
                if is_chorus:
                    add_stereo(drums_buf, N, bar_t + 2.5 * beat, taiko_l, taiko_r, gain=0.48)
                    add_stereo(drums_buf, N, bar_t + 2.0 * beat, gated_l, gated_r, gain=0.32)

        # =====================================================================
        # ENGINE 6: NU-DISCO / UPBEAT POP (Classic Sunny Rhodes + Pluck + 4-on-Floor)
        # =====================================================================
        else:
            stabs = ((0.0, 0.85), (2.0, 0.65)) if is_intro else ((0.0, 0.72), (1.5, 0.42), (2.5, 0.65))
            for st_b, st_d in stabs:
                for idx, m in enumerate(chord):
                    l, r = pan_stereo(make_rhodes_note(m, st_d * beat), -0.45 + idx * 0.3)
                    add_stereo(chords_buf, N, bar_t + st_b * beat, l, r, gain=0.085 if is_intro else 0.115)
            if is_chorus:
                pl, pr = make_sparkle_pad([m + 12 for m in chord[:3]], 3.85 * beat)
                add_stereo(chords_buf, N, bar_t, pl, pr, gain=0.58)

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

            if variation == "preset":
                steps = (0, 2, 3, 5, 6) if is_intro else (range(8) if is_chorus else (0, 3, 6))
                for step in steps:
                    l, r = pan_stereo(make_pluck(arp[step % len(arp)], 0.34), -0.45 + (step % 4) * 0.3)
                    add_stereo(melody_buf, N, bar_t + step * 0.5 * beat, l, r, gain=0.15 if is_chorus else 0.13)
            else:
                # Seed-driven catchy Nu-Disco pluck hook!
                if variation != "minimal":
                    for b_off, midi, b_dur, vel in hook:
                        if is_chorus or is_intro or b_off in (0.0, 1.5, 2.0, 3.0):
                            l, r = pan_stereo(make_pluck(midi, max(0.30, b_dur * beat)), -0.38 if b_off < 2.0 else 0.38)
                            add_stereo(melody_buf, N, bar_t + b_off * beat, l, r, gain=(0.18 if is_chorus else 0.14) * vel)

            if sec == "intro":
                for b in (1, 3):
                    l, r = pan_stereo(snap, 0.15 if b == 1 else -0.15)
                    add_stereo(drums_buf, N, bar_t + b * beat, l, r, gain=0.45)
            elif sec == "build":
                for sub in (1.5, 2.0, 2.5, 3.0, 3.25, 3.5, 3.75):
                    g = 0.24 + 0.18 * ((sub - 1.5) / 2.25)
                    add_stereo(drums_buf, N, bar_t + sub * beat, clap_l, clap_r, gain=g)
                add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.44)
            else:
                for b in range(4):
                    add_stereo(drums_buf, N, bar_t + b * beat, kick_disco, gain=0.46 if is_chorus else 0.40)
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

        # Shared bar-end transition riser if flagged in timeline.json
        if bar in riser_bars and sec not in ("intro", "build", "outro"):
            for sub in (3.0, 3.25, 3.5, 3.75):
                if engine == "minimal-tech":
                    add_stereo(drums_buf, N, bar_t + sub * beat, rimshot, rimshot, gain=0.28)
                elif engine == "synthwave":
                    add_stereo(drums_buf, N, bar_t + sub * beat, gated_l, gated_r, gain=0.30)
                else:
                    add_stereo(drums_buf, N, bar_t + sub * beat, clap_l, clap_r, gain=0.28)
            add_stereo(riser_buf, N, bar_t + 0.55, make_riser(rng, min(1.4, bar_dur - 0.6)), gain=0.34)

    # Beat-synced sidechain pump tailored to engine
    if groove_start_s is not None and engine not in ("lofi-hop", "cinematic"):
        t_all = np.arange(N) / SR
        beat_phase = (t_all % beat) / beat
        mask = (t_all >= groove_start_s) & (t_all < outro_start_s)
        pump_c = 0.42 if engine == "future-bass" else (0.34 if engine == "synthwave" else 0.26)
        pump_b = 0.30 if engine in ("future-bass", "synthwave") else 0.20
        chords_buf[:, mask] *= (1.0 - pump_c * np.exp(-beat_phase[mask] * 8.5))
        bass_buf[:, mask] *= (1.0 - pump_b * np.exp(-beat_phase[mask] * 9.5))

    # Tempo-synced stereo ping-pong delay on lead melody
    melody_buf = add_stereo_delay(
        melody_buf,
        N,
        delay_l_s=0.75 * beat,
        delay_r_s=0.50 * beat,
        fb=0.26 if engine != "lofi-hop" else 0.18,
        wet=0.22 if engine != "lofi-hop" else 0.14,
    )

    bgm = drums_buf * 0.92 + bass_buf * 0.92 + chords_buf * 0.96 + melody_buf * 0.94

    # Subtle authentic vinyl air bed for Lo-Fi Hip-Hop
    if engine == "lofi-hop":
        vl, vr = make_vinyl_bed(rng, N)
        bgm[0] += vl
        bgm[1] += vr

    return bgm, riser_buf


# ---------------- EXTERNAL BGM DECODER & AUTO-LEVELER ----------------
def load_external_bgm(
    bgm_path: str,
    dur: float,
    offset_s: float = 0.0,
    loop: bool = True,
) -> np.ndarray:
    """
    Decode ANY FFmpeg-supported audio file (.mp3, .wav, .m4a, .flac, .ogg) into
    a 48kHz stereo float64 array of exact length round(dur * SR), with automatic
    crossfade looping (if shorter than dur), RMS leveling, and smooth edge fades.
    """
    if not os.path.exists(bgm_path):
        raise FileNotFoundError(f"External BGM file not found: {bgm_path}")

    N = int(round(dur * SR))
    cmd = ["ffmpeg", "-v", "error"]
    if offset_s > 0:
        cmd += ["-ss", f"{offset_s:.3f}"]
    cmd += [
        "-i", bgm_path,
        "-ar", str(SR),
        "-ac", "2",
        "-f", "f32le",
        "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if arr.size < 2:
        raise ValueError(f"Decoded external BGM is empty: {bgm_path}")
    frames = arr.size // 2
    stereo = arr[: frames * 2].reshape(frames, 2).T  # shape (2, frames)

    # Trim or equal-power crossfade loop to exact target duration
    if frames >= N:
        out = stereo[:, :N].copy()
    elif not loop:
        out = np.zeros((2, N), dtype=np.float64)
        out[:, :frames] = stereo
    else:
        xfade = min(int(2.0 * SR), frames // 4)
        out = np.zeros((2, N), dtype=np.float64)
        pos = 0
        first = True
        while pos < N:
            if first:
                take = min(frames, N - pos)
                out[:, pos : pos + take] = stereo[:, :take]
                pos += take
                first = False
            else:
                if xfade > 0 and pos >= xfade:
                    pos -= xfade
                    fade_out = np.cos(np.linspace(0.0, math.pi * 0.5, xfade))
                    fade_in = np.sin(np.linspace(0.0, math.pi * 0.5, xfade))
                    seg = min(xfade, N - pos)
                    out[:, pos : pos + seg] = (
                        out[:, pos : pos + seg] * fade_out[:seg]
                        + stereo[:, :seg] * fade_in[:seg]
                    )
                    rem = min(frames - seg, N - (pos + seg))
                    if rem > 0:
                        out[:, pos + seg : pos + seg + rem] = stereo[:, seg : seg + rem]
                    pos += seg + max(0, rem)
                else:
                    take = min(frames, N - pos)
                    out[:, pos : pos + take] = stereo[:, :take]
                    pos += take

    # Calibrate RMS to consistent studio bed (~0.16 RMS = -16 dBFS) so --bgm-gain behaves predictably
    rms = float(np.sqrt(np.mean(out ** 2))) + 1e-9
    target_rms = 0.16
    norm_gain = min(4.0, max(0.25, target_rms / rms))
    out *= norm_gain

    # Smooth entrance & ending musical fade
    fade_in = min(N, int(0.08 * SR))
    if fade_in > 0:
        out[:, :fade_in] *= np.linspace(0.0, 1.0, fade_in)
    fade_out = min(N, int(1.40 * SR))
    if fade_out > 0:
        out[:, -fade_out:] *= np.linspace(1.0, 0.0, fade_out) ** 1.4
    return out


# ---------------- 60FPS AUDIO FFT SPECTRUM EXPORTER ----------------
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


# ---------------- CLI ENTRYPOINT ----------------
def main():
    parser = argparse.ArgumentParser(
        description="Multi-genre procedural BGM / external BGM mixer + SFX + ducked VO master WAV"
    )
    parser.add_argument("--timeline", help="Path to timeline.json")
    parser.add_argument("--vo-dir", default=None, help="Directory containing <vo>.wav files")
    parser.add_argument("--presets", default=DEFAULT_PRESETS_PATH, help="Path to chord-progressions.json")
    parser.add_argument("--out", help="Output master WAV path")
    parser.add_argument("--preset", default=None, help="Override music.preset from timeline.json")
    parser.add_argument("--seed", type=int, default=None, help="Deterministic RNG seed for unique melodic hooks")
    parser.add_argument(
        "--variation",
        choices=["auto", "melodic", "minimal", "preset"],
        default=None,
        help="Melody density: auto (default), melodic, minimal (extra room for dense VO), or preset (fixed arps)",
    )
    parser.add_argument("--bgm-file", default=None, help="External BGM audio file (.mp3/.wav/.m4a/.flac)")
    parser.add_argument("--bgm-offset", type=float, default=None, help="Start offset (seconds) inside external BGM")
    parser.add_argument("--bgm-gain", type=float, default=None, help="Relative BGM gain before mastering (default 0.58)")
    parser.add_argument("--no-bgm-loop", action="store_true", help="Do not crossfade-loop short external BGM tracks")
    parser.add_argument("--duck-amount", type=float, default=None, help="VO sidechain ducking depth 0..0.75 (default 0.46)")
    parser.add_argument("--write-fft", default=None, help="Optional JSON path to export 60fps FFT spectrum bands")
    parser.add_argument("--fft-fps", type=int, default=60, help="Frame rate for exported FFT spectrum (default 60)")
    parser.add_argument("--fft-bands", type=int, default=24, help="Number of log-spaced FFT bands (default 24)")
    parser.add_argument("--list-presets", action="store_true", help="List built-in genre presets and exit")
    args = parser.parse_args()

    all_presets = json.load(open(args.presets, "r", encoding="utf-8"))["presets"]

    if args.list_presets:
        print(f"Available vibe-reel procedural BGM presets ({len(all_presets)}):")
        for pid, p in all_presets.items():
            print(f"  - {pid:<16} | engine={p.get('engine', 'nu-disco'):<12} | {p['bpm']} BPM | {p['key']:<9} | {p['name']}")
        return

    if not args.timeline or not args.out:
        parser.error("--timeline and --out are required unless --list-presets is set")

    tl = json.load(open(args.timeline, "r", encoding="utf-8"))
    music_cfg = tl.get("music", {})

    preset_id = args.preset or music_cfg.get("preset", "apple-minimal")
    if preset_id not in all_presets:
        raise ValueError(f"Unknown preset '{preset_id}'. Available: {', '.join(all_presets.keys())}")
    preset = all_presets[preset_id]

    bpm = float(tl.get("bpm", preset["bpm"]))
    dur = float(tl["duration"])
    N = int(round(dur * SR))

    seed = args.seed if args.seed is not None else int(music_cfg.get("seed", 42))
    rng = np.random.default_rng(seed)
    variation = args.variation or music_cfg.get("variation", "auto")

    bgm_file = args.bgm_file or music_cfg.get("bgmFile")
    bgm_offset = args.bgm_offset if args.bgm_offset is not None else float(music_cfg.get("bgmOffset", 0.0))
    bgm_gain = args.bgm_gain if args.bgm_gain is not None else float(music_cfg.get("bgmGain", 0.58))
    duck_amount = args.duck_amount if args.duck_amount is not None else float(music_cfg.get("duckAmount", 0.46))
    duck_amount = max(0.0, min(0.78, duck_amount))

    sfx_buf = np.zeros((2, N), dtype=np.float64)

    # ---------------- STAGE 1: BGM (EXTERNAL OR PROCEDURAL GENRE ENGINE) ----------------
    if bgm_file:
        bgm = load_external_bgm(bgm_file, dur=dur, offset_s=bgm_offset, loop=not args.no_bgm_loop)
        bgm_source_desc = f"external={os.path.basename(bgm_file)} (offset={bgm_offset:.2f}s)"
    else:
        total_bars = int(math.ceil(dur / (4.0 * 60.0 / bpm)))
        sections = music_cfg.get("sections", [
            {"fromBar": 0, "toBar": 2, "type": "intro"},
            {"fromBar": 2, "toBar": max(3, total_bars - 2), "type": "groove"},
            {"fromBar": max(3, total_bars - 2), "toBar": total_bars, "type": "outro"},
        ])
        riser_bars = set(music_cfg.get("riserBars", []))
        bgm, riser_buf = synthesize_procedural_bgm(
            preset=preset,
            bpm=bpm,
            dur=dur,
            sections=sections,
            riser_bars=riser_bars,
            rng=rng,
            variation=variation,
        )
        sfx_buf += riser_buf
        fade_n = min(N, int(0.70 * SR))
        bgm[:, -fade_n:] *= np.linspace(1.0, 0.0, fade_n)
        bgm_source_desc = f"preset={preset_id} (engine={preset.get('engine', 'nu-disco')}, seed={seed}, variation={variation})"

    # ---------------- STAGE 2: FRAME-EXACT SFX CUE SHEET ----------------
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

    sfx_fade = min(N, int(0.25 * SR))
    sfx_buf[:, -sfx_fade:] *= np.linspace(1.0, 0.0, sfx_fade)

    # ---------------- STAGE 3: VOICEOVER + SIDECHAIN DUCKING ----------------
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
                vo_presence[max(0, i0 - int(0.06 * SR)) : min(N, i1 + int(0.14 * SR))] = 1.0

    win = int(0.09 * SR)
    duck_env = np.convolve(vo_presence, np.ones(win) / win, mode="same")
    duck_gain = 1.0 - duck_amount * duck_env

    # ---------------- STAGE 4: SOFT LIMITER & -14 LUFS MASTERING ----------------
    mix = bgm * duck_gain[None, :] * bgm_gain + sfx_buf * 0.58 + vo_buf * 0.96
    mix = np.where(
        np.abs(mix) <= 0.85,
        mix,
        np.sign(mix) * (0.85 + 0.13 * np.tanh((np.abs(mix) - 0.85) / 0.13)),
    )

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
    print(f"Master audio created: {args.out} ({dur:.3f}s @ {bpm} BPM, {bgm_source_desc})")
    if args.write_fft:
        export_fft_json(mix, dur, args.write_fft, fps=args.fft_fps, bands=args.fft_bands)


if __name__ == "__main__":
    main()
