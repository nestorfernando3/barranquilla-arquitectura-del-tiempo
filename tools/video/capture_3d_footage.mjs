#!/usr/bin/env node
import { createRequire } from "module";
import { spawnSync } from "child_process";
import http from "http";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
const { chromium } = require(
  "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/pw/node_modules/playwright-core"
);

const REPO = "/Users/nestor/Documents/barranquilla-arquitectura-del-tiempo";
const OUT_9x16 = path.join(REPO, "video-lanzamiento/vertical-9x16/assets/footage");
const OUT_16x9 = path.join(REPO, "video-lanzamiento/horizontal-16x9/assets/footage");
const TMP = "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/raw_frames_90s";
const PORT = 4179;
const BASE = `http://127.0.0.1:${PORT}/recorrido-narrativo`;

fs.mkdirSync(OUT_9x16, { recursive: true });
fs.mkdirSync(OUT_16x9, { recursive: true });
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".webp": "image/webp",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
  ".glb": "model/gltf-binary",
  ".wasm": "application/wasm",
};

function startServer() {
  const server = http.createServer((req, res) => {
    let filePath = path.join(REPO, decodeURIComponent(req.url.split("?")[0]));
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
      filePath = path.join(filePath, "index.html");
    }
    if (!fs.existsSync(filePath)) {
      res.writeHead(404);
      res.end("Not found");
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, {
      "Content-Type": MIME[ext] || "application/octet-stream",
      "Cache-Control": "no-store",
    });
    fs.createReadStream(filePath).pipe(res);
  });
  return new Promise((resolve) => server.listen(PORT, "127.0.0.1", () => resolve(server)));
}

/* 15 deterministic 30fps WebGL takes covering all 13 buildings across the 90.0s film */
const CLIPS = [
  {
    id: "estacion-montoya-alba",
    slug: "estacion-montoya",
    frames: 246, // 8.2s for 01-obertura
    mode: "obertura",
    az0: 36, az1: 50,
    el0: 11, el1: 15,
    distMul0: 1.04, distMul1: 0.94,
  },
  {
    id: "estacion-montoya",
    slug: "estacion-montoya",
    frames: 204, // 6.8s for 02-acto-i
    mode: "single",
    az0: -26, az1: 12,
    el0: 14, el1: 19,
    distMul0: 0.84, distMul1: 0.78,
  },
  {
    id: "iglesia-san-nicolas",
    slug: "iglesia-san-nicolas",
    frames: 156, // 5.2s for 02-acto-i
    mode: "single",
    az0: 24, az1: -10,
    el0: 10, el1: 20,
    distMul0: 0.88, distMul1: 0.80,
  },
  {
    id: "antigua-aduana",
    slug: "antigua-aduana",
    frames: 222, // 7.4s for 03-acto-ii
    mode: "single",
    az0: -28, az1: 18,
    el0: 11, el1: 17,
    distMul0: 0.86, distMul1: 0.78,
  },
  {
    id: "banco-dugand",
    slug: "banco-dugand",
    frames: 144, // 4.8s for 03-acto-ii
    mode: "single",
    az0: 28, az1: -16,
    el0: 11, el1: 16,
    distMul0: 0.82, distMul1: 0.76,
  },
  {
    id: "hotel-el-prado",
    slug: "hotel-el-prado",
    frames: 180, // 6.0s for 05-acto-iii-a (golden hour palms + pool!)
    mode: "single",
    az0: 32, az1: -14,
    el0: 24, el1: 14,
    distMul0: 0.90, distMul1: 0.80,
  },
  {
    id: "estadio-romelio-martinez",
    slug: "estadio-romelio-martinez",
    frames: 105, // 3.5s for 05-acto-iii-a
    mode: "single",
    az0: -22, az1: 14,
    el0: 10, el1: 18,
    distMul0: 0.82, distMul1: 0.75,
  },
  {
    id: "cine-rex",
    slug: "cine-rex",
    frames: 156, // 5.2s for 05-acto-iii-a
    mode: "single",
    az0: 36, az1: -12,
    el0: 13, el1: 18,
    distMul0: 0.84, distMul1: 0.77,
  },
  {
    id: "edificio-scadta",
    slug: "edificio-scadta",
    frames: 174, // 5.8s diptych for 06-acto-iii-b
    mode: "diptych",
    az0: 34, az1: -14,
    el0: 13, el1: 17,
    distMul0: 0.86, distMul1: 0.79,
  },
  {
    id: "intendencia-fluvial",
    slug: "intendencia-fluvial",
    frames: 174, // 5.8s diptych for 06-acto-iii-b
    mode: "diptych",
    az0: -28, az1: 20,
    el0: 12, el1: 16,
    distMul0: 0.86, distMul1: 0.79,
  },
  {
    id: "teatro-colon",
    slug: "teatro-colon",
    frames: 105, // 3.5s for 06-acto-iii-b
    mode: "single",
    az0: 30, az1: -8,
    el0: 11, el1: 19,
    distMul0: 0.84, distMul1: 0.77,
  },
  {
    id: "edificio-garcia",
    slug: "edificio-garcia",
    frames: 162, // 5.4s heroic ascent for 06-acto-iii-b
    mode: "single",
    az0: 38, az1: 8,
    el0: 9, el1: 20,
    distMul0: 0.85, distMul1: 0.75,
  },
  {
    id: "edificio-garcia-focus",
    slug: "edificio-garcia",
    frames: 246, // 8.2s live focus transitions for 07-interfaz
    mode: "focus-choreo",
  },
  {
    id: "bellas-artes",
    slug: "bellas-artes",
    frames: 105, // 3.5s diptych for 08-acto-iv
    mode: "diptych",
    az0: -24, az1: 16,
    el0: 12, el1: 16,
    distMul0: 0.86, distMul1: 0.80,
  },
  {
    id: "caja-agraria",
    slug: "caja-agraria",
    frames: 342, // 11.4s covers 08-acto-iv (0..6s) + 09-cierre pullback & still crown (6..11.4s)
    mode: "finale",
  },
];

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
      "fast",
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

async function captureOneClip(browser, formatLabel, width, height, outDir, clip) {
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const dir = path.join(TMP, `${formatLabel}-${clip.id}`);
  fs.mkdirSync(dir, { recursive: true });

  await page.goto(`${BASE}/edificio-garcia.html?modelo=${clip.slug}`, { waitUntil: "networkidle" });
  await page.waitForFunction(
    () => {
      if (!window.modelLoaded || !window.__inspector) return false;
      const sky = window.__inspector.scene.getObjectByName("entorno-cielo");
      if (!sky) return false;
      const u = sky.material.uniforms;
      return (
        u.uCloudReady.value === 1 &&
        u.uHorizonReady.value === 1 &&
        u.uPalmsReady.value === 1 &&
        u.uPalmsBReady.value === 1
      );
    },
    { timeout: 25000 }
  );

  await page.addStyleTag({
    content: `
      body > :not(#inspector-stage) {
        display: none !important;
        opacity: 0 !important;
      }
    `,
  });

  // Pause internal animation loop so we drive deterministic 30fps stepping cleanly
  await page.evaluate(() => {
    const { renderer, controls } = window.__inspector;
    renderer.setAnimationLoop(null);
    controls.autoRotate = false;
    controls.enableDamping = false;
  });

  const isPortrait = height > width;
  for (let f = 0; f < clip.frames; f++) {
    const tNorm = clip.frames > 1 ? f / (clip.frames - 1) : 0;
    const sec = f / 30;

    await page.evaluate(
      ({ clip, tNorm, sec, width, height, isPortrait }) => {
        const { camera, controls, defaultCam, env, renderer, scene } = window.__inspector;
        const DEG = Math.PI / 180;
        const smooth = (x) => {
          const c = Math.max(0, Math.min(1, x));
          return c * c * (3 - 2 * c);
        };
        const lerp = (a, b, t) => a + (b - a) * t;
        const lerp3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

        // Architectural shift-lens framing per format & mode
        let offX = 0;
        let offY = 0;
        if (clip.mode === "obertura") {
          offX = isPortrait ? 0 : -Math.round(width * 0.14);
          offY = isPortrait ? -Math.round(height * 0.11) : -Math.round(height * 0.04);
        } else if (clip.mode === "diptych") {
          offX = 0;
          offY = isPortrait ? Math.round(height * 0.02) : Math.round(height * 0.03);
        } else if (clip.mode === "focus-choreo") {
          offX = isPortrait ? 0 : -Math.round(width * 0.14);
          offY = isPortrait ? -Math.round(height * 0.08) : 0;
        } else if (clip.mode === "finale") {
          const cPhase = smooth((sec - 6.0) / 2.2);
          offX = isPortrait ? 0 : Math.round(lerp(-width * 0.11, -width * 0.15, cPhase));
          offY = isPortrait
            ? Math.round(lerp(height * 0.06, -height * 0.13, cPhase))
            : Math.round(lerp(height * 0.02, -height * 0.05, cPhase));
        } else {
          offX = isPortrait ? 0 : -Math.round(width * 0.115);
          offY = isPortrait ? Math.round(height * 0.085) : Math.round(height * 0.015);
        }
        camera.setViewOffset(width, height, offX, offY, width, height);

        if (clip.mode === "focus-choreo") {
          // Matches Scene 7 beats: wide -> Torre escalonada (at 1.0s) -> Marquesina y esquina (at 2.6s) -> Crown/Dial view (at 4.2s)
          const widePos = isPortrait ? [3.6, 2.3, 5.8] : [3.2, 2.1, 4.9];
          const wideTgt = [0.0, 1.15, 0.0];
          const f1Pos = isPortrait ? [2.8, 2.35, 4.3] : [2.5, 2.25, 3.5];
          const f1Tgt = [0.0, 1.45, 0.2];
          const f2Pos = isPortrait ? [-3.8, 1.75, 4.1] : [-3.4, 1.6, 3.2];
          const f2Tgt = [0.0, 0.82, 0.25];
          const f3Pos = isPortrait ? [2.9, 1.95, 4.8] : [2.6, 1.85, 4.1];
          const f3Tgt = [0.0, 1.18, 0.15];

          let pos, tgt;
          if (sec < 1.0) {
            pos = widePos; tgt = wideTgt;
          } else if (sec < 2.6) {
            const k = smooth((sec - 1.0) / 0.7);
            pos = lerp3(widePos, f1Pos, k); tgt = lerp3(wideTgt, f1Tgt, k);
          } else if (sec < 4.2) {
            const k = smooth((sec - 2.6) / 0.75);
            pos = lerp3(f1Pos, f2Pos, k); tgt = lerp3(f1Tgt, f2Tgt, k);
          } else {
            const k = smooth((sec - 4.2) / 0.8);
            pos = lerp3(f2Pos, f3Pos, k); tgt = lerp3(f2Tgt, f3Tgt, k);
          }
          // Subtle living drift
          const drift = Math.sin(sec * 0.6) * 0.08;
          controls.target.set(tgt[0], tgt[1], tgt[2]);
          camera.position.set(pos[0] + drift, pos[1], pos[2]);
        } else if (clip.mode === "finale") {
          // 0..6.0s: sweep brise-soleil tower (Scene 8); 6.0..8.2s: crane back into 1961 sky; 8.2..11.4s: serene hold (Scene 9)
          const baseDist = defaultCam.dist;
          let az, el, dist, ty;
          if (sec <= 6.0) {
            const u = smooth(sec / 6.0);
            az = lerp(-28, 18, u) * DEG;
            el = lerp(11, 18, u) * DEG;
            dist = baseDist * lerp(0.84, 0.76, u);
            ty = defaultCam.targetY * lerp(0.92, 1.06, u);
          } else {
            const u = smooth((sec - 6.0) / 2.2);
            const micro = Math.min(1, Math.max(0, (sec - 8.2) / 3.2)) * 0.012;
            az = (lerp(18, 28, u) + micro * 18) * DEG;
            el = lerp(18, 12, u) * DEG;
            dist = baseDist * lerp(0.76, 1.02, u);
            ty = defaultCam.targetY * lerp(1.06, 0.98, u);
          }
          controls.target.set(0, ty, 0);
          camera.position.set(
            Math.sin(az) * Math.cos(el) * dist,
            ty + Math.sin(el) * dist,
            Math.cos(az) * Math.cos(el) * dist
          );
        } else {
          const easeT = 0.25 * tNorm + 0.75 * smooth(tNorm);
          const az = lerp(clip.az0, clip.az1, easeT) * DEG;
          const el = lerp(clip.el0, clip.el1, easeT) * DEG;
          const dist = defaultCam.dist * lerp(clip.distMul0, clip.distMul1, easeT);
          const ty = defaultCam.targetY;
          controls.target.set(0, ty, 0);
          camera.position.set(
            Math.sin(az) * Math.cos(el) * dist,
            ty + Math.sin(el) * dist,
            Math.cos(az) * Math.cos(el) * dist
          );
        }

        controls.update();
        env.update(1 / 30, sec + 4.0);
        renderer.render(scene, camera);
      },
      { clip, tNorm, sec, width, height, isPortrait }
    );

    const file = path.join(dir, `f-${String(f).padStart(4, "0")}.jpg`);
    await page.screenshot({ path: file, type: "jpeg", quality: 93 });
  }

  await ctx.close();
  const outMp4 = path.join(outDir, `${clip.id}.mp4`);
  encodeClip(path.join(dir, "f-%04d.jpg"), outMp4);
  fs.rmSync(dir, { recursive: true, force: true });
  const sz = Math.round(fs.statSync(outMp4).size / 1024);
  console.log(`  ✓ [${formatLabel}] ${clip.id}.mp4 (${clip.frames}f, ${sz} KB)`);
}

async function runPool(tasks, concurrency) {
  let idx = 0;
  async function worker() {
    while (idx < tasks.length) {
      const cur = idx++;
      await tasks[cur]();
    }
  }
  await Promise.all(Array.from({ length: concurrency }, () => worker()));
}

const server = await startServer();
const browser = await chromium.launch({
  executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
  args: ["--use-gl=angle", "--use-angle=metal", "--enable-webgl", "--ignore-gpu-blocklist"],
});

try {
  const allTasks = [];
  for (const clip of CLIPS) {
    allTasks.push(() => captureOneClip(browser, "9x16", 1080, 1920, OUT_9x16, clip));
    allTasks.push(() => captureOneClip(browser, "16x9", 1920, 1080, OUT_16x9, clip));
  }
  console.log(`=== Capturing ${allTasks.length} HD WebGL clips across 4 parallel workers ===`);
  await runPool(allTasks, 4);
  console.log("All 30 WebGL clips encoded cleanly!");
} finally {
  await browser.close();
  server.close();
  fs.rmSync(TMP, { recursive: true, force: true });
}
