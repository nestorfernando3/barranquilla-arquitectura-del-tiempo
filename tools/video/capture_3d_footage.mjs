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
const TMP = "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/raw_frames_v2";
const AUDIT_DIR = "/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/v2_footage_audit";
const PORT = 4179;
const BASE = `http://127.0.0.1:${PORT}/recorrido-narrativo`;

fs.mkdirSync(OUT_9x16, { recursive: true });
fs.mkdirSync(OUT_16x9, { recursive: true });
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.rmSync(AUDIT_DIR, { recursive: true, force: true });
fs.mkdirSync(AUDIT_DIR, { recursive: true });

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

/* 14 calibrated zero-pedestal 3D takes (OPUS_VISUAL_V2_FINAL.md) covering all 13 buildings */
const TAKES = [
  {
    id: "t01-montoya",
    slug: "estacion-montoya",
    kind: "dual", // 1080x1920 + 1920x1080
    frames: 180,  // 6.0s
    el0: 3.5, el1: 5.5,
    distMul0: 0.56, distMul1: 0.51,
    az0: -14, az1: 12,
    fov: 35,
    tyMul0: 1.15, tyMul1: 1.22,
    offX16: -0.15, offY9: 0.13, offY16: -0.08,
  },
  {
    id: "t02-san-nicolas",
    slug: "iglesia-san-nicolas",
    kind: "dual",
    frames: 180,  // 6.0s
    el0: 3.5, el1: 11.5,
    distMul9_0: 0.72, distMul9_1: 0.68,
    distMul16_0: 0.88, distMul16_1: 0.84,
    az0: 14, az1: -8,
    fov: 36,
    tyMul0: 1.04, tyMul1: 1.16,
    offX16: -0.15, offY9: 0.13, offY16: -0.02,
  },
  {
    id: "t03-aduana",
    slug: "antigua-aduana",
    kind: "plate", // 1440x1200 shared catalogue window master
    frames: 225,   // 7.5s
    el0: 4.0, el1: 4.8,
    distMul0: 0.62, distMul1: 0.56,
    az0: -5, az1: 5,
    fov: 34,
    tyMul0: 1.12, tyMul1: 1.16,
    offX: 0, offY: -0.03,
  },
  {
    id: "t04-dugand",
    slug: "banco-dugand",
    kind: "plate", // 1440x1200 raking Corinthian colonnade
    frames: 225,   // 7.5s
    el0: 4.5, el1: 5.5,
    distMul0: 0.52, distMul1: 0.48,
    az0: 58, az1: 42,
    fov: 31,
    tyMul0: 1.16, tyMul1: 1.20,
    offX: 0, offY: -0.06,
  },
  {
    id: "t05-el-prado",
    slug: "hotel-el-prado",
    kind: "dual", // 40 -> 32 deg plunge onto courtyard pool
    frames: 210,  // 7.0s
    el0: 39.0, el1: 32.0,
    distMul9_0: 0.62, distMul9_1: 0.57,
    distMul16_0: 0.58, distMul16_1: 0.53,
    az0: -32, az1: -14,
    fov: 28,
    tyMul0: 0.88, tyMul1: 0.92,
    offX16: 0.15, offY9: 0.14, offY16: 0.0,
  },
  {
    id: "t06-romelio",
    slug: "estadio-romelio-martinez",
    kind: "dual",
    frames: 180,  // 6.0s
    el0: 3.5, el1: 7.0,
    distMul0: 0.60, distMul1: 0.54,
    az0: 22, az1: 34,
    fov: 35,
    tyMul0: 1.18, tyMul1: 1.24,
    offX9: 0.11, offX16: 0.15, offY9: 0.13, offY16: -0.08,
  },
  {
    id: "t07-scadta",
    slug: "edificio-scadta",
    kind: "triptych", // 720x1280 vertical Art Deco panel 1
    frames: 375,      // 12.5s
    el0: 5.0, el1: 9.0,
    distMul0: 0.52, distMul1: 0.48,
    az0: 36, az1: 50,
    fov: 31,
    tyMul0: 1.14, tyMul1: 1.22,
    offX: 0, offY: 0.02,
  },
  {
    id: "t08-intendencia",
    slug: "intendencia-fluvial",
    kind: "triptych", // 720x1280 vertical Art Deco panel 2
    frames: 255,      // 8.5s
    el0: 4.5, el1: 5.5,
    distMul0: 0.54, distMul1: 0.49,
    az0: 54, az1: 40,
    fov: 31,
    tyMul0: 1.16, tyMul1: 1.20,
    offX: 0, offY: 0.02,
  },
  {
    id: "t09-colon",
    slug: "teatro-colon",
    kind: "triptych", // 720x1280 vertical Art Deco panel 3
    frames: 150,      // 5.0s
    el0: 3.5, el1: 8.5,
    distMul0: 0.54, distMul1: 0.49,
    az0: -28, az1: -14,
    fov: 32,
    tyMul0: 1.12, tyMul1: 1.24,
    offX: 0, offY: 0.02,
  },
  {
    id: "t10-rex",
    slug: "cine-rex",
    kind: "dual",
    frames: 180,  // 6.0s
    el0: 5.0, el1: 6.2,
    distMul0: 0.52, distMul1: 0.48,
    az0: 28, az1: 42,
    fov: 32,
    tyMul0: 1.16, tyMul1: 1.22,
    offX9: 0.10, offX16: 0.14, offY9: 0.14, offY16: -0.07,
  },
  {
    id: "t11-garcia",
    slug: "edificio-garcia",
    kind: "dual",
    frames: 180,  // 6.0s
    el0: 3.5, el1: 8.0,
    distMul0: 0.52, distMul1: 0.47,
    az0: 32, az1: 44,
    fov: 34,
    tyMul0: 1.12, tyMul1: 1.28,
    offX16: 0.14, offY9: 0.14, offY16: -0.07,
  },
  {
    id: "t12-bellas-artes",
    slug: "bellas-artes",
    kind: "plate", // 1440x1200 elevation window
    frames: 210,   // 7.0s
    el0: 4.5, el1: 7.5,
    distMul0: 0.58, distMul1: 0.52,
    az0: -5, az1: 8,
    fov: 34,
    tyMul0: 1.18, tyMul1: 1.24,
    offX: 0, offY: -0.05,
  },
  {
    id: "t13-caja-louvers",
    slug: "caja-agraria",
    kind: "plate", // 1440x1200 raking concrete brise-soleil louvers
    frames: 150,   // 5.0s
    el0: 4.5, el1: 5.5,
    distMul0: 0.50, distMul1: 0.47,
    az0: 68, az1: 56,
    fov: 30,
    tyMul0: 1.25, tyMul1: 1.32,
    offX: 0, offY: -0.07,
  },
  {
    id: "t14-caja-front",
    slug: "caja-agraria",
    kind: "plate", // 1440x1200 full modernist louvered facade + sky crown
    frames: 150,   // 5.0s
    el0: 5.0, el1: 8.5,
    distMul0: 0.72, distMul1: 0.64,
    az0: 106, az1: 92,
    fov: 35,
    tyMul0: 1.08, tyMul1: 1.18,
    offX: 0, offY: -0.04,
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

async function captureJob(browser, job) {
  const { take, label, width, height, outTargets } = job;
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const dir = path.join(TMP, `${label}-${take.id}`);
  fs.mkdirSync(dir, { recursive: true });

  await page.goto(`${BASE}/edificio-garcia.html?modelo=${take.slug}`, { waitUntil: "networkidle" });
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
    content: `body > :not(#inspector-stage) { display: none !important; opacity: 0 !important; }`,
  });

  await page.evaluate(({ fov, hideGround }) => {
    const { camera, renderer, controls, scene } = window.__inspector;
    renderer.setAnimationLoop(null);
    controls.autoRotate = false;
    controls.enableDamping = false;
    scene.fog = null;
    // Eliminate turntable rings, dark mist skirt, horizon fog bar, and coplanar glass/pool Z-fighting
    scene.traverse((o) => {
      if (!o.isMesh) return;
      if ((o.geometry && o.geometry.type === "RingGeometry") || o.name === "entorno-bruma-suelo") {
        o.visible = false;
        return;
      }
      if (o.geometry && o.geometry.type === "CircleGeometry") {
        if (hideGround) {
          o.visible = false;
        } else {
          o.scale.setScalar(12);
          if (o.material) o.material.fog = false;
        }
        return;
      }
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) {
        if (!m) continue;
        const id = `${o.name || ""} ${m.name || ""}`;
        if (/vitral|vidrio|cristal|ventana/.test(id)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -4;
          m.polygonOffsetUnits = -4;
          m.needsUpdate = true;
        } else if (/agua_piscina/.test(id)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -3;
          m.polygonOffsetUnits = -3;
          m.needsUpdate = true;
        } else if (/azulejo_piscina/.test(id)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -1.5;
          m.polygonOffsetUnits = -1.5;
          m.needsUpdate = true;
        }
      }
    });
    camera.near = 0.25;
    camera.far = 90;
    camera.fov = fov;
    camera.updateProjectionMatrix();
  }, { fov: take.fov, hideGround: take.el0 < 20 });

  const isPortraitDual = label === "9x16";
  for (let f = 0; f < take.frames; f++) {
    const tNorm = take.frames > 1 ? f / (take.frames - 1) : 0;
    const sec = f / 30;

    await page.evaluate(
      ({ take, tNorm, sec, width, height, isPortraitDual }) => {
        const { camera, controls, defaultCam, env, renderer, scene } = window.__inspector;
        const DEG = Math.PI / 180;
        const smooth = (x) => {
          const c = Math.max(0, Math.min(1, x));
          return c * c * (3 - 2 * c);
        };
        const lerp = (a, b, k) => a + (b - a) * k;
        const easeT = 0.25 * tNorm + 0.75 * smooth(tNorm);

        let offXFrac = 0;
        let offYFrac = 0;
        if (take.kind === "dual") {
          offXFrac = isPortraitDual ? (take.offX9 || 0) : take.offX16;
          offYFrac = isPortraitDual ? take.offY9 : take.offY16;
        } else {
          offXFrac = take.offX || 0;
          offYFrac = take.offY || 0;
        }
        camera.setViewOffset(
          width,
          height,
          Math.round(offXFrac * width),
          Math.round(offYFrac * height),
          width,
          height
        );

        const dm0 = isPortraitDual && take.distMul9_0 ? take.distMul9_0 : (!isPortraitDual && take.distMul16_0 ? take.distMul16_0 : take.distMul0);
        const dm1 = isPortraitDual && take.distMul9_1 ? take.distMul9_1 : (!isPortraitDual && take.distMul16_1 ? take.distMul16_1 : take.distMul1);

        const az = lerp(take.az0, take.az1, easeT) * DEG;
        const el = lerp(take.el0, take.el1, easeT) * DEG;
        const dist = defaultCam.dist * lerp(dm0, dm1, easeT);
        const ty = defaultCam.targetY * lerp(take.tyMul0, take.tyMul1, easeT);

        controls.target.set(0, ty, 0);
        camera.position.set(
          Math.sin(az) * Math.cos(el) * dist,
          ty + Math.sin(el) * dist,
          Math.cos(az) * Math.cos(el) * dist
        );

        controls.update();
        env.update(1 / 30, sec + 4.0);
        // Keep sky dome horizon level and smooth so no dark low-depression band cuts across palms/sky
        const sky = scene.getObjectByName("entorno-cielo");
        if (sky && sky.material && sky.material.uniforms && sky.material.uniforms.uHorizonN) {
          sky.material.uniforms.uHorizonN.value.set(0, 1, 0);
        }
        renderer.render(scene, camera);
      },
      { take, tNorm, sec, width, height, isPortraitDual }
    );

    const file = path.join(dir, `f-${String(f).padStart(4, "0")}.jpg`);
    await page.screenshot({ path: file, type: "jpeg", quality: 93 });
    if (f === 0) fs.copyFileSync(file, path.join(AUDIT_DIR, `${take.id}-${label}-start.jpg`));
    if (f === take.frames - 1) fs.copyFileSync(file, path.join(AUDIT_DIR, `${take.id}-${label}-end.jpg`));
  }

  await ctx.close();
  const primaryOut = outTargets[0];
  encodeClip(path.join(dir, "f-%04d.jpg"), primaryOut);
  for (let i = 1; i < outTargets.length; i++) {
    fs.copyFileSync(primaryOut, outTargets[i]);
  }
  fs.rmSync(dir, { recursive: true, force: true });
  const sz = Math.round(fs.statSync(primaryOut).size / 1024);
  console.log(`  ✓ [${label}] ${take.id}.mp4 (${take.frames}f, ${sz} KB) -> ${outTargets.length} target(s)`);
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
  const jobs = [];
  for (const take of TAKES) {
    if (take.kind === "dual") {
      jobs.push({
        take,
        label: "9x16",
        width: 1080,
        height: 1920,
        outTargets: [path.join(OUT_9x16, `${take.id}.mp4`)],
      });
      jobs.push({
        take,
        label: "16x9",
        width: 1920,
        height: 1080,
        outTargets: [path.join(OUT_16x9, `${take.id}.mp4`)],
      });
    } else if (take.kind === "plate") {
      jobs.push({
        take,
        label: "plate",
        width: 1440,
        height: 1200,
        outTargets: [path.join(OUT_9x16, `${take.id}.mp4`), path.join(OUT_16x9, `${take.id}.mp4`)],
      });
    } else if (take.kind === "triptych") {
      jobs.push({
        take,
        label: "trip",
        width: 720,
        height: 1280,
        outTargets: [path.join(OUT_9x16, `${take.id}.mp4`), path.join(OUT_16x9, `${take.id}.mp4`)],
      });
    }
  }

  console.log(`=== Capturing ${jobs.length} V2 pedestal-free WebGL takes across 6 parallel Metal workers ===`);
  await runPool(jobs.map((j) => () => captureJob(browser, j)), 6);

  spawnSync("python3", ["-c", `
import glob, os
from PIL import Image, ImageDraw
files = sorted(glob.glob("${AUDIT_DIR}/*.jpg"))
cols = 5
tw, th = 380, 260
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * th), (15, 22, 34))
draw = ImageDraw.Draw(sheet)
for idx, f in enumerate(files):
    r, c = divmod(idx, cols)
    im = Image.open(f)
    im.thumbnail((tw - 14, th - 32))
    x = c * tw + (tw - im.width) // 2
    y = r * th + 26 + (th - 32 - im.height) // 2
    sheet.paste(im, (x, y))
    draw.text((c * tw + 10, r * th + 6), os.path.basename(f).replace(".jpg",""), fill=(242, 233, 216))
sheet.save("${AUDIT_DIR}/v2_footage_contact_sheet.jpg", quality=90)
print("Audit sheet ready:", len(files), "frames")
`], { stdio: "inherit" });

  console.log("All V2 WebGL clips encoded and verified!");
} finally {
  await browser.close();
  server.close();
  fs.rmSync(TMP, { recursive: true, force: true });
}
