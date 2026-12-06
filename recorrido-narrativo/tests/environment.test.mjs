// Pruebas estáticas del entorno de época (sin WebGL): datos, paleta y contrato.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { ERAS, paletteFor, createEnvironment } from "../environment.js";

const mainJs = readFileSync(new URL("../main.js", import.meta.url), "utf8");
const envJs = readFileSync(new URL("../environment.js", import.meta.url), "utf8");

const SLUGS = [
  "estacion-montoya", "iglesia-san-nicolas", "antigua-aduana", "banco-dugand",
  "hotel-el-prado", "estadio-romelio-martinez", "cine-rex", "edificio-scadta",
  "intendencia-fluvial", "teatro-colon", "edificio-garcia", "bellas-artes", "caja-agraria",
];
const HEX = /^#[0-9a-f]{6}$/i;

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

function* strings(obj, path = "") {
  for (const [k, v] of Object.entries(obj)) {
    if (typeof v === "string") yield [`${path}${k}`, v];
    else if (v && typeof v === "object") yield* strings(v, `${path}${k}.`);
  }
}

test("las 13 paradas tienen época, en el orden del recorrido", () => {
  assert.deepEqual(Object.keys(ERAS), SLUGS);
  const mainSlugs = [...mainJs.matchAll(/^\s*slug:\s*"([^"]+)"/gm)].map((m) => m[1]);
  assert.deepEqual(mainSlugs, SLUGS, "los slugs de main.js deben coincidir");
});

test("todos los colores son hex sRGB válidos", () => {
  for (const [slug, era] of Object.entries(ERAS)) {
    for (const [path, value] of strings(era)) {
      if (path === "mood") continue;
      assert.match(value, HEX, `${slug}.${path} = ${value}`);
    }
  }
});

test("paleta: accent y terra con contraste ≥ 4,5:1 sobre #0e1319", () => {
  for (const slug of SLUGS) {
    const p = paletteFor(slug);
    assert.deepEqual(Object.keys(p).sort(), ["accent", "terra"]);
    for (const [k, v] of Object.entries(p)) {
      assert.match(v, HEX);
      const ratio = contrast(v, "#0e1319");
      assert.ok(ratio >= 4.5, `${slug} --${k} ${v}: ${ratio.toFixed(2)}:1`);
    }
  }
  assert.equal(paletteFor("no-existe"), null);
});

test("paleta: tonos distintos entre épocas y sin neón", () => {
  const terras = new Set(SLUGS.map((s) => paletteFor(s).terra));
  assert.equal(terras.size, SLUGS.length, "cada época tiene su propio --terra");
  for (const slug of SLUGS) {
    for (const v of Object.values(paletteFor(slug))) {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(v.slice(i, i + 2), 16));
      const max = Math.max(r, g, b), min = Math.min(r, g, b);
      assert.ok((max - min) / max < 0.75, `${slug} ${v} demasiado saturado`);
    }
  }
});

test("el cielo y la niebla quedan en un registro nocturno-crepuscular", () => {
  for (const [slug, era] of Object.entries(ERAS)) {
    assert.ok(luminance(era.sky.low) < 0.03, `${slug} niebla demasiado clara`);
    assert.ok(luminance(era.sky.horizon) < 0.15, `${slug} horizonte demasiado claro`);
    assert.ok(era.light.exposure >= 0.95 && era.light.exposure <= 1.1, `${slug} exposición`);
    assert.ok(era.light.key[3] >= 36 && era.light.key[3] <= 62, `${slug} elevación de la luz principal (sombras)`);
    const d = era.particles;
    assert.ok(d.density >= 0 && d.density <= 1 && d.height > 0 && d.height <= 1, `${slug} partículas`);
  }
});

test("contrato: sin importar three, con dispose y diagnóstico", () => {
  assert.doesNotMatch(envJs, /^\s*import\b/m, "environment.js no debe importar módulos");
  assert.equal(typeof createEnvironment, "function");
  assert.match(envJs, /window\.__envDebug\s*=/);
  assert.doesNotMatch(envJs, /fog\.(near|far)\s*=/, "no debe tocar fog.near/far");
  assert.match(envJs, /function dispose\(/);
  const count = envJs.match(/COUNT = small \? (\d+) : (\d+)/);
  assert.ok(count && Math.max(+count[1], +count[2]) <= 1200, "≤ 1200 partículas");
  for (const fn of ["createEnvironment", "applyEra", "applyPalette", "env.update"]) {
    assert.ok(mainJs.includes(fn), `main.js integra ${fn}`);
  }
});

test("comportamiento: fundido interrumpible, instantáneo y dispose (three vendorizado, sin WebGL)", async () => {
  const THREE = await import(new URL("../vendor/three/build/three.module.min.js", import.meta.url));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x10151c);
  scene.fog = new THREE.Fog(0x10151c, 11, 26);
  const hemi = new THREE.HemisphereLight(0xcbe0f2, 0x352b24, 0.72);
  const key = new THREE.DirectionalLight(0xfff1dc, 2.85);
  key.position.set(5.5, 8.2, 4.8);
  const rim = new THREE.DirectionalLight(0xffb574, 1.35);
  const fill = new THREE.DirectionalLight(0x88acd4, 0.58);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(18, 8), new THREE.MeshStandardMaterial());
  const rings = [0x4b5868, 0x8a6d43, 0x273240].map(
    (c) => new THREE.Mesh(new THREE.RingGeometry(1, 2, 8), new THREE.MeshBasicMaterial({ color: c }))
  );
  scene.add(hemi, key, rim, fill, ground, ...rings);
  const renderer = { toneMappingExposure: 1.04, getPixelRatio: () => 1 };
  const camera = new THREE.PerspectiveCamera();
  const before = scene.children.length;

  const env = createEnvironment({ THREE, scene, renderer, camera, lights: { hemi, key, rim, fill }, ground, rings, reduced: false });
  assert.equal(scene.children.length, before + 3, "añade cielo, bruma del suelo y partículas");
  const hex = (c) => "#" + c.getHexString();

  env.setStop("cine-rex", { instant: true });
  assert.equal(hex(scene.fog.color), ERAS["cine-rex"].sky.low);
  assert.equal(renderer.toneMappingExposure, ERAS["cine-rex"].light.exposure);
  assert.equal(scene.fog.near, 11, "fog.near intacto");

  env.setStop("caja-agraria");
  env.update(0.3, 0.3);
  const mid = hex(scene.fog.color);
  assert.notEqual(mid, ERAS["cine-rex"].sky.low);
  assert.notEqual(mid, ERAS["caja-agraria"].sky.low);
  env.setStop("hotel-el-prado"); // interrupción a mitad del fundido
  for (let i = 0; i < 40; i++) env.update(0.1, 1 + i * 0.1);
  assert.equal(hex(scene.fog.color), ERAS["hotel-el-prado"].sky.low);
  assert.equal(hex(key.color), ERAS["hotel-el-prado"].light.key[0]);
  assert.ok(Math.abs(key.position.length() - 11) < 1e-6, "la luz principal conserva su distancia");

  env.dispose();
  assert.equal(scene.children.length, before, "dispose retira sus objetos");
  assert.equal(hex(scene.fog.color), "#10151c");
  assert.equal(renderer.toneMappingExposure, 1.04);
  assert.equal(hex(rings[1].material.color), "#8a6d43");
});
