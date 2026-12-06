import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const mainJs = readFileSync(new URL("../main.js", import.meta.url), "utf8");
const highlightsJs = readFileSync(new URL("../highlights.js", import.meta.url), "utf8");

const stopSlugs = [...mainJs.matchAll(/^\s{4}slug:\s*"([^"]+)"/gm)].map((m) => m[1]);

function functionSource(name, source = mainJs) {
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

function stripJsComments(source) {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^\s*\/\/.*$/gm, "");
}

function dist(a, b) {
  return Math.hypot(b[0] - a[0], b[1] - a[1]);
}

function polylineLength(leg) {
  let total = 0;
  for (let i = 1; i < leg.length; i++) {
    total += dist(leg[i - 1], leg[i]);
  }
  return total;
}

test("MAP_ROUTE_LEGS is exported, deeply frozen, and contains 12 valid legs inside 560x360", async () => {
  const { MAP_ROUTE_LEGS } = await import("../highlights.js");
  assert.ok(Array.isArray(MAP_ROUTE_LEGS), "MAP_ROUTE_LEGS must be an array");
  assert.ok(Object.isFrozen(MAP_ROUTE_LEGS), "MAP_ROUTE_LEGS must be frozen");
  assert.equal(MAP_ROUTE_LEGS.length, 12, "MAP_ROUTE_LEGS must have 12 legs for 13 stops");

  MAP_ROUTE_LEGS.forEach((leg, k) => {
    assert.ok(Array.isArray(leg), `leg ${k} must be an array`);
    assert.ok(Object.isFrozen(leg), `leg ${k} must be frozen`);
    assert.ok(leg.length >= 2, `leg ${k} must have at least 2 vertices`);

    leg.forEach((pt, idx) => {
      assert.ok(Array.isArray(pt) && pt.length === 2, `leg ${k}[${idx}] must be [x, y]`);
      assert.ok(Object.isFrozen(pt), `leg ${k}[${idx}] must be frozen`);
      const [x, y] = pt;
      assert.equal(typeof x, "number", `leg ${k}[${idx}].x must be a number`);
      assert.equal(typeof y, "number", `leg ${k}[${idx}].y must be a number`);
      assert.ok(Number.isFinite(x) && Number.isFinite(y), `leg ${k}[${idx}] must be finite`);
      assert.ok(x > 0 && x < 560, `leg ${k}[${idx}].x (${x}) must be inside (0, 560)`);
      assert.ok(y > 0 && y < 360, `leg ${k}[${idx}].y (${y}) must be inside (0, 360)`);
    });
  });
});

test("every leg anchors exact STOPS_GEO endpoints in STOPS order and deduplicates adjacent vertices", async () => {
  assert.equal(stopSlugs.length, 13, "expected 13 stop slugs in main.js");
  const { STOPS_GEO, MAP_ROUTE_LEGS } = await import("../highlights.js");
  assert.ok(Array.isArray(MAP_ROUTE_LEGS) && MAP_ROUTE_LEGS.length === 12, "MAP_ROUTE_LEGS must have 12 legs");

  for (let k = 0; k < 12; k++) {
    const leg = MAP_ROUTE_LEGS[k];
    const fromSlug = stopSlugs[k];
    const toSlug = stopSlugs[k + 1];
    const fromGeo = STOPS_GEO[fromSlug];
    const toGeo = STOPS_GEO[toSlug];
    assert.ok(fromGeo && toGeo, `missing STOPS_GEO for ${fromSlug} -> ${toSlug}`);

    assert.deepEqual(
      leg[0],
      [fromGeo.x, fromGeo.y],
      `leg ${k} start must match STOPS_GEO["${fromSlug}"]`
    );
    assert.deepEqual(
      leg[leg.length - 1],
      [toGeo.x, toGeo.y],
      `leg ${k} end must match STOPS_GEO["${toSlug}"]`
    );

    for (let i = 1; i < leg.length; i++) {
      const segLen = dist(leg[i - 1], leg[i]);
      assert.ok(segLen > 0, `leg ${k} has zero-length duplicate consecutive vertex at index ${i}`);
    }

    if (leg.length >= 3) {
      assert.ok(
        dist(leg[0], leg[1]) >= 0.5,
        `leg ${k} first intermediate vertex must be >= 0.5 px from anchored start`
      );
      assert.ok(
        dist(leg[leg.length - 2], leg[leg.length - 1]) >= 0.5,
        `leg ${k} last intermediate vertex must be >= 0.5 px from anchored end`
      );
    }
  }
});

test("street-routed legs show genuine turns and exceed straight-chord distances", async () => {
  const { MAP_ROUTE_LEGS } = await import("../highlights.js");
  assert.ok(Array.isArray(MAP_ROUTE_LEGS) && MAP_ROUTE_LEGS.length === 12, "MAP_ROUTE_LEGS must have 12 legs");

  let turningLegs = 0;
  let totalPolyline = 0;
  let totalStraight = 0;

  for (let k = 0; k < 12; k++) {
    const leg = MAP_ROUTE_LEGS[k];
    const poly = polylineLength(leg);
    const straight = dist(leg[0], leg[leg.length - 1]);
    assert.ok(straight > 0, `leg ${k} endpoints must be distinct`);
    assert.ok(poly >= straight - 1e-6, `leg ${k} polyline cannot be shorter than straight distance`);

    if (leg.length >= 3 && poly > 1.01 * straight) {
      turningLegs++;
    }
    totalPolyline += poly;
    totalStraight += straight;
  }

  assert.ok(
    turningLegs >= 10,
    `expected at least 10 of 12 turning street legs (length >= 3 and poly > 1.01 * straight), got ${turningLegs}`
  );
  assert.ok(
    totalPolyline > 1.05 * totalStraight,
    `aggregate 12-leg polyline (${totalPolyline.toFixed(2)}) must exceed 1.05 * straight chord (${(1.05 * totalStraight).toFixed(2)})`
  );
});

test("main.js imports MAP_ROUTE_LEGS and uses it for #map-trail-all and #map-trail-done without straight-line fallback", async () => {
  assert.match(
    mainJs,
    /import\s*\{[^}]*\bMAP_ROUTE_LEGS\b[^}]*\}\s*from\s*["']\.\/highlights\.js(?:\?[^"']*)?["']/,
    "main.js must import MAP_ROUTE_LEGS from ./highlights.js"
  );

  const buildCityMapSrc = functionSource("buildCityMap");
  const syncCityMapSrc = functionSource("syncCityMap");

  assert.match(buildCityMapSrc, /trailAll\.setAttribute\("points",\s*[^)]+\)/);
  assert.match(syncCityMapSrc, /trailDone\.setAttribute\("points",\s*[^)]+\)/);

  assert.doesNotMatch(
    buildCityMapSrc,
    /allPts\.push\s*\(\s*`\$\{geo\.x\},\$\{geo\.y\}`\s*\)/,
    "buildCityMap must not construct straight-line allPts from STOPS_GEO"
  );
  assert.doesNotMatch(
    syncCityMapSrc,
    /donePts\.push\s*\(\s*`\$\{geo\.x\},\$\{geo\.y\}`\s*\)/,
    "syncCityMap must not construct straight-line donePts from STOPS_GEO"
  );

  if (mainJs.includes("function buildRoutePoints(")) {
    const helperSrc = functionSource("buildRoutePoints");
    assert.match(helperSrc, /\bMAP_ROUTE_LEGS\b/, "buildRoutePoints must read MAP_ROUTE_LEGS");
    assert.match(buildCityMapSrc, /buildRoutePoints\s*\(/, "buildCityMap must use buildRoutePoints");
    assert.match(syncCityMapSrc, /buildRoutePoints\s*\(/, "syncCityMap must use buildRoutePoints");

    const { MAP_ROUTE_LEGS } = await import("../highlights.js");
    const buildRoutePoints = new Function("MAP_ROUTE_LEGS", `${helperSrc}; return buildRoutePoints;`)(MAP_ROUTE_LEGS);
    assert.equal(buildRoutePoints(0), "", "0 completed legs should produce empty trail");
    const oneLegPts = buildRoutePoints(1).trim().split(/\s+/);
    assert.equal(oneLegPts.length, MAP_ROUTE_LEGS[0].length, "1 leg should emit MAP_ROUTE_LEGS[0] vertices");
    const allLegPts = buildRoutePoints(12).trim().split(/\s+/);
    const expectedAllCount = MAP_ROUTE_LEGS.reduce((sum, leg, idx) => sum + leg.length - (idx > 0 ? 1 : 0), 0);
    assert.equal(allLegPts.length, expectedAllCount, "12 legs should deduplicate shared stop junctions");
  } else {
    assert.match(buildCityMapSrc, /\bMAP_ROUTE_LEGS\b/, "buildCityMap must use MAP_ROUTE_LEGS");
    assert.match(syncCityMapSrc, /\bMAP_ROUTE_LEGS\b/, "syncCityMap must use MAP_ROUTE_LEGS");
  }

  assert.match(html, /<polyline\b[^>]*\bid="map-trail-all"[^>]*>/);
  assert.match(html, /<polyline\b[^>]*\bid="map-trail-done"[^>]*>/);
});

test("route changes introduce zero external runtime URLs or network requests", () => {
  const highlightsCode = stripJsComments(highlightsJs);
  const mainCode = stripJsComments(mainJs);

  const externalUrls = (code) =>
    (code.match(/https?:\/\/[^\s"'`<>)]+/gi) || []).filter(
      (u) => u !== "http://www.w3.org/2000/svg"
    );

  assert.deepEqual(externalUrls(highlightsCode), [], "highlights.js must contain no runtime HTTP/HTTPS URLs");
  assert.doesNotMatch(highlightsCode, /\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b/, "highlights.js must make no network calls");

  assert.deepEqual(externalUrls(mainCode), [], "main.js must contain no runtime HTTP/HTTPS URLs");
  assert.doesNotMatch(mainCode, /\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b/, "main.js must make no external network calls");

  assert.doesNotMatch(html, /<(script|link|img|image|iframe|source)\b[^>]*(src|href)="https?:\/\//i, "index.html must load no external runtime resources");
  assert.doesNotMatch(html, /\b(fetch|XMLHttpRequest)\s*\(\s*["']https?:\/\//i, "index.html must make no inline external requests");
});
