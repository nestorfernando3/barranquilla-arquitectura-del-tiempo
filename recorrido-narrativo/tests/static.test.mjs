import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const js = readFileSync(new URL("../main.js", import.meta.url), "utf8");
const css = readFileSync(new URL("../styles.css", import.meta.url), "utf8");

function functionSource(name, source = js) {
  const start = source.indexOf(`function ${name}(`);
  assert.notEqual(start, -1, `missing function ${name}`);
  const open = source.indexOf("{", source.indexOf(")", start));
  let depth = 0;
  for (let i = open; i < source.length; i++) {
    if (source[i] === "{") depth++;
    if (source[i] === "}") depth--;
    if (depth === 0) return source.slice(start, i + 1);
  }
  assert.fail(`unterminated function ${name}`);
}

function objectBodyAfter(marker, source) {
  const start = source.indexOf(marker);
  assert.notEqual(start, -1, `missing ${marker}`);
  const open = source.indexOf("{", start);
  let depth = 0;
  for (let i = open; i < source.length; i++) {
    if (source[i] === "{") depth++;
    if (source[i] === "}") depth--;
    if (depth === 0) return source.slice(open + 1, i);
  }
  assert.fail(`unterminated object after ${marker}`);
}

function assertDebugBoundIsSerialized(source, objectBody, field) {
  const explicitSerialization = new RegExp(
    `(?:^|,)\\s*${field}\\s*:\\s*serializeBounds\\(`
  ).test(objectBody);
  const serializedVariable = new RegExp(
    `const\\s+${field}\\s*=\\s*serializeBounds\\([^;]+\\);`
  ).test(source);
  const serializedShorthand = new RegExp(
    `(?:^|,)\\s*${field}\\s*,`
  ).test(objectBody) && serializedVariable;

  assert.ok(
    explicitSerialization || serializedShorthand,
    `${field} must be assigned from serializeBounds(...) inside the debug contract`
  );
}

test("mobile control owns its initial accessible state", () => {
  assert.match(
    html,
    /<button\b(?=[^>]*\bid="btn-mobile-mode")(?=[^>]*\baria-pressed="false")[^>]*>Ver modelo<\/button>/
  );
});

test("setMobileMode synchronizes mode, pressed state, and both labels", () => {
  const source = functionSource("setMobileMode");
  assert.match(
    source,
    /document\.body\.dataset\.mobileMode\s*=\s*modelMode\s*\?\s*"model"\s*:\s*"story";/
  );
  assert.match(
    source,
    /\$\("btn-mobile-mode"\)\.setAttribute\("aria-pressed",\s*String\(modelMode\)\);/
  );
  assert.match(
    source,
    /\$\("btn-mobile-mode"\)\.textContent\s*=\s*modelMode\s*\?\s*"Leer historia"\s*:\s*"Ver modelo";/
  );
});

test("mobile model mode leaves at least 55vh unobstructed", () => {
  const modelPanelRule = css.match(
    /body\[data-mobile-mode="model"\]\s+#panel\s*\{(?<declarations>[^}]*)\}/
  );
  assert.ok(modelPanelRule, "missing model-mode panel rule");
  const height = modelPanelRule.groups.declarations.match(
    /max-height:\s*calc\((?<occupied>\d+(?:\.\d+)?)vh\s*-\s*5\.6rem\)/
  );
  assert.ok(height, "model panel must reserve viewport space above the lower UI");
  assert.ok(100 - Number(height.groups.occupied) >= 55);

  assert.match(
    css,
    /body\[data-mobile-mode="model"\]\s+#panel \.body,\s*body\[data-mobile-mode="model"\]\s+#panel \.chips,\s*body\[data-mobile-mode="model"\]\s+#panel \.hint\s*\{\s*display:\s*none;/
  );
});

test("loader element owns polite live-status semantics", () => {
  assert.match(
    html,
    /<span\b(?=[^>]*\bid="loader")(?=[^>]*\brole="status")(?=[^>]*\baria-live="polite")[^>]*>Cargando modelo…<\/span>/
  );
});

test("model failure exposes the exact available narrative state", () => {
  const source = functionSource("showModel");
  assert.match(
    source,
    /catch \(err\)\s*\{[\s\S]*loaderChip\.textContent\s*=\s*"Modelo no disponible";[\s\S]*loaderChip\.hidden\s*=\s*false;[\s\S]*return;/
  );
});

test("intro gates and restores the lower interface", () => {
  assert.match(
    js,
    /const ui\s*=\s*\$\("ui"\);[\s\S]*?ui\.inert\s*=\s*true;\s*\$\("btn-start"\)\.focus\(\);/
  );
  assert.match(
    js,
    /\$\("btn-start"\)\.addEventListener\("click",\s*\(\)\s*=>\s*\{\s*intro\.classList\.add\("gone"\);\s*ui\.inert\s*=\s*false;\s*go\(0\);\s*\}\);/
  );
});

test("legacy recorrido route opens the narrative experience", () => {
  assert.match(
    js,
    /const legacyRoute\s*=\s*location\.hash\s*===\s*"#\/recorrido";/
  );
  assert.match(
    js,
    /if \(legacyRoute \|\| startIndex > 0\)[\s\S]*go\(legacyRoute \? 0 : startIndex\);/
  );
});

test("debug hook serializes stable building and full bounds", () => {
  const source = functionSource("showModel");
  const debugBody = objectBodyAfter("window.__recorridoDebug", source);
  assert.match(
    source,
    /const serializeBounds\s*=\s*\(box\)\s*=>\s*\(\{\s*min:\s*box\.min\.toArray\(\)\.map\([\s\S]*?\),\s*max:\s*box\.max\.toArray\(\)\.map\([\s\S]*?\),\s*\}\);/
  );
  assert.match(
    debugBody,
    /^\s*slug,\s*meshes,\s*(?:buildingBounds(?:\s*:\s*[^,]+)?),\s*(?:fullBounds(?:\s*:\s*[^,]+)?),\s*mobileMode:[\s\S]*?opacity:[\s\S]*?camDist:/
  );
  assertDebugBoundIsSerialized(source, debugBody, "buildingBounds");
  assertDebugBoundIsSerialized(source, debugBody, "fullBounds");
});

test("resetView flushes OrbitControls before restoring deterministic behavior", () => {
  const source = functionSource("resetView");
  const disableAuto = source.indexOf("controls.autoRotate = false;");
  const disableDamping = source.indexOf("controls.enableDamping = false;");
  const firstUpdate = source.indexOf("controls.update();");
  const vector = source.indexOf("new THREE.Vector3(5.4, 3.4, 7)");
  const target = source.indexOf("controls.target.set(0, camGoal.targetY, 0);");
  const cameraPose = source.indexOf("camera.position.copy(controls.target).add(offset);");
  const secondUpdate = source.indexOf("controls.update();", firstUpdate + 1);
  const restoreDamping = source.indexOf("controls.enableDamping = !REDUCED;");
  const restoreAuto = source.indexOf("controls.autoRotate = !REDUCED;");

  assert.match(source, /clearTimeout\(resumeTimer\);/);
  assert.match(
    source,
    /new THREE\.Vector3\(5\.4, 3\.4, 7\)\s*\.normalize\(\)\s*\.multiplyScalar\(camGoal\.dist\)/
  );
  assert.ok(disableAuto >= 0 && disableDamping >= 0);
  assert.ok(disableAuto < firstUpdate && disableDamping < firstUpdate);
  assert.ok(firstUpdate < vector && vector < target && target < cameraPose);
  assert.ok(cameraPose < secondUpdate);
  assert.ok(secondUpdate < restoreDamping && secondUpdate < restoreAuto);
  assert.equal(source.indexOf("controls.update();", secondUpdate + 1), -1);
});

/* ---------- Entrega web: modelos comprimidos, dependencias locales ---------- */

import { createHash } from "node:crypto";
import { existsSync, readdirSync } from "node:fs";

const stopSlugs = [...js.matchAll(/^\s{4}slug:\s*"([^"]+)"/gm)].map((m) => m[1]);
const versionsBody = objectBodyAfter("const MODEL_VERSIONS = Object.freeze(", js);

test("every stop has a canonical and a web model", () => {
  assert.equal(stopSlugs.length, 13);
  for (const slug of stopSlugs) {
    assert.ok(existsSync(new URL(`../models/${slug}.glb`, import.meta.url)), `models/${slug}.glb`);
    assert.ok(existsSync(new URL(`../models/web/${slug}.glb`, import.meta.url)), `models/web/${slug}.glb`);
  }
});

test("MODEL_VERSIONS matches the content hash of each web model", () => {
  const webFiles = readdirSync(new URL("../models/web/", import.meta.url)).filter((f) => f.endsWith(".glb"));
  assert.equal(webFiles.length, stopSlugs.length);
  for (const file of webFiles) {
    const slug = file.replace(/\.glb$/, "");
    const hash = createHash("sha256")
      .update(readFileSync(new URL(`../models/web/${file}`, import.meta.url)))
      .digest("hex")
      .slice(0, 8);
    assert.match(versionsBody, new RegExp(`"${slug}":\\s*"${hash}"`), `${slug} debe versionarse como ${hash}`);
  }
});

test("model loading prefers the web copy and falls back to the canonical GLB", () => {
  const source = functionSource("modelUrls");
  assert.match(source, /`\.\/models\/web\/\$\{slug\}\.glb/);
  assert.match(source, /`\.\/models\/\$\{slug\}\.glb/);
  assert.match(source, /MeshoptDecoderLib \? \[web, canonical\] : \[canonical\]/);
});

test("the page loads no third-party scripts, styles or fonts", () => {
  for (const page of ["index.html", "modelos.html", "edificio-garcia.html"]) {
    const source = readFileSync(new URL(`../${page}`, import.meta.url), "utf8");
    assert.doesNotMatch(source, /<(script|link)\b[^>]*(src|href)="https?:\/\//, page);
    assert.doesNotMatch(source, /"three[^"]*":\s*"https?:/, page);
  }
  assert.doesNotMatch(css, /url\(["']?https?:/);
  for (const file of [
    "vendor/three/build/three.module.min.js",
    "vendor/three/examples/jsm/loaders/GLTFLoader.js",
    "vendor/three/examples/jsm/libs/meshopt_decoder.module.js",
    "vendor/fonts/piazzolla-latin-opsz-normal.woff2",
    "vendor/fonts/piazzolla-latin-opsz-italic.woff2",
    "vendor/fonts/jost-latin-wght-normal.woff2",
  ]) {
    assert.ok(existsSync(new URL(`../${file}`, import.meta.url)), file);
  }
});

test("share card is declared and shipped", () => {
  assert.match(html, /<meta property="og:image" content="https:\/\/[^"]+\/og\.jpg">/);
  assert.match(html, /<meta name="twitter:card" content="summary_large_image">/);
  assert.ok(existsSync(new URL("../og.jpg", import.meta.url)));
});

test("timeline names each stop on hover/focus and marks act changes", () => {
  const source = functionSource("buildTimeline");
  assert.match(source, /tl-tip/);
  assert.match(source, /act-start/);
  assert.match(css, /\.tl-dot:focus-visible \.tl-tip/);
});

test("mobile story mode keeps the model as a dimmed background", () => {
  assert.match(css, /body\[data-mobile-mode="story"\] #stage\s*\{\s*opacity:\s*0\.\d+;/);
});

/* ---------- Banda sonora de época ---------- */

const music = readFileSync(new URL("../music.js", import.meta.url), "utf8");

test("every stop has a period track with a main and a backup YouTube ID", async () => {
  const { SOUNDTRACK } = await import("../soundtrack.js");
  assert.deepEqual(Object.keys(SOUNDTRACK), stopSlugs);
  for (const [slug, t] of Object.entries(SOUNDTRACK)) {
    assert.match(t.videoId, /^[\w-]{11}$/, `${slug} videoId`);
    assert.match(t.backupId, /^[\w-]{11}$/, `${slug} backupId`);
    assert.notEqual(t.videoId, t.backupId, `${slug} backup must differ`);
    for (const field of ["title", "artist", "year", "note"]) assert.ok(t[field], `${slug}.${field}`);
    assert.ok(t.note.length <= 160, `${slug} note ≤ 160`);
  }
});

test("the YouTube API is requested lazily from script, never from the HTML", () => {
  assert.doesNotMatch(html, /youtube\.com\/iframe_api/);
  assert.match(music, /youtube\.com\/iframe_api/);
  assert.match(music, /youtube-nocookie\.com/);
  assert.match(music, /requestIdleCallback/);
});

test("music only sounds after a visitor gesture and can always be silenced", () => {
  assert.match(js, /\$\("btn-start"\)\.addEventListener\("click",\s*unlockMusic\)/);
  assert.match(music, /if \(!enabled \|\| !unlocked \|\| document\.hidden\)/);
  assert.match(html, /id="btn-sound"[^>]*aria-pressed/);
  assert.match(js, /e\.key === "m" \|\| e\.key === "M"/);
});

test("panel has no eyebrow above the heading and icons are drawn, not glyphs", () => {
  assert.doesNotMatch(html, /stop-meta-top|intro-kicker/);
  assert.doesNotMatch(html, /[◆▶❚]/);
  assert.doesNotMatch(js, /play-icon/);
});

test("rapid navigation interrupts the panel transition without dropping clicks", () => {
  const source = functionSource("go");
  assert.doesNotMatch(source, /if\s*\(\s*transitioning/);
  assert.match(source, /clearTimeout\(swapTimer\)/);
});

test("radio screen provides an accessible trigger for song notes on touch and keyboard", () => {
  assert.match(html, /id="btn-radio-info"[^>]*aria-expanded="false"[^>]*aria-controls="radio-notes"/);
  assert.match(music, /setEnabled\(on\)/);
  assert.match(music, /const needsStart = !enabled \|\| !unlocked \|\| state === "idle" \|\| state === "blocked"/);
});

/* ---------- Regresiones de auditoría (interacción, modales y resiliencia) ---------- */

test("Space shortcut does not hijack focused interactive controls", () => {
  assert.match(
    js,
    /else if \(e\.key === " "\)\s*\{\s*if \(e\.target && e\.target\.closest\("button, a, input, select, textarea, \[role='button'\], \[role='tab'\]"\)\) return;/
  );
});

test("ArrowRight dismisses intro cleanly instead of navigating behind it", () => {
  assert.match(
    js,
    /if \(!intro\.classList\.contains\("gone"\)\)\s*\{\s*if \(e\.key === "ArrowRight"\)\s*\{\s*e\.preventDefault\(\);\s*dismissIntroToTour\(\);/
  );
});

test("endcard is truly modal with dismiss controls and dual inert isolation", () => {
  assert.match(html, /id="endcard"[^>]*role="dialog"[^>]*aria-modal="true"/);
  assert.match(html, /id="btn-end-close"/);
  assert.match(html, /id="btn-end-explore"/);
  assert.match(html, /<header class="top" id="top-bar">/);
  const syncFn = functionSource("syncModalInert");
  assert.match(syncFn, /topBar\.inert = blocked;/);
  assert.match(syncFn, /ui\.inert = blocked;/);
});

test("timeline implements WAI-ARIA tabs with roving tabindex and panel wiring", () => {
  assert.match(html, /<section id="panel"[^>]*role="tabpanel"[^>]*aria-labelledby="stop-name"/);
  const buildFn = functionSource("buildTimeline");
  assert.match(buildFn, /setAttribute\("aria-controls",\s*"panel"\)/);
  assert.match(buildFn, /setAttribute\("tabindex",\s*i === 0 \? "0" : "-1"\)/);
  assert.match(buildFn, /"Home"/);
  assert.match(buildFn, /"End"/);
  const syncFn = functionSource("syncTimeline");
  assert.match(syncFn, /setAttribute\("tabindex",/);
});

test("model load failure renders recovery fallback with Retry and stops pulsing", () => {
  assert.match(html, /id="stage-fallback"/);
  assert.match(html, /id="btn-retry-model"/);
  assert.match(css, /\.loader\[data-state="error"\]\s*\{[^}]*animation:\s*none;/);
  const showFn = functionSource("showModel");
  assert.match(showFn, /loaderChip\.dataset\.state = "error";/);
  assert.match(showFn, /showStageFallback\(/);
});

test("YouTube API failure keeps the dial readable and radio notes stay inert while closed", () => {
  assert.doesNotMatch(music, /el\.root\.hidden = true/);
  assert.match(music, /notes\.inert = !open;/);
  assert.match(js, /notes:\s*\$\("radio-notes"\)/);
});

test("about modal close button avoids static autofocus inside closed dialog", () => {
  assert.doesNotMatch(html, /id="btn-about-close"[^>]*autofocus/);
  const openFn = functionSource("openAbout");
  assert.match(openFn, /dlg\.showModal\(\);[\s\S]*\$\("btn-about-close"\)\.focus\(\);/);
});

/* ---------- Enfoques 3D, mapa esquemático, marca y páginas secundarias ---------- */

test("highlights.js covers all 13 stops with geo coordinates and 2 camera focuses each", async () => {
  const { STOPS_GEO, FOCUSES } = await import("../highlights.js");
  assert.deepEqual(Object.keys(STOPS_GEO), stopSlugs);
  assert.deepEqual(Object.keys(FOCUSES), stopSlugs);
  for (const slug of stopSlugs) {
    const g = STOPS_GEO[slug];
    assert.equal(typeof g.lat, "number", `${slug}.lat`);
    assert.equal(typeof g.lon, "number", `${slug}.lon`);
    assert.equal(typeof g.x, "number", `${slug}.x`);
    assert.equal(typeof g.y, "number", `${slug}.y`);
    assert.ok(g.x > 0 && g.x < 560, `${slug}.x inside 560x360 viewBox (got ${g.x})`);
    assert.ok(g.y > 0 && g.y < 360, `${slug}.y inside 560x360 viewBox (got ${g.y})`);
    assert.ok(g.zone && typeof g.zone === "string", `${slug}.zone`);

    const list = FOCUSES[slug];
    assert.equal(list.length, 2, `${slug} must define 2 architectural focuses`);
    for (const f of list) {
      assert.ok(f.id && f.label && f.note, `${slug} focus metadata`);
      assert.equal(f.pos.length, 3, `${slug}.${f.id}.pos`);
      assert.equal(f.target.length, 3, `${slug}.${f.id}.target`);
      assert.ok(f.pos.every((n) => typeof n === "number" && Number.isFinite(n)), `${slug}.${f.id}.pos finite`);
      assert.ok(f.target.every((n) => typeof n === "number" && Number.isFinite(n)), `${slug}.${f.id}.target finite`);
      assert.ok(f.pos[1] >= 0.45, `${slug}.${f.id}.pos[1] above pedestal`);
    }
  }
});

test("index.html declares architectural focuses, Barranquilla mini-map, gesture hint, and Grupo Sentidos attribution", () => {
  assert.match(html, /id="focus-wrap"/);
  assert.match(html, /id="stop-focuses"/);
  assert.match(html, /id="focus-note"/);
  assert.match(html, /id="btn-map"[^>]*aria-controls="city-map"/);
  assert.match(html, /id="city-map"/);
  assert.match(html, /id="city-map-svg"/);
  assert.match(html, /id="model-gesture-hint"/);
  assert.match(html, /href="https:\/\/revistasentidos\.com\/proyectos"/);
  assert.match(html, /src="\.\/assets\/logo-grupo-sentidos\.svg"/);
});

test("Grupo Sentidos emblem SVG is shipped, lightweight, and pure vector", () => {
  const svgUrl = new URL("../assets/logo-grupo-sentidos.svg", import.meta.url);
  assert.ok(existsSync(svgUrl), "assets/logo-grupo-sentidos.svg must exist");
  const svgBytes = readFileSync(svgUrl);
  assert.ok(svgBytes.byteLength < 3072, `logo-grupo-sentidos.svg must be < 3072 bytes (got ${svgBytes.byteLength})`);
  const svgText = svgBytes.toString("utf8");
  assert.doesNotMatch(svgText, /data:image/i);
  assert.doesNotMatch(svgText, /<text\b/i);
});

test("secondary pages use gallery.css, Grupo Sentidos emblem, and load no third-party assets", () => {
  for (const page of ["modelos.html", "edificio-garcia.html"]) {
    const source = readFileSync(new URL(`../${page}`, import.meta.url), "utf8");
    assert.doesNotMatch(source, /<(script|link)\b[^>]*(src|href)="https?:\/\//, page);
    assert.doesNotMatch(source, /url\(["']?https?:/, page);
    assert.match(source, /href="\.\/gallery\.css\b/, `${page} must reference gallery.css`);
    assert.match(source, /logo-grupo-sentidos\.svg/, `${page} must reference logo-grupo-sentidos.svg`);
  }
});

test("real Barranquilla cartographic map is self-hosted, lightweight, and projected to 560x360", () => {
  const mapUrl = new URL("../assets/barranquilla-map.webp", import.meta.url);
  assert.ok(existsSync(mapUrl), "assets/barranquilla-map.webp must exist");
  const mapBytes = readFileSync(mapUrl);
  assert.ok(
    mapBytes.byteLength > 5000 && mapBytes.byteLength < 200 * 1024,
    `barranquilla-map.webp must be > 5 KB and < 200 KB (got ${mapBytes.byteLength} bytes)`
  );
  assert.match(html, /id="city-map-svg"[^>]*viewBox="0 0 560 360"/);
  assert.match(html, /<image[^>]*href="\.\/assets\/barranquilla-map\.webp(?:\?[^"]*)?"/);
  assert.doesNotMatch(html, /class="map-cano"|class="map-water"/);
});

test("focus-note uses sober editorial rule instead of border-left accent stripe", () => {
  const focusNoteRules = [...css.matchAll(/\.focus-note\s*\{([^}]*)\}/g)];
  assert.ok(focusNoteRules.length > 0, "expected .focus-note rule in styles.css");
  for (const match of focusNoteRules) {
    assert.doesNotMatch(match[1], /border-left\s*:/i, ".focus-note must not use border-left accent stripe");
  }
});
