import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const entries = [
  ['estacion-montoya', 'Estación Montoya'],
  ['iglesia-san-nicolas', 'Iglesia de San Nicolás'],
  ['antigua-aduana', 'Antigua Aduana'],
  ['banco-dugand', 'Banco Dugand'],
  ['hotel-el-prado', 'Hotel El Prado'],
  ['estadio-romelio-martinez', 'Estadio Romelio Martínez'],
  ['cine-rex', 'Teatro Rex'],
  ['edificio-scadta', 'Edificio SCADTA'],
  ['intendencia-fluvial', 'Intendencia Fluvial'],
  ['teatro-colon', 'Teatro Colón'],
  ['edificio-garcia', 'Edificio García'],
  ['bellas-artes', 'Palacio de Bellas Artes'],
  ['caja-agraria', 'Caja Agraria'],
];

const ASSET_TAG = '20261204-pbr';
const renderer = new THREE.WebGLRenderer({
  canvas: document.querySelector('#canvas'),
  antialias: true,
  alpha: true,
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.04;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setScissorTest(true);

const pmrem = new THREE.PMREMGenerator(renderer);
const envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
pmrem.dispose();
const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

const loader = new GLTFLoader();
const views = [];
window.modelGallery = { loaded: [], errors: [] };

for (const [slug, name] of entries) {
  const card = document.createElement('article');
  card.innerHTML = `<a href="edificio-garcia.html?modelo=${slug}"><h2>${name}</h2><div class="view" role="img" aria-label="Modelo 3D de ${name}"></div><div class="caption">Cargando modelo…</div></a>`;
  document.querySelector('#models').append(card);
  const view = card.querySelector('.view');
  const caption = card.querySelector('.caption');

  const scene = new THREE.Scene();
  scene.environment = envTexture;
  scene.environmentIntensity = 0.46;
  scene.add(new THREE.HemisphereLight('#dfeaf5', '#9c9284', 1.35));

  const key = new THREE.DirectionalLight('#fff2da', 2.45);
  key.position.set(14, 22, 16);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, { near: 2, far: 70, left: -12, right: 12, top: 12, bottom: -12 });
  key.shadow.bias = -0.0003;
  key.shadow.normalBias = 0.04;
  key.shadow.radius = 2.5;
  scene.add(key);

  const rim = new THREE.DirectionalLight('#ffd0a3', 0.85);
  rim.position.set(-16, 12, -14);
  scene.add(rim);

  const shadowGround = new THREE.Mesh(
    new THREE.CircleGeometry(14, 48),
    new THREE.ShadowMaterial({ opacity: 0.22 })
  );
  shadowGround.rotation.x = -Math.PI / 2;
  shadowGround.receiveShadow = true;
  scene.add(shadowGround);

  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 300);
  views.push({ view, scene, camera });

  loader.load(
    `models/${slug}.glb?v=${ASSET_TAG}`,
    (g) => {
      const bounds = new THREE.Box3();
      g.scene.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = true;
          o.receiveShadow = true;
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) {
            if (!m) continue;
            for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap']) {
              if (m[k]) m[k].anisotropy = maxAniso;
            }
          }
          if (o.userData.role === 'building') bounds.expandByObject(o);
        }
      });
      const size = bounds.getSize(new THREE.Vector3());
      const center = bounds.getCenter(new THREE.Vector3());
      const scale = 11.2 / Math.max(size.x, size.y, size.z);
      g.scene.scale.setScalar(scale);
      g.scene.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale);
      scene.add(g.scene);
      const midY = size.y * scale * 0.44;
      camera.position.set(13.5, Math.max(7.2, midY + 5.2), 16.5);
      camera.lookAt(0, midY, 0);
      caption.textContent = 'Girar, acercar y descargar →';
      window.modelGallery.loaded.push(slug);
    },
    undefined,
    () => {
      caption.textContent = 'No se pudo cargar';
      window.modelGallery.errors.push(slug);
    }
  );
}

function render() {
  renderer.setSize(innerWidth, innerHeight, false);
  renderer.setScissorTest(false);
  renderer.setClearColor(0, 0);
  renderer.clear();
  renderer.setScissorTest(true);
  for (const v of views) {
    const r = v.view.getBoundingClientRect();
    if (r.bottom < 0 || r.top > innerHeight) continue;
    const bottom = innerHeight - r.bottom;
    renderer.setViewport(r.left, bottom, r.width, r.height);
    renderer.setScissor(r.left, bottom, r.width, r.height);
    v.camera.aspect = r.width / r.height;
    v.camera.updateProjectionMatrix();
    renderer.render(v.scene, v.camera);
  }
  requestAnimationFrame(render);
}
render();
