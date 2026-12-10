/**
 * VibeMotion — Zero-Dependency Deterministic Cinema Motion Kernel for vibe-reel.
 *
 * Brings Remotion / Apple SwiftUI grade motion math directly into standalone HTML stages
 * with ZERO npm dependencies and ZERO build step:
 *   1. Exact 2nd-order harmonic oscillator spring solver (underdamped / critical / overdamped) + measureSpring()
 *   2. Multi-keyframe interpolate() + perceptual OKLCH interpolateColors()
 *   3. Deterministic 2D/3D organic noise + handheldCamera() micro-drift
 *   4. SVG path drawing evolvePath(), tangent-aligned flight followPath(), & arc-length SVG shape morphing
 *   5. 60fps FFT audio-spectrum sampler sampleFFT() compatible with scripts/audio_synth.py --write-fft
 *
 * Usage:
 *   <script src="./motion-core.js"></script>
 *   const { spring, interpolate, interpolateColors, noise2D, evolvePath, followPath } = window.VibeMotion;
 */
(function (global) {
  "use strict";

  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
  const lerp = (a, b, u) => a + (b - a) * u;

  // ---------------- 1. STANDARD EASINGS ----------------
  const Easing = {
    linear: (u) => clamp01(u),
    easeOutQuad: (u) => { const x = clamp01(u); return 1 - (1 - x) * (1 - x); },
    easeOutCubic: (u) => { const x = clamp01(u); return 1 - Math.pow(1 - x, 3); },
    easeInOutCubic: (u) => {
      const x = clamp01(u);
      return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    },
    easeInOutQuart: (u) => {
      const x = clamp01(u);
      return x < 0.5 ? 8 * x * x * x * x : 1 - Math.pow(-2 * x + 2, 4) / 2;
    },
    easeOutQuint: (u) => { const x = clamp01(u); return 1 - Math.pow(1 - x, 5); },
    easeOutExpo: (u) => { const x = clamp01(u); return x >= 1 ? 1 : 1 - Math.pow(2, -10 * x); },
    easeOutBack: (u) => {
      const x = clamp01(u), c1 = 1.5, c3 = c1 + 1;
      return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
    },
  };

  // ---------------- 2. EXACT 2ND-ORDER PHYSICAL SPRING SOLVER ----------------
  const SPRING_PRESETS = {
    // Apple SwiftUI / iOS crisp tactile response (subtle 3% micro-settle)
    snappy:   { mass: 1.0, stiffness: 280, damping: 26 },
    // Exact critical damping (zeta = 1.0): fastest possible settle with ZERO overshoot
    critical: { mass: 1.0, stiffness: 200, damping: 2 * Math.sqrt(200) },
    // Energetic restrained bounce for hero pop-ins
    bouncy:   { mass: 1.0, stiffness: 210, damping: 13 },
    // Heavy overdamped cinematic dolly / camera glide (zeta > 1)
    heavy:    { mass: 1.6, stiffness: 110, damping: 32 },
  };

  function evalSpringUnit(t, cfg) {
    if (t <= 0) return 0;
    const m = Math.max(1e-4, cfg.mass ?? 1);
    const k = Math.max(1e-4, cfg.stiffness ?? 180);
    const c = Math.max(0, cfg.damping ?? 20);
    const v0 = cfg.initialVelocity ?? 0;

    const w0 = Math.sqrt(k / m);
    const zeta = c / (2 * Math.sqrt(k * m));
    let x;

    if (Math.abs(zeta - 1) < 1e-4) {
      // Critically damped
      x = 1 - Math.exp(-w0 * t) * (1 + (w0 - v0) * t);
    } else if (zeta < 1) {
      // Underdamped harmonic oscillation
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      x = 1 - Math.exp(-zeta * w0 * t) * (
        Math.cos(wd * t) + ((zeta * w0 - v0) / wd) * Math.sin(wd * t)
      );
    } else {
      // Overdamped dual exponential decay
      const s = Math.sqrt(zeta * zeta - 1);
      const r1 = -w0 * (zeta - s);
      const r2 = -w0 * (zeta + s);
      const A = (r2 + v0) / (r1 - r2);
      const B = (-r1 - v0) / (r1 - r2);
      x = 1 + A * Math.exp(r1 * t) + B * Math.exp(r2 * t);
    }

    if (cfg.overshootClamping && x > 1) return 1;
    return x;
  }

  /**
   * Deterministic physical spring matching Remotion / SwiftUI semantics.
   * @param {object} opts { t, delay=0, from=0, to=1, mass, stiffness, damping, preset, overshootClamping, initialVelocity }
   */
  function spring(opts) {
    const base = opts.preset && SPRING_PRESETS[opts.preset] ? SPRING_PRESETS[opts.preset] : {};
    const cfg = {
      mass: opts.mass ?? base.mass ?? 1,
      stiffness: opts.stiffness ?? base.stiffness ?? 180,
      damping: opts.damping ?? base.damping ?? 20,
      initialVelocity: opts.initialVelocity ?? 0,
      overshootClamping: Boolean(opts.overshootClamping),
    };
    const localT = (opts.t ?? 0) - (opts.delay ?? 0);
    const u = evalSpringUnit(localT, cfg);
    const from = opts.from ?? 0;
    const to = opts.to ?? 1;
    return from + (to - from) * u;
  }

  /**
   * Computes exact settling time (seconds) for a spring config so timelines can align to beats.
   */
  function measureSpring(opts = {}, threshold = 0.002) {
    const base = opts.preset && SPRING_PRESETS[opts.preset] ? SPRING_PRESETS[opts.preset] : {};
    const cfg = {
      mass: opts.mass ?? base.mass ?? 1,
      stiffness: opts.stiffness ?? base.stiffness ?? 180,
      damping: opts.damping ?? base.damping ?? 20,
      initialVelocity: opts.initialVelocity ?? 0,
      overshootClamping: Boolean(opts.overshootClamping),
    };
    const dt = 1 / 120;
    let settledCount = 0;
    for (let i = 1; i <= 1200; i++) {
      const t = i * dt;
      const x = evalSpringUnit(t, cfg);
      const xp = evalSpringUnit(t - dt, cfg);
      const vel = Math.abs((x - xp) / dt);
      if (Math.abs(x - 1) <= threshold && vel <= threshold * 4) {
        settledCount++;
        if (settledCount >= 6) return Number((t - 5 * dt).toFixed(3));
      } else {
        settledCount = 0;
      }
    }
    return 10.0;
  }

  // ---------------- 3. MULTI-KEYFRAME INTERPOLATE & OKLCH COLOR ENGINE ----------------
  function interpolate(input, inputRange, outputRange, opts = {}) {
    const n = inputRange.length;
    if (n < 2 || n !== outputRange.length) {
      throw new Error("interpolate: inputRange and outputRange must have equal length >= 2");
    }
    const extL = opts.extrapolateLeft ?? "clamp";
    const extR = opts.extrapolateRight ?? "clamp";
    const easing = opts.easing || Easing.linear;

    if (input <= inputRange[0]) {
      if (extL === "clamp") return outputRange[0];
      if (extL === "identity") return input;
      const span = inputRange[1] - inputRange[0];
      const u = (input - inputRange[0]) / (span || 1);
      return outputRange[0] + u * (outputRange[1] - outputRange[0]);
    }
    if (input >= inputRange[n - 1]) {
      if (extR === "clamp") return outputRange[n - 1];
      if (extR === "identity") return input;
      const span = inputRange[n - 1] - inputRange[n - 2];
      const u = (input - inputRange[n - 2]) / (span || 1);
      return outputRange[n - 2] + u * (outputRange[n - 1] - outputRange[n - 2]);
    }

    let i = 0;
    while (i < n - 2 && input > inputRange[i + 1]) i++;
    const span = inputRange[i + 1] - inputRange[i];
    const u = span === 0 ? 0 : (input - inputRange[i]) / span;
    const e = easing(clamp01(u));
    return outputRange[i] + e * (outputRange[i + 1] - outputRange[i]);
  }

  function hexToRgb(hex) {
    const h = hex.replace("#", "").trim();
    const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
    const num = parseInt(full, 16);
    return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
  }

  function srgbToLin(c) {
    const x = c / 255;
    return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  }

  function linToSrgb(x) {
    const clamped = Math.max(0, Math.min(1, x));
    const v = clamped <= 0.0031308 ? 12.92 * clamped : 1.055 * Math.pow(clamped, 1 / 2.4) - 0.055;
    return Math.round(v * 255);
  }

  function rgbToOklch(r, g, b) {
    const lr = srgbToLin(r), lg = srgbToLin(g), lb = srgbToLin(b);
    const l = Math.cbrt(0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb);
    const m = Math.cbrt(0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb);
    const s = Math.cbrt(0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb);
    const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
    const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
    const B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
    const C = Math.hypot(A, B);
    const H = C < 1e-6 ? 0 : Math.atan2(B, A);
    return [L, C, H];
  }

  function oklchToHex(L, C, H) {
    const A = C * Math.cos(H);
    const B = C * Math.sin(H);
    const l = L + 0.3963377774 * A + 0.2158037573 * B;
    const m = L - 0.1055613458 * A - 0.0638541728 * B;
    const s = L - 0.0894841775 * A - 1.2914855480 * B;
    const l3 = l * l * l, m3 = m * m * m, s3 = s * s * s;
    const lr = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3;
    const lg = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3;
    const lb = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3;
    const r = linToSrgb(lr), g = linToSrgb(lg), b = linToSrgb(lb);
    return "#" + ((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1);
  }

  /**
   * Perceptually uniform OKLCH color interpolation (avoids muddy RGB midtones).
   */
  function interpolateOKLCH(u, hexA, hexB) {
    const x = clamp01(u);
    const [L1, C1, H1] = rgbToOklch(...hexToRgb(hexA));
    const [L2, C2, H2] = rgbToOklch(...hexToRgb(hexB));
    let dH = H2 - H1;
    if (dH > Math.PI) dH -= Math.PI * 2;
    if (dH < -Math.PI) dH += Math.PI * 2;
    const H = C1 < 1e-4 ? H2 : (C2 < 1e-4 ? H1 : H1 + dH * x);
    return oklchToHex(lerp(L1, L2, x), lerp(C1, C2, x), H);
  }

  function interpolateColors(input, inputRange, colorRange) {
    const n = inputRange.length;
    if (input <= inputRange[0]) return colorRange[0];
    if (input >= inputRange[n - 1]) return colorRange[n - 1];
    let i = 0;
    while (i < n - 2 && input > inputRange[i + 1]) i++;
    const span = inputRange[i + 1] - inputRange[i];
    const u = span === 0 ? 0 : (input - inputRange[i]) / span;
    return interpolateOKLCH(u, colorRange[i], colorRange[i + 1]);
  }

  // ---------------- 4. DETERMINISTIC ORGANIC GRADIENT NOISE (2D & 3D) ----------------
  function fade5(t) { return t * t * t * (t * (t * 6 - 15) + 10); }

  function hash3(ix, iy, iz, seed) {
    let h = Math.imul(ix, 374761393) + Math.imul(iy, 668265263) + Math.imul(iz, 2147483647) + Math.imul(seed, 1274126177);
    h = (h ^ (h >>> 13)) * 1274126177;
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
  }

  function grad2(ix, iy, dx, dy, seed) {
    const ang = hash3(ix, iy, 0, seed) * Math.PI * 2;
    return Math.cos(ang) * dx + Math.sin(ang) * dy;
  }

  function noise2D(x, y, seed = 1337) {
    const ix = Math.floor(x), iy = Math.floor(y);
    const fx = x - ix, fy = y - iy;
    const u = fade5(fx), v = fade5(fy);
    const n00 = grad2(ix, iy, fx, fy, seed);
    const n10 = grad2(ix + 1, iy, fx - 1, fy, seed);
    const n01 = grad2(ix, iy + 1, fx, fy - 1, seed);
    const n11 = grad2(ix + 1, iy + 1, fx - 1, fy - 1, seed);
    return lerp(lerp(n00, n10, u), lerp(n01, n11, u), v);
  }

  function noise3D(x, y, z, seed = 1337) {
    const iz = Math.floor(z), fz = z - iz;
    const w = fade5(fz);
    const a = noise2D(x + iz * 17.3, y - iz * 11.7, seed + iz * 31);
    const b = noise2D(x + (iz + 1) * 17.3, y - (iz + 1) * 11.7, seed + (iz + 1) * 31);
    return lerp(a, b, w);
  }

  /**
   * Seamless looping organic handheld camera drift over exact period `loopDur`.
   */
  function handheldCamera(t, { loopDur = 4.0, ampX = 8, ampY = 6, ampRot = 0.65, radius = 0.9, seed = 7 } = {}) {
    const a = (t / loopDur) * Math.PI * 2;
    const cx = Math.cos(a) * radius;
    const cy = Math.sin(a) * radius;
    return {
      x: noise2D(cx + 3.1, cy + 1.7, seed) * ampX,
      y: noise2D(cx - 4.7, cy + 8.3, seed + 19) * ampY,
      rot: noise2D(cx + 9.2, cy - 2.4, seed + 41) * ampRot,
    };
  }

  // ---------------- 5. SVG PATH ENGINE (DRAW, TANGENT FLIGHT, SHAPE MORPH) ----------------
  function evolvePath(pathEl, progress, opts = {}) {
    const len = pathEl.getTotalLength();
    const u = clamp01(progress);
    if (opts.tail != null) {
      // Traveling laser comet along path: visible segment [head - tail, head]
      const head = u * len;
      const tailLen = Math.min(head, clamp01(opts.tail) * len);
      pathEl.style.strokeDasharray = `${tailLen.toFixed(2)} ${(len + 2).toFixed(2)}`;
      pathEl.style.strokeDashoffset = `${(-(head - tailLen)).toFixed(2)}`;
      return len;
    }
    const drawLen = len * u;
    pathEl.style.strokeDasharray = `${len.toFixed(2)}`;
    pathEl.style.strokeDashoffset = `${(opts.reverse ? -(len - drawLen) : (len - drawLen)).toFixed(2)}`;
    return len;
  }

  /**
   * Computes exact position and tangent orientation angle along any SVG path at u in [0, 1].
   */
  function followPath(pathEl, progress) {
    const len = pathEl.getTotalLength();
    const d = clamp01(progress) * len;
    const eps = Math.max(0.5, len * 0.002);
    const p = pathEl.getPointAtLength(d);
    const p0 = pathEl.getPointAtLength(Math.max(0, d - eps));
    const p1 = pathEl.getPointAtLength(Math.min(len, d + eps));
    const angleRad = Math.atan2(p1.y - p0.y, p1.x - p0.x);
    return {
      x: p.x,
      y: p.y,
      angleRad,
      angleDeg: (angleRad * 180) / Math.PI,
      length: len,
    };
  }

  /**
   * Samples N equal-arc-length points around any SVG path for smooth shape morphing.
   */
  function samplePathPoints(pathEl, count = 72) {
    const len = pathEl.getTotalLength();
    const pts = [];
    for (let i = 0; i < count; i++) {
      const p = pathEl.getPointAtLength((i / count) * len);
      pts.push([p.x, p.y]);
    }
    return pts;
  }

  /**
   * Morphs two equal-length point rings into a smooth closed SVG path string.
   */
  function morphPointsToPath(ptsA, ptsB, u, smooth = true) {
    const x = clamp01(u);
    const n = Math.min(ptsA.length, ptsB.length);
    const pts = new Array(n);
    for (let i = 0; i < n; i++) {
      pts[i] = [lerp(ptsA[i][0], ptsB[i][0], x), lerp(ptsA[i][1], ptsB[i][1], x)];
    }
    if (!smooth) {
      return `M ${pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(" L ")} Z`;
    }
    // Smooth closed quadratic midpoint spline (zero sharp polygon kinks)
    let d = "";
    for (let i = 0; i < n; i++) {
      const curr = pts[i];
      const next = pts[(i + 1) % n];
      const mx = (curr[0] + next[0]) * 0.5;
      const my = (curr[1] + next[1]) * 0.5;
      if (i === 0) {
        const prev = pts[n - 1];
        d += `M ${((prev[0] + curr[0]) * 0.5).toFixed(2)} ${((prev[1] + curr[1]) * 0.5).toFixed(2)} `;
      }
      d += `Q ${curr[0].toFixed(2)} ${curr[1].toFixed(2)} ${mx.toFixed(2)} ${my.toFixed(2)} `;
    }
    return d + "Z";
  }

  // ---------------- 6. AUDIO FFT SPECTRUM SAMPLER ----------------
  /**
   * Samples pre-baked 60fps FFT spectrum JSON produced by scripts/audio_synth.py --write-fft.
   * Returns interpolated band magnitudes [0..1] plus bass / mid / treble / energy scalars.
   */
  function sampleFFT(fftData, t) {
    const fps = fftData.fps || 60;
    const frames = fftData.frames || [];
    if (frames.length === 0) return { bands: [], bass: 0, mid: 0, treble: 0, energy: 0 };

    const fFloat = Math.max(0, Math.min(frames.length - 1, t * fps));
    const i0 = Math.floor(fFloat);
    const i1 = Math.min(frames.length - 1, i0 + 1);
    const frac = fFloat - i0;
    const a = frames[i0], b = frames[i1];
    const bands = a.map((v, idx) => lerp(v, b[idx], frac));

    const third = Math.max(1, Math.floor(bands.length / 3));
    const avg = (arr) => arr.reduce((s, v) => s + v, 0) / Math.max(1, arr.length);
    const bass = avg(bands.slice(0, third));
    const mid = avg(bands.slice(third, third * 2));
    const treble = avg(bands.slice(third * 2));
    return { bands, bass, mid, treble, energy: avg(bands) };
  }

  /**
   * Deterministic physical 120 BPM electronic beat + melody spectrum generator
   * (exact same output shape as sampleFFT() for standalone browser previews without WAV).
   */
  function synthBeatSpectrum(t, bpm = 120, bandCount = 24) {
    const beat = 60 / bpm;
    const beatIdx = Math.floor(t / beat);
    const beatPhase = ((t % beat) + beat) % beat / beat;
    const halfPhase = ((t % (beat * 0.5)) + beat * 0.5) % (beat * 0.5) / (beat * 0.5);
    const offBeat = ((t + beat * 0.5) % beat) / beat;

    const kick = Math.exp(-beatPhase * 8.5);
    const snare = (beatIdx % 2 === 1) ? Math.exp(-beatPhase * 11.0) : 0.18 * Math.exp(-beatPhase * 14.0);
    const hat = Math.exp(-offBeat * 15.0) * 0.72 + Math.exp(-halfPhase * 18.0) * 0.35;
    const arpCenter = 0.34 + 0.42 * (0.5 + 0.5 * Math.sin(t * 2.6 + Math.floor(t / (beat * 0.5)) * 0.85));

    const bands = [];
    for (let i = 0; i < bandCount; i++) {
      const u = i / Math.max(1, bandCount - 1);
      const lowBell = Math.exp(-Math.pow(u / 0.22, 2)) * kick * 0.96;
      const midBell = Math.exp(-Math.pow((u - 0.44) / 0.20, 2)) * (snare * 0.72 + 0.24 * Math.exp(-halfPhase * 6.0));
      const arpBell = Math.exp(-Math.pow((u - arpCenter) / 0.11, 2)) * (0.55 + 0.45 * Math.exp(-halfPhase * 7.0));
      const hiBell = Math.exp(-Math.pow((u - 0.88) / 0.18, 2)) * hat * 0.86;
      const organic = 0.08 + 0.08 * (0.5 + 0.5 * noise2D(u * 4.5, t * 2.2, 91));
      bands.push(clamp01(lowBell + midBell * 0.85 + arpBell * 0.78 + hiBell + organic));
    }
    const third = Math.max(1, Math.floor(bandCount / 3));
    const avg = (arr) => arr.reduce((s, v) => s + v, 0) / Math.max(1, arr.length);
    return {
      bands,
      bass: avg(bands.slice(0, third)),
      mid: avg(bands.slice(third, third * 2)),
      treble: avg(bands.slice(third * 2)),
      energy: avg(bands),
    };
  }

  global.VibeMotion = {
    clamp01,
    lerp,
    Easing,
    SPRING_PRESETS,
    spring,
    measureSpring,
    interpolate,
    interpolateOKLCH,
    interpolateColors,
    noise2D,
    noise3D,
    handheldCamera,
    evolvePath,
    followPath,
    samplePathPoints,
    morphPointsToPath,
    sampleFFT,
    synthBeatSpectrum,
  };
})(typeof window !== "undefined" ? window : globalThis);
