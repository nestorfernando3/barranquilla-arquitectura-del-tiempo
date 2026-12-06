#!/usr/bin/env node
import { createRequire } from "module";
import { spawnSync } from "child_process";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
const { chromium } = require(
  "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/pw/node_modules/playwright-core"
);

const BASE = "http://127.0.0.1:4176/recorrido-narrativo";
const REPO = "/Users/nestor/Documents/barranquilla-arquitectura-del-tiempo";
const OUT_9x16 = path.join(REPO, "video-lanzamiento/vertical-9x16/assets/footage");
const OUT_16x9 = path.join(REPO, "video-lanzamiento/horizontal-16x9/assets/footage");
const TMP = "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/raw_frames";
const PLATES_ONLY = process.argv.includes("--plates-only");

fs.mkdirSync(OUT_9x16, { recursive: true });
fs.mkdirSync(OUT_16x9, { recursive: true });
if (!PLATES_ONLY) {
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(TMP, { recursive: true });
}

const CLIPS = [
  { slug: "estacion-montoya", frames: 90, dragPerFrame: 2.2, zoomSteps: 1 },
  { slug: "antigua-aduana", frames: 80, dragPerFrame: -2.0, zoomSteps: 2 },
  { slug: "hotel-el-prado", frames: 150, dragPerFrame: 1.6, zoomSteps: 2 },
  { slug: "cine-rex", frames: 80, dragPerFrame: -2.1, zoomSteps: 2 },
  { slug: "caja-agraria", frames: 80, dragPerFrame: 1.9, zoomSteps: 1 },
];

const browser = await chromium.launch({
  executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
  args: ["--use-gl=angle", "--use-angle=metal", "--enable-webgl", "--ignore-gpu-blocklist"],
});

function encodeClip(framePattern, outMp4) {
  const res = spawnSync(
    "ffmpeg",
    [
      "-y",
      "-hide_banner",
      "-loglevel",
      "error",
      "-framerate",
      "30",
      "-i",
      framePattern,
      "-c:v",
      "libx264",
      "-pix_fmt",
      "yuv420p",
      "-crf",
      "16",
      "-preset",
      "medium",
      "-g",
      "15",
      "-movflags",
      "+faststart",
      "-an",
      outMp4,
    ],
    { encoding: "utf8" }
  );
  if (res.status !== 0) {
    throw new Error(`ffmpeg failed for ${outMp4}: ${res.stderr}`);
  }
}

async function capture3DSet(label, width, height, outDir) {
  console.log(`=== Capturing 3D WebGL clips (${label}: ${width}x${height}) ===`);
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();

  for (const clip of CLIPS) {
    const dir = path.join(TMP, `${label}-${clip.slug}`);
    fs.mkdirSync(dir, { recursive: true });
    await page.goto(`${BASE}/edificio-garcia.html?modelo=${clip.slug}`, { waitUntil: "networkidle" });
    await page.waitForFunction(() => window.modelLoaded === true, { timeout: 25000 });
    await page.addStyleTag({
      content: `
        body > :not(#inspector-stage) {
          display: none !important;
          opacity: 0 !important;
        }
      `,
    });
    await page.waitForTimeout(350);

    // Gentle zoom-in so building fills >= 55% of frame cleanly
    await page.mouse.move(width * 0.5, height * 0.52);
    for (let z = 0; z < clip.zoomSteps; z++) {
      await page.mouse.wheel(0, -180);
      await page.waitForTimeout(80);
    }
    await page.waitForTimeout(250);

    // Smooth deterministic orbital drag across frames
    let cx = width * 0.5;
    const cy = height * 0.52;
    await page.mouse.move(cx, cy);
    await page.mouse.down();

    for (let f = 0; f < clip.frames; f++) {
      cx += clip.dragPerFrame;
      await page.mouse.move(cx, cy);
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
      const file = path.join(dir, `f-${String(f).padStart(4, "0")}.jpg`);
      await page.screenshot({ path: file, type: "jpeg", quality: 93 });
    }
    await page.mouse.up();

    const outMp4 = path.join(outDir, `${clip.slug}.mp4`);
    encodeClip(path.join(dir, "f-%04d.jpg"), outMp4);
    const sz = Math.round(fs.statSync(outMp4).size / 1024);
    console.log(`  ✓ ${clip.slug}.mp4 (${clip.frames}f, ${sz} KB)`);
  }

  await ctx.close();
}

async function captureUIPlates() {
  console.log("=== Capturing real live UI plates (9:16 mobile & 16:9 desktop) ===");

  // 1) Mobile 1080x1920 (540x960 @ 2x DPR)
  {
    const ctx = await browser.newContext({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
    const page = await ctx.newPage();
    await page.goto(`${BASE}/#parada=hotel-el-prado`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1800);
    // Switch to Model Mode so the building + 3D focuses are prominent
    await page.click("#btn-mobile-mode");
    await page.waitForTimeout(600);
    await page.click("#model-gesture-hint").catch(() => {});
    await page.locator("#stop-focuses .focus-btn").first().click();
    await page.waitForTimeout(1300);
    await page.screenshot({ path: path.join(OUT_9x16, "ui-tour-focus.png") });
    console.log("  ✓ 9:16 ui-tour-focus.png");

    // Open mobile Barranquilla mini-map
    await page.click("#btn-index");
    await page.waitForTimeout(300);
    await page.click("#btn-map-mobile");
    await page.waitForSelector("#city-map.open");
    await page.waitForFunction(() =>
      (document.getElementById("map-trail-all")?.getAttribute("points") || "").includes(",")
    );
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(OUT_9x16, "ui-tour-map.png") });
    console.log("  ✓ 9:16 ui-tour-map.png");
    await ctx.close();
  }

  // 2) Desktop 1920x1080 (1920x1080 @ 1x DPR for true 1080p scale)
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1.3333333 });
    const page = await ctx.newPage();
    await page.goto(`${BASE}/#parada=hotel-el-prado`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1800);
    await page.locator("#stop-focuses .focus-btn").first().click();
    await page.waitForTimeout(1400);
    await page.screenshot({ path: path.join(OUT_16x9, "ui-tour-focus.png") });
    console.log("  ✓ 16:9 ui-tour-focus.png");

    await page.click("#btn-map");
    await page.waitForSelector("#city-map.open");
    await page.waitForFunction(() =>
      (document.getElementById("map-trail-all")?.getAttribute("points") || "").includes(",")
    );
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(OUT_16x9, "ui-tour-map.png") });
    console.log("  ✓ 16:9 ui-tour-map.png");
    await ctx.close();
  }
}

try {
  if (!PLATES_ONLY) {
    await capture3DSet("9x16", 1080, 1920, OUT_9x16);
    await capture3DSet("16x9", 1920, 1080, OUT_16x9);
  }
  await captureUIPlates();
} finally {
  await browser.close();
  if (!PLATES_ONLY) {
    fs.rmSync(TMP, { recursive: true, force: true });
  }
}
console.log("ALL FOOTAGE CAPTURED CLEANLY.");
