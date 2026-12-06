/* ============================================================
   Barranquilla · Arquitectura del tiempo — Catálogo de modelos 3D
   Un único WebGLRenderer con scissor-test, iluminación por época
   (environment.js) y carga preferente de copias web (Meshopt).
   ============================================================ */

import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { ERAS } from "./environment.js";

const ACTS = Object.freeze({
  rio: "Acto I · El río y el riel",
  estado: "Acto II · La puerta del Estado",
  deco: "Acto III · Vértigo déco",
  institucional: "Acto IV · La ciudad institucional",
});

const STOPS = Object.freeze([
  { slug: "estacion-montoya", name: "Estación Montoya", year: "1871", act: ACTS.rio },
  { slug: "iglesia-san-nicolas", name: "Iglesia de San Nicolás", year: "Finales del siglo XIX", act: ACTS.rio },
  { slug: "antigua-aduana", name: "Antigua Aduana", year: "1919 – 1921", act: ACTS.estado },
  { slug: "banco-dugand", name: "Edificio Banco Dugand", year: "1920 – 1922", act: ACTS.estado },
  { slug: "hotel-el-prado", name: "Hotel El Prado", year: "1930", act: ACTS.deco },
  { slug: "estadio-romelio-martinez", name: "Estadio Romelio Martínez", year: "1934", act: ACTS.deco },
  { slug: "cine-rex", name: "Teatro Rex", year: "1935", act: ACTS.deco },
  { slug: "edificio-scadta", name: "Edificio Scadta", year: "1935", act: ACTS.deco },
  { slug: "intendencia-fluvial", name: "Intendencia Fluvial", year: "1935", act: ACTS.deco },
  { slug: "teatro-colon", name: "Teatro Colón", year: "1937 – c. 1942", act: ACTS.deco },
  { slug: "edificio-garcia", name: "Edificio García", year: "c. 1939", act: ACTS.deco },
  { slug: "bellas-artes", name: "Palacio de Bellas Artes", year: "Mediados del siglo XX", act: ACTS.institucional },
  { slug: "caja-agraria", name: "Edificio de la Caja Agraria", year: "1961", act: ACTS.institucional },
]);

const MODEL_VERSIONS = Object.freeze({
  "antigua-aduana": "e8e2d487",
  "banco-dugand": "0c13e569",
  "bellas-artes": "43869936",
  "caja-agraria": "9c404dc5",
  "cine-rex": "2bb17018",
  "edificio-garcia": "d5a1a18c",
  "edificio-scadta": "7808151b",
  "estacion-montoya": "f1ee285c",
  "estadio-romelio-martinez": "c7663755",
  "hotel-el-prado": "3cec38da",
  "iglesia-san-nicolas": "f2830827",
  "intendencia-fluvial": "6d2d0e3b",
  "teatro-colon": "5b569ff3",
});

const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const DEG = Math.PI / 180;
const CARD_TARGET_SIZE = 5.4;

window.modelGallery = { loaded: [], errors: [] };

const container = document.querySelector("#models");
const canvas = document.querySelector("#canvas");

const ICO_CUBE = `<svg class="ico" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3 4.5 7.2v9.6L12 21l7.5-4.2V7.2L12 3Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M4.5 7.2 12 11.4l7.5-4.2M12 11.4V21" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`;
const ICO_ROUTE = `<svg class="ico" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M7 17 17 7M9.5 7H17v7.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

function dirFrom(azDeg, elDeg, radius) {
  const az = azDeg * DEG;
  const el = elDeg * DEG;
  return new THREE.Vector3(
    Math.sin(az) * Math.cos(el) * radius,
    Math.sin(el) * radius,
    Math.cos(az) * Math.cos(el) * radius
  );
}

function getBuildingBounds(obj) {
  const box = new THREE.Box3();
  obj.updateMatrixWorld(true);
  obj.traverse((node) => {
    if (node.isMesh && node.userData.role !== "context") {
      box.union(new THREE.Box3().setFromObject(node));
    }
  });
  return box.isEmpty() ? new THREE.Box3().setFromObject(obj) : box;
}

let renderer = null;
let envTexture = null;
let maxAniso = 4;

try {
  renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setScissorTest(true);

  const pmrem = new THREE.PMREMGenerator(renderer);
  envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
} catch (err) {
  console.warn("WebGL no disponible en el catálogo:", err);
  if (canvas) canvas.style.display = "none";
}

const views = [];

for (let i = 0; i < STOPS.length; i++) {
  const stop = STOPS[i];
  const num = String(i + 1).padStart(2, "0");
  const era = ERAS[stop.slug] || Object.values(ERAS)[0];

  const card = document.createElement("article");
  card.className = "model-card";
  card.innerHTML = `
    <div class="model-head">
      <div class="model-num-year">
        <span class="model-num">${num}</span>
        <span class="model-year">${stop.year}</span>
      </div>
      <span class="model-act">${stop.act}</span>
    </div>
    <a class="model-view-link" href="./edificio-garcia.html?modelo=${stop.slug}" aria-label="Inspeccionar modelo 3D de ${stop.name}">
      <div class="model-view" role="img" aria-label="Vista previa 3D de ${stop.name}">
        <span class="model-status" role="status">${renderer ? "Cargando modelo…" : "Vista 3D no disponible"}</span>
      </div>
    </a>
    <div class="model-body">
      <h2 class="model-title">
        <a href="./edificio-garcia.html?modelo=${stop.slug}">${stop.name}</a>
      </h2>
      <p class="model-mood">${era.mood}</p>
      <div class="model-actions">
        <a class="card-link card-link--primary" href="./edificio-garcia.html?modelo=${stop.slug}">${ICO_CUBE}<span>Inspeccionar 3D</span></a>
        <a class="card-link card-link--tour" href="./#parada=${stop.slug}">${ICO_ROUTE}<span>Ver en el recorrido</span></a>
      </div>
    </div>
  `;

  const view = card.querySelector(".model-view");
  const statusEl = card.querySelector(".model-status");
  view.style.setProperty("--sky-zenith", era.sky.zenith);
  view.style.setProperty("--sky-horizon", era.sky.horizon);
  view.style.setProperty("--sky-low", era.sky.low);
  view.style.setProperty("--era-accent", era.palette.accent);

  container.append(card);

  if (!renderer) {
    window.modelGallery.errors.push(stop.slug);
    continue;
  }

  const scene = new THREE.Scene();
  scene.environment = envTexture;
  scene.environmentIntensity = 0.48;

  const hemi = new THREE.HemisphereLight(
    era.light.hemi[0],
    era.light.hemi[1],
    era.light.hemi[2] * 1.15
  );
  scene.add(hemi);

  const key = new THREE.DirectionalLight(era.light.key[0], era.light.key[1]);
  key.position.copy(dirFrom(era.light.key[2], era.light.key[3], 15));
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, {
    near: 2,
    far: 45,
    left: -6.5,
    right: 6.5,
    top: 6.5,
    bottom: -6.5,
  });
  key.shadow.bias = -0.0003;
  key.shadow.normalBias = 0.03;
  key.shadow.radius = 2.4;
  scene.add(key);

  const rim = new THREE.DirectionalLight(era.light.rim[0], era.light.rim[1] * 0.9);
  rim.position.copy(dirFrom(era.sun.az, 28, 13));
  scene.add(rim);

  const fill = new THREE.DirectionalLight(era.light.fill[0], era.light.fill[1]);
  fill.position.set(-6, 4.5, 8);
  scene.add(fill);

  // Pedestal museográfico teñido por la época
  const plinth = new THREE.Mesh(
    new THREE.CircleGeometry(4.1, 48),
    new THREE.MeshStandardMaterial({
      color: era.ground,
      roughness: 0.9,
      metalness: 0.02,
    })
  );
  plinth.rotation.x = -Math.PI / 2;
  plinth.receiveShadow = true;
  scene.add(plinth);

  const ring = new THREE.Mesh(
    new THREE.RingGeometry(3.55, 3.64, 64),
    new THREE.MeshBasicMaterial({
      color: era.palette.accent,
      transparent: true,
      opacity: 0.42,
    })
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = 0.008;
  scene.add(ring);

  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
  camera.position.set(6.8, 4.6, 8.2);
  camera.lookAt(0, 1.3, 0);

  views.push({
    slug: stop.slug,
    view,
    statusEl,
    scene,
    camera,
    holder: null,
  });
}

async function initMeshopt() {
  try {
    const mod = await import("three/addons/libs/meshopt_decoder.module.js");
    await mod.MeshoptDecoder.ready;
    return mod.MeshoptDecoder;
  } catch (err) {
    console.warn("MeshoptDecoder no disponible, usando GLB canónicos:", err);
    return null;
  }
}

function modelUrls(slug, meshopt) {
  const v = MODEL_VERSIONS[slug];
  const qs = v ? `?v=${v}` : "";
  const web = `./models/web/${slug}.glb${qs}`;
  const canonical = `./models/${slug}.glb${qs}`;
  return meshopt ? [web, canonical] : [canonical];
}

async function loadAllModels() {
  if (!renderer) return;
  const meshopt = await initMeshopt();

  const makeLoader = () => {
    const loader = new GLTFLoader();
    if (meshopt) loader.setMeshoptDecoder(meshopt);
    return loader;
  };

  for (const v of views) {
    (async () => {
      let gltf = null;
      for (const url of modelUrls(v.slug, meshopt)) {
        try {
          gltf = await makeLoader().loadAsync(url);
          break;
        } catch {
          // Intentar siguiente URL (respaldo canónico)
        }
      }

      if (!gltf) {
        v.statusEl.textContent = "No se pudo cargar";
        v.statusEl.dataset.state = "error";
        window.modelGallery.errors.push(v.slug);
        return;
      }

      const root = gltf.scene;
      root.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = true;
          o.receiveShadow = true;
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) {
            if (!m) continue;
            for (const k of ["map", "normalMap", "roughnessMap", "metalnessMap", "aoMap"]) {
              if (m[k]) m[k].anisotropy = maxAniso;
            }
          }
        }
      });

      const bounds = getBuildingBounds(root);
      const size = bounds.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z) || 1;
      const scale = CARD_TARGET_SIZE / maxDim;
      root.scale.setScalar(scale);

      const scaledBounds = getBuildingBounds(root);
      const center = scaledBounds.getCenter(new THREE.Vector3());
      root.position.x -= center.x;
      root.position.z -= center.z;
      root.position.y -= scaledBounds.min.y;

      const holder = new THREE.Group();
      holder.add(root);
      v.scene.add(holder);
      v.holder = holder;

      const scaledSize = scaledBounds.getSize(new THREE.Vector3());
      const midY = Math.max(0.75, scaledSize.y * 0.44);
      v.camera.position.set(6.8, Math.max(3.8, midY + 2.7), 8.2);
      v.camera.lookAt(0, midY, 0);

      v.statusEl.hidden = true;
      window.modelGallery.loaded.push(v.slug);
    })();
  }
}

let lastW = 0;
let lastH = 0;
let lastTime = performance.now();

function render(now) {
  if (!renderer) return;
  requestAnimationFrame(render);
  if (document.hidden) {
    lastTime = now;
    return;
  }

  const dt = Math.min((now - lastTime) / 1000, 0.1);
  lastTime = now;

  const w = window.innerWidth;
  const h = window.innerHeight;
  if (w !== lastW || h !== lastH) {
    renderer.setSize(w, h, false);
    lastW = w;
    lastH = h;
  }

  renderer.setScissorTest(false);
  renderer.setClearColor(0x000000, 0);
  renderer.clear();
  renderer.setScissorTest(true);

  for (const v of views) {
    if (!REDUCED && v.holder) {
      v.holder.rotation.y += dt * 0.16;
    }
    const r = v.view.getBoundingClientRect();
    if (r.bottom < 0 || r.top > h || r.width < 2 || r.height < 2) continue;

    const bottom = h - r.bottom;
    renderer.setViewport(r.left, bottom, r.width, r.height);
    renderer.setScissor(r.left, bottom, r.width, r.height);
    const aspect = r.width / r.height;
    if (Math.abs(v.camera.aspect - aspect) > 0.002) {
      v.camera.aspect = aspect;
      v.camera.updateProjectionMatrix();
    }
    renderer.render(v.scene, v.camera);
  }
}

loadAllModels();
if (renderer) requestAnimationFrame(render);
