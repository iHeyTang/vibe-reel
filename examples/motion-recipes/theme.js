/**
 * Shared Theme Skin Layer for vibe-reel Motion Recipes.
 *
 * Demonstrates "Motion Skeleton vs. Visual Skin Decoupling":
 * Every recipe keeps the exact same deterministic math in window.__renderTime(t)
 * while switching effortlessly across 4 distinct visual design languages:
 *   - studio-paper   (Light Minimalist Paper & Dot-Grid)
 *   - obsidian-tech  (Dark Cyber/Developer Grid & Luminous Rim)
 *   - warm-editorial (Archival Cream Paper & Classic Serif Typography)
 *   - dopamine-pop   (Vibrant Pop Canvas & Neo-Brutalist Hard Shadows)
 *
 * Usage:
 *   ?theme=obsidian-tech
 *   window.__setTheme("warm-editorial")
 *   iframe.contentWindow.postMessage({ type: "theme", theme: "dopamine-pop" }, "*")
 */
(function () {
  const VALID = new Set(["studio-paper", "obsidian-tech", "warm-editorial", "dopamine-pop"]);

  const CSS = `
    :root, :root[data-theme="studio-paper"] {
      --bg-base: #faf9f6;
      --bg-canvas:
        radial-gradient(circle at 50% 44%, rgba(99, 102, 241, 0.06), transparent 58%),
        radial-gradient(rgba(20, 20, 24, 0.085) 1.1px, transparent 1.1px) 0 0 / 26px 26px,
        #faf9f6;
      --stage-base: #fcfcfb;
      --stage-bg:
        radial-gradient(circle at 50% 50%, rgba(56, 189, 248, 0.05), transparent 62%),
        linear-gradient(rgba(20, 20, 24, 0.035) 1px, transparent 1px) 0 0 / 24px 24px,
        linear-gradient(90deg, rgba(20, 20, 24, 0.035) 1px, transparent 1px) 0 0 / 24px 24px,
        #fcfcfb;
      --surface: #ffffff;
      --surface-2: #f3f3f0;
      --surface-glass: rgba(255, 255, 255, 0.94);
      --ink: #141418;
      --ink-2: #3f3f46;
      --ink-3: #71717a;
      --border: rgba(20, 20, 24, 0.09);
      --border-w: 1.5px;
      --corner-tick: rgba(20, 20, 24, 0.16);
      --card-shadow: 0 16px 40px rgba(15, 23, 42, 0.065);
      --pill-bg: #141418;
      --pill-ink: #ffffff;
      --track-bg: #e8e8e4;
      --watermark: rgba(20, 20, 24, 0.065);
      --caliper: rgba(20, 20, 24, 0.25);
      --shadow-floor: rgba(20, 20, 24, 0.22);
      --dot-bg: radial-gradient(circle at 34% 30%, #3d3e4a 0%, #16161c 56%, #09090c 100%);
      --dot-border: transparent;
      --dot-shadow: 0 10px 22px rgba(15, 15, 22, 0.24), inset 0 1.5px 3px rgba(255, 255, 255, 0.34);
      --hero-bg: linear-gradient(148deg, #22232c 0%, #121217 55%, #09090d 100%);
      --hero-border: rgba(255, 255, 255, 0.16);
      --hero-shadow: 0 26px 56px rgba(15, 23, 42, 0.26), 0 6px 16px rgba(15, 23, 42, 0.12), inset 0 1.5px 2px rgba(255, 255, 255, 0.28);
      --device-bg: linear-gradient(150deg, #24262f 0%, #14151a 58%, #0a0b0f 100%);
      --device-border: rgba(255, 255, 255, 0.16);
      --device-shadow: 0 28px 60px rgba(15, 23, 42, 0.30), 0 6px 18px rgba(15, 23, 42, 0.16), inset 0 2px 3px rgba(255, 255, 255, 0.22);
      --ptr-fill: #141418;
      --ptr-stroke: #ffffff;
      --accent-1: #38bdf8;
      --accent-2: #6366f1;
      --accent-3: #10b981;
      --title-grad: linear-gradient(180deg, #141418 0%, #3f3f46 100%);
      --font-display: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --font-sans: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --aura-grad: radial-gradient(circle, rgba(56, 189, 248, 0.22) 0%, rgba(99, 102, 241, 0.14) 24%, rgba(129, 140, 248, 0.065) 46%, rgba(129, 140, 248, 0.018) 66%, transparent 84%);
      --step-off: rgba(20, 20, 24, 0.13);
      --sheen-grad: linear-gradient(115deg, transparent 36%, rgba(255, 255, 255, 0.72) 50%, transparent 64%);
    }

    :root[data-theme="obsidian-tech"] {
      --bg-base: #090b10;
      --bg-canvas:
        radial-gradient(circle at 50% 42%, rgba(56, 189, 248, 0.11), transparent 56%),
        linear-gradient(rgba(148, 163, 184, 0.06) 1px, transparent 1px) 0 0 / 28px 28px,
        linear-gradient(90deg, rgba(148, 163, 184, 0.06) 1px, transparent 1px) 0 0 / 28px 28px,
        #090b10;
      --stage-base: #0e131e;
      --stage-bg:
        radial-gradient(circle at 50% 50%, rgba(56, 189, 248, 0.09), transparent 62%),
        linear-gradient(rgba(148, 163, 184, 0.06) 1px, transparent 1px) 0 0 / 24px 24px,
        linear-gradient(90deg, rgba(148, 163, 184, 0.06) 1px, transparent 1px) 0 0 / 24px 24px,
        #0e131e;
      --surface: #121724;
      --surface-2: #1b2335;
      --surface-glass: rgba(18, 23, 36, 0.92);
      --ink: #f4f7fb;
      --ink-2: #cbd5e1;
      --ink-3: #8b9ab0;
      --border: rgba(148, 163, 184, 0.18);
      --border-w: 1.5px;
      --corner-tick: rgba(56, 189, 248, 0.36);
      --card-shadow: 0 20px 50px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
      --pill-bg: #38bdf8;
      --pill-ink: #071019;
      --track-bg: #232c40;
      --watermark: rgba(255, 255, 255, 0.06);
      --caliper: rgba(56, 189, 248, 0.42);
      --shadow-floor: rgba(56, 189, 248, 0.32);
      --dot-bg: radial-gradient(circle at 34% 30%, #ffffff 0%, #7dd3fc 48%, #0284c7 100%);
      --dot-border: rgba(255, 255, 255, 0.45);
      --dot-shadow: 0 0 28px rgba(56, 189, 248, 0.65), inset 0 1.5px 3px rgba(255, 255, 255, 0.85);
      --hero-bg: linear-gradient(148deg, #1b2438 0%, #101625 56%, #090d16 100%);
      --hero-border: rgba(56, 189, 248, 0.38);
      --hero-shadow: 0 0 44px rgba(56, 189, 248, 0.24), 0 24px 56px rgba(0, 0, 0, 0.65), inset 0 1.5px 2px rgba(125, 211, 252, 0.32);
      --device-bg: linear-gradient(150deg, #1e283c 0%, #111726 58%, #090d16 100%);
      --device-border: rgba(56, 189, 248, 0.32);
      --device-shadow: 0 0 40px rgba(56, 189, 248, 0.16), 0 28px 60px rgba(0, 0, 0, 0.65), inset 0 2px 3px rgba(255, 255, 255, 0.18);
      --ptr-fill: #f8fafc;
      --ptr-stroke: #090b10;
      --accent-1: #38bdf8;
      --accent-2: #818cf8;
      --accent-3: #4ade80;
      --title-grad: linear-gradient(180deg, #ffffff 0%, #94a3b8 100%);
      --font-display: ui-sans-serif, Inter, "PingFang SC", -apple-system, sans-serif;
      --font-sans: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --aura-grad: radial-gradient(circle, rgba(56, 189, 248, 0.30) 0%, rgba(99, 102, 241, 0.18) 24%, rgba(129, 140, 248, 0.08) 48%, rgba(129, 140, 248, 0.022) 68%, transparent 86%);
      --step-off: rgba(148, 163, 184, 0.24);
      --sheen-grad: linear-gradient(115deg, transparent 36%, rgba(125, 211, 252, 0.28) 50%, transparent 64%);
    }

    :root[data-theme="warm-editorial"] {
      --bg-base: #f5efe4;
      --bg-canvas:
        radial-gradient(circle at 50% 35%, rgba(200, 90, 50, 0.08), transparent 60%),
        linear-gradient(180deg, #f7f1e6 0%, #efe6d7 100%);
      --stage-base: #fcf8f0;
      --stage-bg:
        linear-gradient(rgba(82, 62, 42, 0.045) 1px, transparent 1px) 0 0 / 28px 28px,
        linear-gradient(90deg, rgba(82, 62, 42, 0.045) 1px, transparent 1px) 0 0 / 28px 28px,
        #fcf8f0;
      --surface: #fffdf8;
      --surface-2: #efe7d8;
      --surface-glass: rgba(255, 253, 248, 0.95);
      --ink: #211a14;
      --ink-2: #524438;
      --ink-3: #867564;
      --border: rgba(68, 50, 34, 0.14);
      --border-w: 1.5px;
      --corner-tick: rgba(168, 86, 48, 0.35);
      --card-shadow: 0 18px 42px rgba(62, 44, 24, 0.08);
      --pill-bg: #261d17;
      --pill-ink: #fbf6ec;
      --track-bg: #e4dac8;
      --watermark: rgba(68, 50, 34, 0.075);
      --caliper: rgba(168, 86, 48, 0.38);
      --shadow-floor: rgba(62, 44, 24, 0.24);
      --dot-bg: radial-gradient(circle at 34% 30%, #e47e54 0%, #c85a32 58%, #8f391b 100%);
      --dot-border: transparent;
      --dot-shadow: 0 12px 24px rgba(143, 57, 27, 0.28), inset 0 1.5px 3px rgba(255, 236, 224, 0.45);
      --hero-bg: linear-gradient(148deg, #36281f 0%, #241b15 56%, #17110d 100%);
      --hero-border: rgba(212, 155, 53, 0.34);
      --hero-shadow: 0 26px 54px rgba(42, 28, 16, 0.28), inset 0 1.5px 2px rgba(255, 232, 198, 0.25);
      --device-bg: linear-gradient(150deg, #382a21 0%, #241b15 58%, #16100c 100%);
      --device-border: rgba(212, 155, 53, 0.30);
      --device-shadow: 0 28px 56px rgba(42, 28, 16, 0.30), inset 0 2px 3px rgba(255, 232, 198, 0.20);
      --ptr-fill: #261d17;
      --ptr-stroke: #fffdf8;
      --accent-1: #c85a32;
      --accent-2: #d49b35;
      --accent-3: #3a7d5c;
      --title-grad: linear-gradient(180deg, #211a14 0%, #5c4636 100%);
      --font-display: "Songti SC", "STSong", "Noto Serif SC", Georgia, "Times New Roman", serif;
      --font-sans: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --aura-grad: radial-gradient(circle, rgba(200, 90, 50, 0.20) 0%, rgba(212, 155, 53, 0.12) 26%, rgba(212, 155, 53, 0.05) 48%, rgba(200, 90, 50, 0.014) 68%, transparent 86%);
      --step-off: rgba(68, 50, 34, 0.16);
      --sheen-grad: linear-gradient(115deg, transparent 36%, rgba(255, 244, 224, 0.72) 50%, transparent 64%);
    }

    :root[data-theme="dopamine-pop"] {
      --bg-base: #fff7d6;
      --bg-canvas:
        radial-gradient(circle at 18% 18%, rgba(255, 92, 138, 0.16), transparent 46%),
        radial-gradient(circle at 84% 82%, rgba(41, 163, 255, 0.16), transparent 48%),
        radial-gradient(rgba(20, 20, 20, 0.16) 1.5px, transparent 1.5px) 0 0 / 22px 22px,
        #fff7d6;
      --stage-base: #ffffff;
      --stage-bg:
        radial-gradient(rgba(20, 20, 20, 0.11) 1.2px, transparent 1.2px) 0 0 / 20px 20px,
        #ffffff;
      --surface: #ffffff;
      --surface-2: #fef08a;
      --surface-glass: #ffffff;
      --ink: #111111;
      --ink-2: #27272a;
      --ink-3: #52525b;
      --border: #111111;
      --border-w: 2.5px;
      --corner-tick: #111111;
      --card-shadow: 6px 6px 0 #111111;
      --pill-bg: #111111;
      --pill-ink: #ffe600;
      --track-bg: #fde68a;
      --watermark: rgba(255, 61, 127, 0.13);
      --caliper: #111111;
      --shadow-floor: rgba(17, 17, 17, 0.32);
      --dot-bg: radial-gradient(circle at 34% 30%, #ff7aa8 0%, #ff2e7a 58%, #db2777 100%);
      --dot-border: #111111;
      --dot-shadow: 4px 4px 0 #111111;
      --hero-bg: linear-gradient(142deg, #ff3d7f 0%, #ff7a00 100%);
      --hero-border: #111111;
      --hero-shadow: 8px 8px 0 #111111;
      --device-bg: linear-gradient(148deg, #7c3aed 0%, #2563eb 100%);
      --device-border: #111111;
      --device-shadow: 8px 8px 0 #111111;
      --ptr-fill: #ffe600;
      --ptr-stroke: #111111;
      --accent-1: #ff2e7a;
      --accent-2: #29a3ff;
      --accent-3: #00c875;
      --title-grad: linear-gradient(180deg, #111111 0%, #111111 100%);
      --font-display: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --font-sans: "PingFang SC", Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      --aura-grad: radial-gradient(circle, rgba(255, 46, 122, 0.24) 0%, rgba(255, 165, 71, 0.15) 26%, rgba(255, 209, 71, 0.07) 48%, rgba(255, 209, 71, 0.018) 68%, transparent 86%);
      --step-off: rgba(17, 17, 17, 0.18);
      --sheen-grad: linear-gradient(115deg, transparent 36%, rgba(255, 255, 255, 0.85) 50%, transparent 64%);
    }

    :root[data-theme="dopamine-pop"] #emblem-card,
    :root[data-theme="dopamine-pop"] #card,
    :root[data-theme="dopamine-pop"] #island,
    :root[data-theme="dopamine-pop"] #hub-card,
    :root[data-theme="dopamine-pop"] .node,
    :root[data-theme="dopamine-pop"] .compare-frame,
    :root[data-theme="dopamine-pop"] .m-card,
    :root[data-theme="dopamine-pop"] .editor,
    :root[data-theme="dopamine-pop"] .caption-card,
    :root[data-theme="dopamine-pop"] .app-win,
    :root[data-theme="dopamine-pop"] .composer,
    :root[data-theme="dopamine-pop"] #reply-card,
    :root[data-theme="dopamine-pop"] .step-card,
    :root[data-theme="dopamine-pop"] .a-swatch,
    :root[data-theme="dopamine-pop"] .side-card,
    :root[data-theme="dopamine-pop"] .lab-card,
    :root[data-theme="dopamine-pop"] .route-card,
    :root[data-theme="dopamine-pop"] .fft-card,
    :root[data-theme="dopamine-pop"] #logo-mark,
    :root[data-theme="dopamine-pop"] #launch-btn,
    :root[data-theme="dopamine-pop"] #cta-pill,
    :root[data-theme="dopamine-pop"] #device,
    :root[data-theme="dopamine-pop"] #pad,
    :root[data-theme="dopamine-pop"] #dot,
    :root[data-theme="dopamine-pop"] #subject,
    :root[data-theme="dopamine-pop"] .tile,
    :root[data-theme="dopamine-pop"] .card,
    :root[data-theme="dopamine-pop"] #stage {
      border-width: 2.5px !important;
      border-color: #111111 !important;
    }

    :root[data-theme="dopamine-pop"] #subject {
      box-shadow: 7px 7px 0 #111111 !important;
    }

    :root[data-theme="warm-editorial"] h1,
    :root[data-theme="warm-editorial"] h2,
    :root[data-theme="warm-editorial"] #label,
    :root[data-theme="warm-editorial"] #name,
    :root[data-theme="warm-editorial"] #watermark {
      font-family: var(--font-display) !important;
    }
  `;

  const styleEl = document.createElement("style");
  styleEl.id = "vibe-theme-style";
  styleEl.textContent = CSS;
  document.head.appendChild(styleEl);

  function applyTheme(id) {
    const next = VALID.has(id) ? id : "studio-paper";
    document.documentElement.setAttribute("data-theme", next);
    window.__currentTheme = next;
  }

  window.__setTheme = applyTheme;

  const initial = new URLSearchParams(location.search).get("theme") || "studio-paper";
  applyTheme(initial);

  window.addEventListener("message", (e) => {
    if (e.data && e.data.type === "theme" && typeof e.data.theme === "string") {
      applyTheme(e.data.theme);
    }
  });
})();
