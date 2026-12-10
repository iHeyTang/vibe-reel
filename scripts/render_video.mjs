#!/usr/bin/env node
/**
 * Universal Deterministic Stage Renderer (Playwright -> CDP -> FFmpeg BT.709 60fps MP4).
 *
 * Preview mode (fast keyframe QA):
 *   node scripts/render_video.mjs \
 *     --stage-dir ./work --stage stage.html \
 *     --width 1920 --height 1080 --preview-dir ./work/preview \
 *     --preview-times 0.5,3.0,8.5,15.0
 *
 * Production mode (zero-disk pipe into FFmpeg):
 *   node scripts/render_video.mjs \
 *     --stage-dir ./work --stage stage.html \
 *     --mount /packages=/abs/path/to/repo/packages \
 *     --width 1920 --height 1080 --fps 60 --duration 48.0 \
 *     --audio ./work/master_audio.wav --out ./out/promo.mp4
 */
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

function getArg(flag, fallback = null) {
  const idx = process.argv.indexOf(flag);
  return idx >= 0 && idx + 1 < process.argv.length ? process.argv[idx + 1] : fallback;
}
function getAllArgs(flag) {
  const out = [];
  for (let i = 0; i < process.argv.length; i++) {
    if (process.argv[i] === flag && i + 1 < process.argv.length) out.push(process.argv[i + 1]);
  }
  return out;
}

const stageDir = path.resolve(getArg("--stage-dir", "."));
const stageFile = getArg("--stage", "stage.html");
const width = Number(getArg("--width", "1920"));
const height = Number(getArg("--height", "1080"));
const fps = Number(getArg("--fps", "60"));
const duration = Number(getArg("--duration", "30.0"));
const audioPath = getArg("--audio", null);
const outMp4 = getArg("--out", null);
const previewDir = getArg("--preview-dir", null);
const previewTimesRaw = getArg("--preview-times", null);
const pwRoot = getArg("--playwright-root", path.join(process.cwd(), "package.json"));
const motionBlur = Math.max(1, Math.min(16, Number(getArg("--motion-blur", "1")) || 1));
const shutterAngle = Math.max(10, Math.min(360, Number(getArg("--shutter-angle", "180")) || 180));

// Parse extra virtual route mounts: --mount /packages=/abs/path/packages
const mounts = getAllArgs("--mount").map((spec) => {
  const eq = spec.indexOf("=");
  return { prefix: spec.slice(0, eq), dir: path.resolve(spec.slice(eq + 1)) };
});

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
  ".jpeg": "image/jpeg",
  ".woff2": "font/woff2",
};

const browser = await chromium.launch({
  channel: getArg("--channel", "chrome"),
  headless: true,
  args: [
    "--use-gl=angle",
    "--use-angle=swiftshader-webgl",
    "--enable-unsafe-swiftshader",
    "--disable-gpu-sandbox",
  ],
});

const context = await browser.newContext({
  viewport: { width, height },
  deviceScaleFactor: 1,
});
const page = await context.newPage();

page.on("pageerror", (e) => console.error("STAGE PAGEERROR:", e));
page.on("console", (msg) => {
  if (msg.type() === "error") console.error("STAGE CONSOLE ERR:", msg.text());
});

const origin = "http://127.0.0.1:41992";
await page.route(`${origin}/**`, async (route) => {
  const url = new URL(route.request().url());
  let full = null;
  for (const m of mounts) {
    if (url.pathname.startsWith(m.prefix)) {
      const sub = url.pathname.slice(m.prefix.length).replace(/^\/+/, "");
      full = path.join(m.dir, sub);
      break;
    }
  }
  if (!full) {
    const rel = url.pathname === "/" ? stageFile : url.pathname.replace(/^\/+/, "");
    full = path.join(stageDir, rel);
  }
  if (!fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    await route.fulfill({ status: 404, contentType: "text/plain", body: `Not found: ${url.pathname}` });
    return;
  }
  await route.fulfill({
    status: 200,
    contentType: MIME[path.extname(full)] || "application/octet-stream",
    body: fs.readFileSync(full),
  });
});

await page.goto(`${origin}/${stageFile}`, { waitUntil: "networkidle" });
await page.waitForFunction(() => window.__stageReady === true, null, { timeout: 20000 });
const cdp = await context.newCDPSession(page);

// ---------------- PREVIEW MODE ----------------
if (previewDir || previewTimesRaw) {
  const outP = path.resolve(previewDir || path.join(stageDir, "preview"));
  fs.mkdirSync(outP, { recursive: true });
  const times = (previewTimesRaw || "0.5,2.5,5.0,10.0").split(",").map(Number);
  const t0 = Date.now();
  for (let i = 0; i < times.length; i++) {
    const sec = times[i];
    await page.evaluate((t) => window.__renderTime(t), sec);
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 94 });
    const fname = `preview_${String(i + 1).padStart(2, "0")}_${sec.toFixed(2)}s.jpg`;
    fs.writeFileSync(path.join(outP, fname), Buffer.from(data, "base64"));
    console.log(`Saved ${fname}`);
  }
  console.log(`Captured ${times.length} previews in ${((Date.now() - t0) / 1000).toFixed(2)}s -> ${outP}`);
  await browser.close();
  process.exit(0);
}

// ---------------- FULL PRODUCTION RENDER ----------------
if (!outMp4) {
  console.error("Missing --out <output.mp4>");
  await browser.close();
  process.exit(2);
}
fs.mkdirSync(path.dirname(path.resolve(outMp4)), { recursive: true });

const totalFrames = Math.round(duration * fps);
const shutterFrac = shutterAngle / 360;
const baseColorVf = "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p";
const vfChain = motionBlur > 1
  ? `tmix=frames=${motionBlur},select='eq(mod(n\\,${motionBlur})\\,${motionBlur - 1})',setpts=N/(${fps}*TB),${baseColorVf}`
  : baseColorVf;

const ffArgs = [
  "-y",
  "-f", "image2pipe",
  "-vcodec", "mjpeg",
  "-framerate", String(fps * motionBlur),
  "-i", "-",
  ...(audioPath ? ["-i", path.resolve(audioPath)] : []),
  "-vf", vfChain,
  ...(motionBlur > 1 ? ["-r", String(fps)] : []),
  "-c:v", "libx264",
  "-preset", "medium",
  "-crf", "17",
  "-pix_fmt", "yuv420p",
  "-profile:v", "high",
  "-level", "4.2",
  "-color_range", "tv",
  "-colorspace", "bt709",
  "-color_primaries", "bt709",
  "-color_trc", "bt709",
  ...(audioPath ? ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"] : []),
  "-movflags", "+faststart",
  path.resolve(outMp4),
];

const ff = spawn("ffmpeg", ffArgs, { stdio: ["pipe", "inherit", "pipe"] });
let ffErr = "";
ff.stderr.on("data", (d) => { ffErr += d.toString(); });

const startMs = Date.now();
for (let f = 0; f < totalFrames; f++) {
  for (let s = 0; s < motionBlur; s++) {
    const subOffset = motionBlur > 1
      ? (shutterFrac * (motionBlur - 1 - s)) / (motionBlur - 1)
      : 0;
    const t = Math.max(0, (f - subOffset) / fps);
    await page.evaluate((sec) => window.__renderTime(sec), t);
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 96 });
    if (!ff.stdin.write(Buffer.from(data, "base64"))) {
      await new Promise((r) => ff.stdin.once("drain", r));
    }
  }
  if ((f + 1) % (fps * 4) === 0 || f === totalFrames - 1) {
    const elapsed = (Date.now() - startMs) / 1000;
    const rate = (f + 1) / elapsed;
    const eta = ((totalFrames - f - 1) / Math.max(0.1, rate)).toFixed(0);
    const mbTag = motionBlur > 1 ? ` [shutter ${motionBlur}x/${shutterAngle}°]` : "";
    console.log(`Progress: ${f + 1}/${totalFrames} (${(((f + 1) / totalFrames) * 100).toFixed(1)}%) | ${rate.toFixed(1)} fps${mbTag} | ETA ${eta}s`);
  }
}

ff.stdin.end();
const exitCode = await new Promise((r) => ff.on("close", r));
await browser.close();

if (exitCode !== 0) {
  console.error("FFmpeg failed:\n", ffErr.slice(-1500));
  process.exit(1);
}

const mb = (fs.statSync(outMp4).size / (1024 * 1024)).toFixed(2);
console.log(`DONE! ${totalFrames} frames @ ${fps}fps -> ${outMp4} (${mb} MB) in ${((Date.now() - startMs) / 1000).toFixed(1)}s`);
