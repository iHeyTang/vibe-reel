#!/usr/bin/env node
/**
 * Automated Motion Recipe Preview GIF Generator.
 *
 * Reads examples/motion-recipes/manifest.json, drives each recipe deterministically
 * via window.__renderTime(t) in headless Chrome, and encodes compact high-clarity
 * looping GIFs into examples/motion-recipes/previews/<id>.gif.
 *
 * Usage:
 *   node scripts/build_previews.mjs
 *   node scripts/build_previews.mjs --id 01-elastic-dot-intro
 *   node scripts/build_previews.mjs --playwright-root /path/to/project/package.json
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

function getArg(flag, fallback = null) {
  const idx = process.argv.indexOf(flag);
  return idx >= 0 && idx + 1 < process.argv.length ? process.argv[idx + 1] : fallback;
}

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const defaultManifest = path.resolve(scriptDir, "../examples/motion-recipes/manifest.json");
const manifestPath = path.resolve(getArg("--manifest", defaultManifest));
const recipesDir = path.dirname(manifestPath);
const onlyId = getArg("--id", null);
const width = Number(getArg("--width", "640"));
const height = Number(getArg("--height", "360"));
const outWidth = Number(getArg("--out-width", "480"));
const fps = Number(getArg("--fps", "20"));
const channel = getArg("--channel", "chrome");
const theme = getArg("--theme", "studio-paper");
const pwRoot = path.resolve(getArg("--playwright-root", path.join(process.cwd(), "package.json")));

const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const targets = onlyId
  ? (manifest.recipes || []).filter((r) => r.id === onlyId)
  : (manifest.recipes || []);

if (targets.length === 0) {
  console.error(onlyId ? `No recipe found with id "${onlyId}" in ${manifestPath}` : `No recipes in ${manifestPath}`);
  process.exit(1);
}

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
  ".gif": "image/gif",
};

const browser = await chromium.launch({
  channel,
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

page.on("pageerror", (e) => console.error("RECIPE PAGEERROR:", e));

const origin = "http://127.0.0.1:41991";
await page.route(`${origin}/**`, async (route) => {
  const url = new URL(route.request().url());
  const rel = url.pathname.replace(/^\/+/, "");
  const full = path.join(recipesDir, rel);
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

const cdp = await context.newCDPSession(page);
const totalStart = Date.now();

for (const recipe of targets) {
  const outGif = path.resolve(recipesDir, recipe.preview || path.join("previews", `${recipe.id}.gif`));
  fs.mkdirSync(path.dirname(outGif), { recursive: true });

  await page.goto(`${origin}/${recipe.file}?embed=1&theme=${encodeURIComponent(theme)}`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => window.__stageReady === true, null, { timeout: 15000 });

  const totalFrames = Math.max(2, Math.round(recipe.duration * fps));
  const vf = `scale=${outWidth}:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3`;

  const ff = spawn(
    "ffmpeg",
    [
      "-y",
      "-f", "image2pipe",
      "-vcodec", "mjpeg",
      "-framerate", String(fps),
      "-i", "-",
      "-vf", vf,
      "-loop", "0",
      outGif,
    ],
    { stdio: ["pipe", "ignore", "pipe"] }
  );

  let ffErr = "";
  ff.stderr.on("data", (d) => { ffErr += d.toString(); });

  const t0 = Date.now();
  for (let f = 0; f < totalFrames; f++) {
    const sec = f / fps;
    await page.evaluate((t) => window.__renderTime(t), sec);
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 92 });
    if (!ff.stdin.write(Buffer.from(data, "base64"))) {
      await new Promise((r) => ff.stdin.once("drain", r));
    }
  }

  ff.stdin.end();
  const exitCode = await new Promise((r) => ff.on("close", r));
  if (exitCode !== 0) {
    console.error(`FFmpeg failed for ${recipe.id}:\n${ffErr.slice(-1200)}`);
    await browser.close();
    process.exit(1);
  }

  const kb = (fs.statSync(outGif).size / 1024).toFixed(1);
  const secs = ((Date.now() - t0) / 1000).toFixed(2);
  console.log(`Generated ${path.relative(recipesDir, outGif)} (${totalFrames}f @ ${fps}fps, ${kb} KB, ${secs}s)`);
}

await browser.close();
console.log(`All ${targets.length} preview GIF(s) built in ${((Date.now() - totalStart) / 1000).toFixed(2)}s.`);
