#!/usr/bin/env node
/**
 * Deterministic 60fps Real Web App UI Recorder (Virtual RAF Clock + Cursor/Touch Overlay).
 *
 * Usage:
 *   node scripts/capture_webapp.mjs --config ./work/capture.json --playwright-root /path/to/repo/package.json
 *
 * capture.json example:
 * {
 *   "distDir": "/abs/path/to/app/dist",
 *   "outDir": "/abs/path/to/work/ui_frames",
 *   "width": 1440,
 *   "height": 860,
 *   "dpr": 1,
 *   "fps": 60,
 *   "duration": 6.0,
 *   "pointerStyle": "cursor",      // "cursor" (desktop) | "touch" (mobile)
 *   "readySelector": "#root",
 *   "actions": [
 *     { "t": 1.25, "selector": "#shuffle-btn" },
 *     { "t": 3.00, "selector": "#save-btn" }
 *   ]
 * }
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

function getArg(flag, fallback = null) {
  const idx = process.argv.indexOf(flag);
  return idx >= 0 && idx + 1 < process.argv.length ? process.argv[idx + 1] : fallback;
}

const configPath = getArg("--config");
if (!configPath) {
  console.error("Missing --config <capture.json>");
  process.exit(2);
}

const cfg = JSON.parse(fs.readFileSync(configPath, "utf8"));
const pwRoot = getArg("--playwright-root", path.join(process.cwd(), "package.json"));
const require = createRequire(pwRoot);
const { chromium } = require("@playwright/test");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".woff2": "font/woff2",
};

const FPS = Number(cfg.fps ?? 60);
const DURATION = Number(cfg.duration ?? 6.0);
const TOTAL_FRAMES = Math.round(FPS * DURATION);
const POINTER_STYLE = cfg.pointerStyle ?? "cursor";

fs.mkdirSync(cfg.outDir, { recursive: true });

const browser = await chromium.launch({
  channel: cfg.channel ?? "chrome",
  headless: true,
  args: [
    "--use-gl=angle",
    "--use-angle=swiftshader-webgl",
    "--enable-unsafe-swiftshader",
    "--disable-gpu-sandbox",
  ],
});

const context = await browser.newContext({
  viewport: { width: cfg.width ?? 1440, height: cfg.height ?? 860 },
  deviceScaleFactor: cfg.dpr ?? 1,
});
const page = await context.newPage();

// Virtual RAF + performance.now clock so animations advance deterministically per captured frame
await page.addInitScript(() => {
  let virtualNow = 1000;
  let nextId = 1;
  const callbacks = new Map();
  const origNow = performance.now.bind(performance);

  window.__enableVirtualClock = () => {
    virtualNow = origNow();
    performance.now = () => virtualNow;
    window.requestAnimationFrame = (cb) => {
      const id = nextId++;
      callbacks.set(id, cb);
      return id;
    };
    window.cancelAnimationFrame = (id) => callbacks.delete(id);
  };

  window.__stepFrames = (dtMs, count = 1) => {
    for (let i = 0; i < count; i++) {
      virtualNow += dtMs;
      const batch = Array.from(callbacks.entries());
      callbacks.clear();
      for (const [, cb] of batch) {
        try { cb(virtualNow); } catch {}
      }
    }
  };
});

// Serve dist/ via secure-context 127.0.0.1 virtual route (zero port binding)
const port = cfg.virtualPort ?? 41990;
const origin = `http://127.0.0.1:${port}`;
await page.route(`${origin}/**`, async (route) => {
  const url = new URL(route.request().url());
  const rel = url.pathname === "/" ? "/index.html" : url.pathname;
  let full = path.join(cfg.distDir, rel);
  if (!fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    full = path.join(cfg.distDir, "index.html");
  }
  await route.fulfill({
    status: 200,
    contentType: MIME[path.extname(full)] || "application/octet-stream",
    body: fs.readFileSync(full),
  });
});

await page.goto(`${origin}/`, { waitUntil: "networkidle" });
if (cfg.readySelector) await page.waitForSelector(cfg.readySelector);
await page.waitForTimeout(250);

// Inject pointer / touch overlay
await page.evaluate((style) => {
  const ptr = document.createElement("div");
  ptr.id = "__cvs_ptr";
  if (style === "touch") {
    ptr.style.cssText = `
      position:fixed; left:50%; top:40%; width:32px; height:32px; border-radius:999px;
      background:rgba(24,24,24,0.22); border:2.5px solid rgba(255,255,255,0.92);
      box-shadow:0 4px 12px rgba(0,0,0,0.22); transform:translate(-50%,-50%);
      z-index:99999; pointer-events:none;
    `;
  } else {
    ptr.style.cssText = `
      position:fixed; left:50%; top:40%; z-index:99999; pointer-events:none;
      transform:translate(-4px,-3px); filter:drop-shadow(0 4px 10px rgba(0,0,0,0.28));
    `;
    ptr.innerHTML = `<svg width="28" height="28" viewBox="0 0 28 28" fill="none">
      <path d="M5 3.5L22.5 14.2L14.3 15.8L10.2 23.5L5 3.5Z" fill="#181818" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/>
    </svg>`;
  }
  const ring = document.createElement("div");
  ring.id = "__cvs_ring";
  ring.style.cssText = `
    position:fixed; left:50%; top:40%; width:46px; height:46px; border-radius:999px;
    border:2.5px solid #2496e8; transform:translate(-50%,-50%) scale(0.3); opacity:0;
    z-index:99998; pointer-events:none;
  `;
  document.body.append(ring, ptr);
}, POINTER_STYLE);

// Build waypoints from scheduled actions
const actions = (cfg.actions ?? []).map((a) => ({ ...a, fired: false }));
const waypoints = [{ t: 0, x: (cfg.width ?? 1440) / 2, y: (cfg.height ?? 860) * 0.35 }];
for (const act of actions) {
  const box = await page.locator(act.selector).first().boundingBox();
  if (box) {
    act.x = box.x + box.width / 2;
    act.y = box.y + box.height / 2;
    waypoints.push({ t: Math.max(0.05, act.t - 0.08), x: act.x, y: act.y });
    waypoints.push({ t: act.t + 0.15, x: act.x, y: act.y });
  }
}
waypoints.push({ t: DURATION, ...waypoints[waypoints.length - 1] });

function samplePos(t) {
  for (let i = 0; i < waypoints.length - 1; i++) {
    const a = waypoints[i], b = waypoints[i + 1];
    if (t >= a.t && t <= b.t) {
      const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
      const ease = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
      return { x: a.x + (b.x - a.x) * ease, y: a.y + (b.y - a.y) * ease };
    }
  }
  return waypoints[waypoints.length - 1];
}

await page.evaluate(() => window.__enableVirtualClock());
const cdp = await context.newCDPSession(page);
const t0 = Date.now();
let lastClickT = -10;
let lastClickPos = { x: 0, y: 0 };

for (let f = 0; f < TOTAL_FRAMES; f++) {
  const t = f / FPS;
  const pos = samplePos(t);

  for (const act of actions) {
    if (!act.fired && t >= act.t) {
      act.fired = true;
      await page.locator(act.selector).first().click();
      lastClickT = t;
      lastClickPos = { x: act.x ?? pos.x, y: act.y ?? pos.y };
    }
  }

  const clickAge = t - lastClickT;
  await page.evaluate(({ x, y, clickAge, cx, cy, style }) => {
    const ptr = document.getElementById("__cvs_ptr");
    const ring = document.getElementById("__cvs_ring");
    const pressing = clickAge >= 0 && clickAge < 0.13;
    ptr.style.left = `${x}px`;
    ptr.style.top = `${y}px`;
    if (style === "touch") {
      ptr.style.transform = `translate(-50%,-50%) scale(${pressing ? 0.78 : 1})`;
      ptr.style.background = pressing ? "rgba(36,150,232,0.45)" : "rgba(24,24,24,0.22)";
    } else {
      ptr.style.transform = `translate(-4px,-3px) scale(${pressing ? 0.84 : 1})`;
    }
    if (clickAge >= 0 && clickAge < 0.40) {
      const u = clickAge / 0.40;
      ring.style.left = `${cx}px`;
      ring.style.top = `${cy}px`;
      ring.style.opacity = String((1 - u) * 0.88);
      ring.style.transform = `translate(-50%,-50%) scale(${0.35 + u * 1.25})`;
    } else {
      ring.style.opacity = "0";
    }
  }, { x: pos.x, y: pos.y, clickAge, cx: lastClickPos.x, cy: lastClickPos.y, style: POINTER_STYLE });

  await page.evaluate((dt) => window.__stepFrames(dt, 1), 1000 / FPS);

  const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 94 });
  fs.writeFileSync(
    path.join(cfg.outDir, `frame_${String(f).padStart(4, "0")}.jpg`),
    Buffer.from(data, "base64"),
  );
}

const sec = ((Date.now() - t0) / 1000).toFixed(2);
console.log(`Captured ${TOTAL_FRAMES} UI frames -> ${cfg.outDir} in ${sec}s (${(TOTAL_FRAMES / Number(sec)).toFixed(1)} fps)`);
await browser.close();
