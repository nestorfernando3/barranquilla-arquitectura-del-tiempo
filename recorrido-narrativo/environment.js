/* ============================================================
   Entorno de época
   Cada parada tiene su propia atmósfera: cielo, hora del día, temperatura
   de la luz, niebla, tinte del pedestal, partículas y paleta de interfaz.
   Al cambiar de parada todo se funde con una curva exponencial (≈1,9 s),
   interrumpible; con `instant` (o movimiento reducido) el cambio es inmediato.

   Contrato (main.js):
     ERAS                 datos por parada (colores en hex sRGB)
     paletteFor(slug)  -> { accent, terra } para las variables CSS de :root
     createEnvironment({ THREE, scene, renderer, camera, lights, ground, rings, reduced })
                       -> { setStop(slug, { instant }), update(dt, elapsed), dispose() }

   No importa three: THREE llega inyectado para que la paleta funcione sin WebGL.
   ============================================================ */

/* ------------------------------------------------------------
   DATOS DE ÉPOCA
   sky.zenith/horizon: degradado; sky.low: bruma bajo el horizonte (= color de niebla).
   sun: resplandor en el cielo (az en grados desde +z hacia +x; el sobre el horizonte
        visual). El contraluz (rim) sale de ese mismo azimut.
   horizon: siluetas lejanas — agua, ciudad, palmas, ventanas encendidas y perfiles
            de época (steps: retranqueos déco, spires: campanarios, stacks: chimeneas).
   light: luces existentes de main.js [color, intensidad, (azimut, elevación)].
   particles: un único sistema de puntos; height = fracción de 6 m de altura.
   palette: --accent y --terra (contraste ≥ 4,5:1 sobre #0e1319).
   ------------------------------------------------------------ */

export const ERAS = Object.freeze({
  "estacion-montoya": {
    mood: "Alba de albúmina sobre el Magdalena, bruma de carbón",
    sky: { zenith: "#1e2029", horizon: "#74533a", low: "#2a231e", stars: 0 },
    sun: { color: "#ffb877", az: 222, el: -1, strength: 0.48, size: 7, disc: 0 },
    horizon: { water: 0.75, city: 0.22, palms: 0.18, windows: 0, windowColor: "#ffc27a", steps: 0, spires: 0.15, stacks: 0.8 },
    light: {
      exposure: 1.02,
      hemi: ["#d9c3a4", "#3a2a1f", 0.64],
      key: ["#ffe2bd", 2.7, 66, 40],
      rim: ["#ffae6a", 1.45],
      fill: ["#8e9fb5", 0.46],
    },
    ground: "#f1dcc6",
    particles: { color: "#cdb59a", density: 0.6, size: 18, opacity: 0.035, twinkle: 0, turbulence: 0.45, height: 0.8, drift: [0.22, 0.1, 0.06] },
    palette: { accent: "#d8a868", terra: "#c98256" },
  },
  "iglesia-san-nicolas": {
    mood: "Crepúsculo violeta de barrio, calor de vela y campanario",
    sky: { zenith: "#16142a", horizon: "#5a3b5d", low: "#231b27", stars: 0.45 },
    sun: { color: "#ff9a6a", az: 236, el: -3, strength: 0.45, size: 6, disc: 0 },
    horizon: { water: 0, city: 0.45, palms: 0.32, windows: 0.4, windowColor: "#ffbf73", steps: 0, spires: 1, stacks: 0 },
    light: {
      exposure: 1.02,
      hemi: ["#b9a6d0", "#3a2826", 0.62],
      key: ["#ffdcb6", 2.65, 54, 44],
      rim: ["#ff9a68", 1.55],
      fill: ["#8a86c8", 0.56],
    },
    ground: "#e6d4dc",
    particles: { color: "#ffc77a", density: 0.4, size: 1.5, opacity: 0.55, twinkle: 0.9, turbulence: 0.55, height: 0.55, drift: [0.03, 0.02, 0.02] },
    palette: { accent: "#e2ab70", terra: "#c98aa8" },
  },
  "antigua-aduana": {
    mood: "Mañana plateada sobre el agua, luz de peltre",
    sky: { zenith: "#1c2632", horizon: "#545f6b", low: "#222a32", stars: 0 },
    sun: { color: "#e6edf2", az: 205, el: 7, strength: 0.34, size: 4, disc: 0 },
    horizon: { water: 1, city: 0.18, palms: 0.1, windows: 0, windowColor: "#ffd9a0", steps: 0, spires: 0.2, stacks: 0.45 },
    light: {
      exposure: 1.03,
      hemi: ["#cfdbe6", "#2f2e2c", 0.78],
      key: ["#f6f3ec", 2.65, 38, 46],
      rim: ["#dfe7ee", 1.2],
      fill: ["#97b0c8", 0.6],
    },
    ground: "#dfe4ea",
    particles: { color: "#c9d6e0", density: 0.85, size: 26, opacity: 0.028, twinkle: 0, turbulence: 0.5, height: 0.32, drift: [0.24, 0, 0.08] },
    palette: { accent: "#cdb98f", terra: "#a3b4c2" },
  },
  "banco-dugand": {
    mood: "Mediodía de piedra: sombras nítidas, luz contenida",
    sky: { zenith: "#1a2a3b", horizon: "#56636f", low: "#232a31", stars: 0 },
    sun: { color: "#fff4e0", az: 212, el: 26, strength: 0.26, size: 3, disc: 0 },
    horizon: { water: 0, city: 0.6, palms: 0.14, windows: 0, windowColor: "#ffd9a0", steps: 0.3, spires: 0.2, stacks: 0 },
    light: {
      exposure: 1.04,
      hemi: ["#d6e4f2", "#3a3026", 0.76],
      key: ["#fff6ea", 3.05, 44, 60],
      rim: ["#ffe4bf", 1.1],
      fill: ["#8fb0d0", 0.52],
    },
    ground: "#ece6dc",
    particles: { color: "#fff0d2", density: 0.45, size: 0.9, opacity: 0.38, twinkle: 0.15, turbulence: 0.3, height: 0.7, drift: [0.03, 0.015, 0.02] },
    palette: { accent: "#dcb35c", terra: "#cf8a5c" },
  },
  "hotel-el-prado": {
    mood: "Hora dorada de jardín: palmas y reflejos turquesa",
    sky: { zenith: "#1a2532", horizon: "#86593a", low: "#1f2724", stars: 0 },
    sun: { color: "#ffb54d", az: 226, el: 1, strength: 0.6, size: 7, disc: 0.3 },
    horizon: { water: 0.32, city: 0.08, palms: 1, windows: 0, windowColor: "#ffc27a", steps: 0.2, spires: 0, stacks: 0 },
    light: {
      exposure: 1.04,
      hemi: ["#bfe3da", "#3b3423", 0.66],
      key: ["#ffe2b0", 2.9, 62, 40],
      rim: ["#ffa64a", 1.7],
      fill: ["#5fb8b0", 0.6],
    },
    ground: "#e2ead8",
    particles: { color: "#ffd27a", density: 0.55, size: 1.3, opacity: 0.42, twinkle: 0.55, turbulence: 0.5, height: 0.6, drift: [0.06, 0.03, 0.03] },
    palette: { accent: "#e3b04b", terra: "#6cbcab" },
  },
  "estadio-romelio-martinez": {
    mood: "Tarde larga de estadio: reflectores tibios, polvo de fiesta",
    sky: { zenith: "#1c1f2c", horizon: "#784b34", low: "#2a221e", stars: 0 },
    sun: { color: "#ff9c55", az: 244, el: 2, strength: 0.55, size: 6, disc: 0 },
    horizon: { water: 0, city: 0.35, palms: 0.35, windows: 0.15, windowColor: "#ffd08a", steps: 0.3, spires: 0, stacks: 0.35 },
    light: {
      exposure: 1.04,
      hemi: ["#e0cdb4", "#3c2c22", 0.68],
      key: ["#ffe6c2", 2.9, 56, 45],
      rim: ["#ffb067", 1.6],
      fill: ["#9aa9c8", 0.5],
    },
    ground: "#efdcc8",
    particles: { color: "#e8c38f", density: 0.85, size: 1.6, opacity: 0.24, twinkle: 0.1, turbulence: 0.55, height: 0.55, drift: [0.15, 0.08, 0.1] },
    palette: { accent: "#e8a948", terra: "#d97a4e" },
  },
  "cine-rex": {
    mood: "Noche de estreno: marquesina roja y ámbar bajo cielo azul hondo",
    sky: { zenith: "#0b1024", horizon: "#2e2340", low: "#161420", stars: 0.75 },
    sun: { color: "#ff6a3d", az: 214, el: -4, strength: 0.5, size: 4, disc: 0 },
    horizon: { water: 0, city: 0.7, palms: 0.2, windows: 0.85, windowColor: "#ffb067", steps: 0.8, spires: 0, stacks: 0 },
    light: {
      exposure: 1.0,
      hemi: ["#7f93c9", "#3a2620", 0.56],
      key: ["#ffd9b0", 2.6, 50, 42],
      rim: ["#ff8a5c", 1.4],
      fill: ["#6f86d6", 0.62],
    },
    ground: "#c3c3dc",
    particles: { color: "#ff9a5a", density: 0.32, size: 2.1, opacity: 0.36, twinkle: 0.85, turbulence: 0.35, height: 0.6, drift: [0.02, 0.03, 0.01] },
    palette: { accent: "#f0a35e", terra: "#e0675c" },
  },
  "edificio-scadta": {
    mood: "Cielo alto y despejado: azul de aviación, contraluz frío y limpio",
    sky: { zenith: "#142a45", horizon: "#4a6c8b", low: "#1c2733", stars: 0 },
    sun: { color: "#f2f6ff", az: 202, el: 14, strength: 0.34, size: 4, disc: 0 },
    horizon: { water: 0, city: 0.28, palms: 0.22, windows: 0, windowColor: "#ffd9a0", steps: 0.5, spires: 0, stacks: 0.2 },
    light: {
      exposure: 1.04,
      hemi: ["#cfe6ff", "#2e3036", 0.78],
      key: ["#f4f7ff", 3.0, 40, 56],
      rim: ["#cfe2ff", 1.5],
      fill: ["#9cc0ea", 0.6],
    },
    ground: "#dce6f0",
    particles: { color: "#dceaff", density: 0.3, size: 0.9, opacity: 0.3, twinkle: 0, turbulence: 0.2, height: 0.9, drift: [0.9, 0.02, 0.2] },
    palette: { accent: "#d7b26a", terra: "#7fb0d6" },
  },
  "intendencia-fluvial": {
    mood: "Bruma de río: humedad verdeazul, luz suave y difusa",
    sky: { zenith: "#17262b", horizon: "#405957", low: "#1d2a2a", stars: 0 },
    sun: { color: "#d8efe6", az: 208, el: 8, strength: 0.25, size: 3, disc: 0 },
    horizon: { water: 1, city: 0.14, palms: 0.26, windows: 0, windowColor: "#ffd9a0", steps: 0.3, spires: 0, stacks: 0.5 },
    light: {
      exposure: 1.03,
      hemi: ["#c4e0da", "#2c302a", 0.86],
      key: ["#eef6f2", 2.45, 46, 50],
      rim: ["#cfe8e0", 1.15],
      fill: ["#86b8b0", 0.62],
    },
    ground: "#d6e6e0",
    particles: { color: "#b8d8d0", density: 0.95, size: 28, opacity: 0.032, twinkle: 0, turbulence: 0.6, height: 0.3, drift: [0.2, 0, 0.08] },
    palette: { accent: "#cdb57c", terra: "#79b5a6" },
  },
  "teatro-colon": {
    mood: "Noche de gala: oro cálido de sala contra cielo índigo",
    sky: { zenith: "#0f1430", horizon: "#3a2c4a", low: "#1a1722", stars: 0.5 },
    sun: { color: "#ffb24a", az: 220, el: -3, strength: 0.5, size: 5, disc: 0 },
    horizon: { water: 0, city: 0.55, palms: 0.25, windows: 0.9, windowColor: "#ffc46e", steps: 0.5, spires: 0.3, stacks: 0 },
    light: {
      exposure: 1.02,
      hemi: ["#8c9ad8", "#3d2c1f", 0.6],
      key: ["#ffdcab", 2.75, 52, 44],
      rim: ["#ffb04d", 1.6],
      fill: ["#6a7fd0", 0.62],
    },
    ground: "#d8cfd8",
    particles: { color: "#ffd480", density: 0.5, size: 1.1, opacity: 0.5, twinkle: 1, turbulence: 0.25, height: 0.85, drift: [0.01, -0.12, 0.01] },
    palette: { accent: "#e6b45a", terra: "#d98a7e" },
  },
  "edificio-garcia": {
    mood: "Vértigo de atardecer en el Paseo Bolívar: magenta y ámbar",
    sky: { zenith: "#1a1530", horizon: "#843d50", low: "#2a1b23", stars: 0.1 },
    sun: { color: "#ff8a4a", az: 230, el: 0, strength: 0.72, size: 7, disc: 0.5 },
    horizon: { water: 0, city: 0.8, palms: 0.4, windows: 0.2, windowColor: "#ffb067", steps: 1, spires: 0, stacks: 0 },
    light: {
      exposure: 1.03,
      hemi: ["#e0b8c8", "#3a2424", 0.66],
      key: ["#ffd8b8", 2.85, 58, 42],
      rim: ["#ff7a5c", 1.8],
      fill: ["#8a86c8", 0.55],
    },
    ground: "#ecd6da",
    particles: { color: "#ffb27a", density: 0.5, size: 1.4, opacity: 0.22, twinkle: 0.2, turbulence: 0.35, height: 0.75, drift: [0.05, 0.25, 0.03] },
    palette: { accent: "#eba25a", terra: "#de7f97" },
  },
  "bellas-artes": {
    mood: "Tarde tropical amable: ocre y teja",
    sky: { zenith: "#1d2430", horizon: "#765839", low: "#2a231c", stars: 0 },
    sun: { color: "#ffd08a", az: 210, el: 8, strength: 0.45, size: 6, disc: 0 },
    horizon: { water: 0, city: 0.45, palms: 0.6, windows: 0, windowColor: "#ffc27a", steps: 0.3, spires: 0.3, stacks: 0 },
    light: {
      exposure: 1.04,
      hemi: ["#d8d0b8", "#3d2e22", 0.72],
      key: ["#fff0d6", 2.95, 48, 50],
      rim: ["#ffbf7a", 1.35],
      fill: ["#8fb0c8", 0.55],
    },
    ground: "#f0e2cc",
    particles: { color: "#e6b874", density: 0.55, size: 1.3, opacity: 0.24, twinkle: 0.1, turbulence: 0.45, height: 0.6, drift: [0.1, 0.03, 0.06] },
    palette: { accent: "#d9a24e", terra: "#d4825a" },
  },
  "caja-agraria": {
    mood: "Hora azul Kodachrome: claridad fría de fluorescente",
    sky: { zenith: "#0f1e3a", horizon: "#2f5276", low: "#172030", stars: 0.3 },
    sun: { color: "#ffa66a", az: 240, el: -5, strength: 0.32, size: 8, disc: 0 },
    horizon: { water: 0, city: 1, palms: 0.12, windows: 1, windowColor: "#e2ecff", steps: 0.2, spires: 0, stacks: 0 },
    light: {
      exposure: 1.03,
      hemi: ["#a8c4f0", "#2a2c34", 0.72],
      key: ["#eef3ff", 2.7, 42, 52],
      rim: ["#ffb27a", 1.25],
      fill: ["#7fa6e8", 0.7],
    },
    ground: "#d2dcee",
    particles: { color: "#cfe0ff", density: 0.25, size: 0.9, opacity: 0.32, twinkle: 0.3, turbulence: 0.2, height: 0.8, drift: [0.02, 0.01, 0.015] },
    palette: { accent: "#d2b47c", terra: "#6fb4cf" },
  },
});

export function paletteFor(slug) {
  const era = ERAS[slug];
  return era ? { ...era.palette } : null;
}

/* ------------------------------------------------------------
   CONSTANTES DE ESCENA
   ------------------------------------------------------------ */

const DURATION = 1.9;          // s, fundido entre épocas
// Horizonte visual: un plano que pasa por la cámara (se proyecta como línea recta) inclinado
// para apoyarse justo sobre el borde más lejano del pedestal. Margen en radianes.
const HORIZON_MARGIN = 0.05;
const SKY_RADIUS = 50;         // < camera.far (100)
const KEY_RADIUS = 11;         // distancia original de la luz principal
const RIM_RADIUS = 9.6;
const RIM_ELEV = 28;           // grados
const BOX = { x: 18, y: 6, z: 18 }; // volumen de partículas centrado en el pedestal

// Curva exponencial de salida normalizada a [0, 1]
const easeOutExpo = (t) => (t >= 1 ? 1 : (1 - Math.pow(2, -10 * t)) / (1 - Math.pow(2, -10)));

/* ------------------------------------------------------------
   SOMBREADORES
   ------------------------------------------------------------ */

const SKY_VERT = /* glsl */ `
  varying vec3 vDir;
  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vDir = wp.xyz - cameraPosition;
    gl_Position = projectionMatrix * viewMatrix * wp;
    gl_Position.z = gl_Position.w; // siempre al fondo
  }
`;

const SKY_FRAG = /* glsl */ `
  uniform vec3 uZenith, uHorizon, uLow, uSunColor, uWindowColor;
  uniform vec3 uSunDir;
  uniform float uSunStrength, uSunSize, uDisc;
  uniform float uWater, uCity, uPalms, uWindows, uStars, uSteps, uSpires, uStacks;
  uniform vec3 uHorizonN;  // normal del plano de horizonte visual
  uniform float uTime;
  varying vec3 vDir;

  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

  void main() {
    vec3 d = normalize(vDir);
    float e = dot(d, uHorizonN);              // altura sobre el horizonte visual
    float u = atan(d.x, d.z) / 6.2831853 + 0.5; // azimut en [0, 1)
    float aa = max(fwidth(e), 0.0004);

    // Degradado vertical y bruma bajo el horizonte (= color de niebla)
    float up = clamp(e / 0.5, 0.0, 1.0);
    vec3 col = mix(uHorizon, uZenith, pow(up, 0.55));
    float below = smoothstep(0.0, -0.045, e);
    col = mix(col, uLow, below);

    // Resplandor solar / lunar / de marquesina
    float s = max(dot(d, uSunDir), 0.0);
    // bajo el horizonte visual no hay resplandor: el borde del pedestal se funde en la bruma
    float halo = pow(s, 3.0) * 0.16;
    float glow = pow(s, uSunSize * 4.0) * 0.55;
    float core = pow(s, 2000.0) * 0.8;
    float band = exp(-abs(e) * 14.0) * (0.25 + 0.75 * s * s) * 0.28;
    col += uSunColor * uSunStrength * (halo + glow + band + core) * (1.0 - below);
    col += uSunColor * smoothstep(0.99986, 0.99993, s) * uDisc * (1.0 - below);

    // Agua: banda bajo el horizonte con estela hacia el sol
    float sunU = atan(uSunDir.x, uSunDir.z) / 6.2831853 + 0.5;
    float du = abs(fract(u - sunU + 0.5) - 0.5);
    float waterBand = smoothstep(-0.044, -0.012, e) * smoothstep(0.002, -0.002, e);
    float shimmer = 0.55 + 0.45 * sin(e * 900.0 + uTime * 1.4 + sin(u * 260.0) * 2.0);
    col = mix(col, uHorizon * 0.75, uWater * waterBand * 0.55);
    col += uSunColor * uSunStrength * uWater * waterBand * exp(-du * 40.0) * shimmer * 0.5;

    // Siluetas: ciudad (bloques y alguna torre) y palmas
    vec3 silCol = mix(uLow, uHorizon, 0.18) * 0.8;
    // densidad y torres crecen con uCity: pocas bodegas bajas (1871) → torres (1961)
    float c = floor(u * 240.0);
    float fx = abs(fract(u * 240.0) - 0.5);          // distancia al eje del bloque [0, 0.5]
    float present = step(1.0 - (0.2 + 0.65 * uCity), hash(vec2(c * 1.3, 2.0)));
    float hb = hash(vec2(c, 3.0));
    float tower = step(0.9, hash(vec2(c, 5.5))) * hash(vec2(c, 1.7)) * 0.024 * uCity;
    float bodyH = present * smoothstep(0.0, 0.15, uCity) * (0.005 + hb * hb * 0.013 + tower);
    // perfiles de época: retranqueos déco, campanarios con aguja, chimeneas de vapor
    float stepped = bodyH * (1.0 - floor(fx * 6.0) / 3.0 * 0.4);
    float cityH = mix(bodyH, stepped, uSteps * step(0.35, hash(vec2(c, 11.0))));
    float spireOn = step(1.0 - uSpires * 0.2, hash(vec2(c, 13.0)));
    float spire = spireOn * step(fx, 0.12) * (max(bodyH, 0.006) + 0.008 + (0.12 - fx) / 0.12 * 0.014);
    float stackOn = step(1.0 - uStacks * 0.3, hash(vec2(c, 17.0)));
    float stack = stackOn * step(abs(fx - 0.22), 0.035) * (max(bodyH, 0.004) + 0.012 + hash(vec2(c, 19.0)) * 0.008);
    cityH = max(cityH, max(spire, stack));
    float base = smoothstep(-0.002 - aa, -0.002, e);
    float cityMask = smoothstep(cityH + aa, cityH - aa, e) * base * step(0.0005, cityH);

    float pc = floor(u * 90.0);
    float palmOn = step(1.0 - uPalms * 0.55, hash(vec2(pc, 9.0)));
    float dx = (fract(u * 90.0) - 0.5 + (hash(vec2(pc, 4.0)) - 0.5) * 0.4) * 0.0698; // radianes
    float th = 0.018 + hash(vec2(pc, 6.0)) * 0.022;
    float lean = (hash(vec2(pc, 8.0)) - 0.5) * 0.3;
    float trunk = smoothstep(0.0013 + aa, 0.0013 - aa, abs(dx - lean * e)) * step(e, th);
    vec2 cr = vec2(dx - lean * th, (e - th) * 1.5);
    float ang = atan(cr.y, cr.x);
    float rad = 0.0085 * (0.4 + 0.6 * pow(abs(sin(ang * 3.5 + pc)), 0.6));
    float crown = smoothstep(rad + aa, rad - aa, length(cr));
    float palmMask = palmOn * max(trunk, crown) * base * step(0.01, uPalms);

    // perspectiva atmosférica: la base de las siluetas se pierde en la bruma
    float sil = max(cityMask, palmMask) * mix(0.3, 1.0, smoothstep(0.0, 0.014, e));
    col = mix(col, silCol, sil * 0.9);

    // Ventanas encendidas dentro de los bloques
    vec2 wg = vec2(u * 1680.0, e * 380.0);
    vec2 wf = abs(fract(wg) - 0.5);
    float lit = step(0.9, hash(floor(wg))) * step(wf.x, 0.3) * step(wf.y, 0.25);
    float inside = step(0.003, e) * step(e, cityH - 0.003) * cityMask;
    col += uWindowColor * lit * inside * uWindows * 0.3;

    // Estrellas (sólo visibles al orbitar bajo)
    vec2 sc = floor(vec2(u * 6000.0, d.y * 1000.0));
    float star = step(0.9975, hash(sc)) * smoothstep(0.08, 0.3, e);
    col += vec3(0.75, 0.8, 1.0) * star * uStars * (0.55 + 0.45 * sin(uTime * 2.0 + hash(sc + 3.0) * 40.0)) * 0.5;

    // Tramado para evitar bandas en el degradado
    col += (hash(gl_FragCoord.xy) - 0.5) / 255.0;
    gl_FragColor = vec4(max(col, 0.0), 1.0);
    #include <colorspace_fragment>
  }
`;

const PARTICLE_VERT = /* glsl */ `
  attribute vec3 aSeed;           // x: velocidad, y: fase/tamaño, z: umbral de densidad
  uniform vec3 uOffset;           // deriva acumulada en espacio unitario (CPU)
  uniform vec3 uBoxMin, uBoxSize;
  uniform float uTime, uSize, uTurb, uDensity, uPixelRatio;
  varying float vAlpha;
  varying float vTw;
  void main() {
    vec3 q = fract(position + uOffset * (0.55 + aSeed.x * 0.9));
    vec3 p = uBoxMin + q * uBoxSize;
    float ph = aSeed.y * 6.2831853;
    p += uTurb * vec3(sin(uTime * 0.37 + ph * 1.3), 0.6 * sin(uTime * 0.29 + ph), cos(uTime * 0.33 + ph * 0.7));
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;
    float dist = max(-mv.z, 0.1);
    gl_PointSize = min(uSize * uPixelRatio * (0.6 + aSeed.y * 0.8) * (30.0 / dist), 64.0 * uPixelRatio);
    // se desvanece en los bordes del volumen (oculta el envolvimiento) y cerca de la cámara
    vec3 edge = smoothstep(0.0, 0.08, q) * smoothstep(1.0, 0.92, q);
    vAlpha = edge.x * edge.y * edge.z
           * smoothstep(1.8, 4.5, dist)
           * smoothstep(aSeed.z - 0.06, aSeed.z, uDensity);
    vTw = sin(uTime * (1.4 + aSeed.x * 2.6) + ph * 3.0);
  }
`;

const PARTICLE_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform float uOpacity, uTwinkle;
  varying float vAlpha;
  varying float vTw;
  void main() {
    float r = length(gl_PointCoord - 0.5) * 2.0;
    // bruma: campana gaussiana amplia; luciérnagas/destellos: núcleo más definido
    float soft = mix(exp(-r * r * 4.0) * (1.0 - r * r), pow(clamp(1.0 - r, 0.0, 1.0), 2.2), uTwinkle);
    soft = max(soft, 0.0);
    float tw = mix(1.0, 0.12 + 0.88 * max(vTw, 0.0), uTwinkle);
    float a = soft * uOpacity * vAlpha * tw;
    if (a < 0.002) discard;
    gl_FragColor = vec4(uColor, a);
    #include <colorspace_fragment>
  }
`;

/* ------------------------------------------------------------
   ESTADO INTERPOLABLE
   Cada época se aplana en colores, números y ángulos; el fundido mezcla
   la instantánea actual (from) con el destino (to).
   ------------------------------------------------------------ */

const COLOR_KEYS = [
  "zenith", "horizon", "low", "sun", "windowColor",
  "hemiSky", "hemiGround", "key", "rim", "fill",
  "ground", "particle", "accent",
];
const NUM_KEYS = [
  "sunEl", "sunStrength", "sunSize", "disc", "stars",
  "water", "city", "palms", "windows", "steps", "spires", "stacks",
  "exposure", "hemiI", "keyI", "keyEl", "rimI", "fillI",
  "pDensity", "pSize", "pOpacity", "pTwinkle", "pTurb", "pHeight", "pDriftX", "pDriftY", "pDriftZ",
];
const ANGLE_KEYS = ["sunAz", "keyAz"];

function flatten(era) {
  const { sky, sun, horizon, light, particles: p } = era;
  return {
    colors: {
      zenith: sky.zenith, horizon: sky.horizon, low: sky.low, sun: sun.color,
      windowColor: horizon.windowColor,
      hemiSky: light.hemi[0], hemiGround: light.hemi[1],
      key: light.key[0], rim: light.rim[0], fill: light.fill[0],
      ground: era.ground, particle: p.color, accent: era.palette.accent,
    },
    nums: {
      sunEl: sun.el, sunStrength: sun.strength, sunSize: sun.size, disc: sun.disc, stars: sky.stars,
      water: horizon.water, city: horizon.city, palms: horizon.palms, windows: horizon.windows,
      steps: horizon.steps || 0, spires: horizon.spires || 0, stacks: horizon.stacks || 0,
      exposure: light.exposure, hemiI: light.hemi[2], keyI: light.key[1], keyEl: light.key[3],
      rimI: light.rim[1], fillI: light.fill[1],
      pDensity: p.density, pSize: p.size, pOpacity: p.opacity, pTwinkle: p.twinkle,
      pTurb: p.turbulence, pHeight: p.height, pDriftX: p.drift[0], pDriftY: p.drift[1], pDriftZ: p.drift[2],
    },
    angles: { sunAz: sun.az, keyAz: light.key[2] },
  };
}

/* ------------------------------------------------------------
   ENTORNO
   ------------------------------------------------------------ */

export function createEnvironment({ THREE, scene, renderer, camera, lights, ground, rings = [], reduced = false }) {
  const { hemi, key, rim, fill } = lights || {};
  const DEG = Math.PI / 180;

  // Estado: from / to / cur por clave (objetos reutilizados, sin asignaciones por cuadro)
  const mk = () => ({
    colors: Object.fromEntries(COLOR_KEYS.map((k) => [k, new THREE.Color()])),
    nums: Object.fromEntries(NUM_KEYS.map((k) => [k, 0])),
    angles: Object.fromEntries(ANGLE_KEYS.map((k) => [k, 0])),
  });
  const from = mk(), to = mk(), cur = mk();
  const targets = {}; // slug -> estado aplanado con THREE.Color ya convertidos
  for (const [slug, era] of Object.entries(ERAS)) {
    const f = flatten(era);
    const t = mk();
    for (const k of COLOR_KEYS) t.colors[k].set(f.colors[k]);
    Object.assign(t.nums, f.nums);
    Object.assign(t.angles, f.angles);
    targets[slug] = t;
  }

  const copyState = (dst, src) => {
    for (const k of COLOR_KEYS) dst.colors[k].copy(src.colors[k]);
    Object.assign(dst.nums, src.nums);
    Object.assign(dst.angles, src.angles);
  };

  // Valores originales para restaurar en dispose()
  const original = {
    background: scene.background && scene.background.isColor ? scene.background.clone() : scene.background,
    fog: scene.fog ? scene.fog.color.clone() : null,
    exposure: renderer.toneMappingExposure,
    hemi: hemi && [hemi.color.clone(), hemi.groundColor.clone(), hemi.intensity],
    key: key && [key.color.clone(), key.intensity, key.position.clone()],
    rim: rim && [rim.color.clone(), rim.intensity, rim.position.clone()],
    fill: fill && [fill.color.clone(), fill.intensity],
    ground: ground && ground.material && ground.material.color ? ground.material.color.clone() : null,
    rings: rings.map((r) => r.material.color.clone()),
  };
  if (!scene.background || !scene.background.isColor) scene.background = new THREE.Color();

  /* ---------- Cielo: una esfera con degradado, resplandor y siluetas ---------- */
  const skyUniforms = {
    uZenith: { value: cur.colors.zenith },
    uHorizon: { value: cur.colors.horizon },
    uLow: { value: cur.colors.low },
    uSunColor: { value: cur.colors.sun },
    uWindowColor: { value: cur.colors.windowColor },
    uSunDir: { value: new THREE.Vector3(0, 0, -1) },
    uSunStrength: { value: 0 },
    uSunSize: { value: 4 },
    uDisc: { value: 0 },
    uWater: { value: 0 },
    uCity: { value: 0 },
    uPalms: { value: 0 },
    uWindows: { value: 0 },
    uStars: { value: 0 },
    uSteps: { value: 0 },
    uSpires: { value: 0 },
    uStacks: { value: 0 },
    uHorizonN: { value: new THREE.Vector3(0, 1, 0) },
    uTime: { value: 0 },
  };
  const skyGeo = new THREE.SphereGeometry(SKY_RADIUS, 48, 24);
  const skyMat = new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    vertexShader: SKY_VERT,
    fragmentShader: SKY_FRAG,
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    toneMapped: false,
  });
  const sky = new THREE.Mesh(skyGeo, skyMat);
  sky.name = "entorno-cielo";
  sky.frustumCulled = false;
  sky.renderOrder = 1000; // último entre los opacos: sólo pinta lo que queda libre
  scene.add(sky);

  /* ---------- Falda de bruma: funde el borde del pedestal con el color bajo del cielo ---------- */
  const groundR = (ground && ground.geometry && ground.geometry.parameters && ground.geometry.parameters.radius) || 18;
  const skirtGeo = new THREE.RingGeometry(groundR * 0.74, groundR + 0.4, 96, 1);
  const skirtMat = new THREE.ShaderMaterial({
    uniforms: { uLow: skyUniforms.uLow, uInner: { value: groundR * 0.76 }, uOuter: { value: groundR * 0.98 } },
    vertexShader: /* glsl */ `
      varying float vR;
      void main() {
        vR = length(position.xy);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uLow;
      uniform float uInner, uOuter;
      varying float vR;
      void main() {
        gl_FragColor = vec4(uLow, smoothstep(uInner, uOuter, vR));
        #include <colorspace_fragment>
      }`,
    transparent: true,
    depthWrite: false,
    fog: false,
    toneMapped: false,
  });
  const skirt = new THREE.Mesh(skirtGeo, skirtMat);
  skirt.name = "entorno-bruma-suelo";
  skirt.rotation.x = -Math.PI / 2;
  skirt.position.y = 0.002;
  skirt.renderOrder = -1; // antes que anillos y partículas
  scene.add(skirt);

  /* ---------- Partículas: un único THREE.Points ---------- */
  const small = typeof window !== "undefined" &&
    (window.innerWidth <= 720 || (window.matchMedia && window.matchMedia("(pointer: coarse)").matches));
  const COUNT = small ? 520 : 1000;
  const pos = new Float32Array(COUNT * 3);
  const seed = new Float32Array(COUNT * 3);
  // Distribución estratificada (no aleatoria pura) para evitar grumos visibles
  for (let i = 0; i < COUNT; i++) {
    pos[i * 3] = Math.random();
    pos[i * 3 + 1] = Math.pow(Math.random(), 1.4); // más densidad cerca del suelo
    pos[i * 3 + 2] = Math.random();
    seed[i * 3] = Math.random();
    seed[i * 3 + 1] = Math.random();
    seed[i * 3 + 2] = (i + Math.random()) / COUNT;
  }
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  pGeo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 3));
  const pUniforms = {
    uOffset: { value: new THREE.Vector3() },
    uBoxMin: { value: new THREE.Vector3(-BOX.x / 2, 0.05, -BOX.z / 2) },
    uBoxSize: { value: new THREE.Vector3(BOX.x, BOX.y, BOX.z) },
    uTime: { value: 0 },
    uSize: { value: 1 },
    uTurb: { value: 0 },
    uDensity: { value: 0 },
    uPixelRatio: { value: renderer.getPixelRatio ? renderer.getPixelRatio() : 1 },
    uColor: { value: cur.colors.particle },
    uOpacity: { value: 0 },
    uTwinkle: { value: 0 },
  };
  const pMat = new THREE.ShaderMaterial({
    uniforms: pUniforms,
    vertexShader: PARTICLE_VERT,
    fragmentShader: PARTICLE_FRAG,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    fog: false,
    toneMapped: false,
  });
  const points = new THREE.Points(pGeo, pMat);
  points.name = "entorno-particulas";
  points.frustumCulled = false;
  points.renderOrder = 5;
  scene.add(points);

  /* ---------- Aplicación del estado actual a la escena ---------- */
  const BLACK = new THREE.Color(0x000000);
  const WHITE = new THREE.Color(0xffffff);

  function dirFrom(azDeg, elDeg, out) {
    const az = azDeg * DEG, el = elDeg * DEG;
    return out.set(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
  }

  // Horizonte visual: forward horizontal de la cámara y depresión del borde lejano
  const view = { fx: 0, fz: -1, depression: 0.12 };
  function aimHorizon() {
    const cp = camera.position;
    const len = Math.hypot(cp.x, cp.z);
    if (len > 1e-3) { view.fx = -cp.x / len; view.fz = -cp.z / len; }
    const h = Math.max(cp.y, 0.05);
    view.depression = Math.atan2(h, len + groundR) - HORIZON_MARGIN;
    const b = view.depression;
    skyUniforms.uHorizonN.value.set(view.fx * Math.sin(b), Math.cos(b), view.fz * Math.sin(b));
  }

  // Dirección del resplandor: elevación medida desde el horizonte visual
  function aimSun() {
    const az = cur.angles.sunAz * DEG;
    const hx = Math.sin(az), hz = Math.cos(az);
    const el = cur.nums.sunEl * DEG - view.depression * (hx * view.fx + hz * view.fz);
    skyUniforms.uSunDir.value.set(hx * Math.cos(el), Math.sin(el), hz * Math.cos(el));
  }

  function apply() {
    const c = cur.colors, n = cur.nums, a = cur.angles;

    // Cielo (los uniformes de color apuntan a cur.colors)
    aimSun();
    skyUniforms.uSunStrength.value = n.sunStrength;
    skyUniforms.uSunSize.value = n.sunSize;
    skyUniforms.uDisc.value = n.disc;
    skyUniforms.uWater.value = n.water;
    skyUniforms.uCity.value = n.city;
    skyUniforms.uPalms.value = n.palms;
    skyUniforms.uWindows.value = n.windows;
    skyUniforms.uStars.value = n.stars;
    skyUniforms.uSteps.value = n.steps;
    skyUniforms.uSpires.value = n.spires;
    skyUniforms.uStacks.value = n.stacks;

    // Niebla y fondo = bruma baja del cielo (sin costura con el suelo)
    if (scene.fog) scene.fog.color.copy(c.low);
    scene.background.copy(c.low);
    renderer.toneMappingExposure = n.exposure;

    // Luces existentes
    if (hemi) {
      hemi.color.copy(c.hemiSky);
      hemi.groundColor.copy(c.hemiGround);
      hemi.intensity = n.hemiI;
    }
    if (key) {
      key.color.copy(c.key);
      key.intensity = n.keyI;
      dirFrom(a.keyAz, n.keyEl, key.position).multiplyScalar(KEY_RADIUS);
    }
    if (rim) {
      rim.color.copy(c.rim);
      rim.intensity = n.rimI;
      dirFrom(a.sunAz, RIM_ELEV, rim.position).multiplyScalar(RIM_RADIUS);
    }
    if (fill) {
      fill.color.copy(c.fill);
      fill.intensity = n.fillI;
    }

    // Pedestal y anillos
    if (ground && ground.material && ground.material.color) ground.material.color.copy(c.ground);
    if (rings[0]) rings[0].material.color.lerpColors(c.low, WHITE, 0.06);
    if (rings[1]) rings[1].material.color.lerpColors(BLACK, c.accent, 0.42);
    if (rings[2]) rings[2].material.color.lerpColors(c.low, WHITE, 0.02);

    // Partículas
    pUniforms.uSize.value = n.pSize;
    pUniforms.uTurb.value = n.pTurb;
    pUniforms.uDensity.value = n.pDensity;
    pUniforms.uOpacity.value = reduced ? n.pOpacity * 0.6 : n.pOpacity;
    pUniforms.uTwinkle.value = reduced ? 0 : n.pTwinkle;
    pUniforms.uBoxSize.value.y = BOX.y * n.pHeight;
  }

  function lerpState(t) {
    for (const k of COLOR_KEYS) cur.colors[k].lerpColors(from.colors[k], to.colors[k], t);
    for (const k of NUM_KEYS) cur.nums[k] = from.nums[k] + (to.nums[k] - from.nums[k]) * t;
    for (const k of ANGLE_KEYS) {
      // por el camino angular más corto
      const d = ((((to.angles[k] - from.angles[k]) % 360) + 540) % 360) - 180;
      cur.angles[k] = from.angles[k] + d * t;
    }
  }

  /* ---------- API ---------- */
  let slug = null;
  let progress = 1;
  let elapsedT = 0;

  function setStop(next, { instant = false } = {}) {
    const target = targets[next];
    if (!target) return;
    if (next === slug && !instant) return;
    slug = next;
    copyState(to, target);
    if (instant || reduced) {
      copyState(cur, to);
      copyState(from, to);
      progress = 1;
      apply();
    } else {
      copyState(from, cur); // instantánea del punto actual: el fundido es interrumpible
      progress = 0;
    }
  }

  function update(dt, elapsed) {
    dt = Math.min(Math.max(dt || 0, 0), 0.1);
    if (progress < 1) {
      progress = Math.min(1, progress + dt / DURATION);
      lerpState(easeOutExpo(progress));
      apply();
    }

    // El cielo acompaña a la cámara (dirección pura, sin paralaje) y su horizonte
    // visual se apoya justo sobre el borde más lejano del pedestal.
    sky.position.copy(camera.position);
    aimHorizon();
    aimSun();

    if (reduced) return; // sin deriva ni centelleo
    elapsedT = typeof elapsed === "number" ? elapsed : elapsedT + dt;
    skyUniforms.uTime.value = elapsedT;
    pUniforms.uTime.value = elapsedT;
    const n = cur.nums, off = pUniforms.uOffset.value, size = pUniforms.uBoxSize.value;
    off.x = (off.x + (n.pDriftX * dt) / size.x) % 1000;
    off.y = (off.y + (n.pDriftY * dt) / size.y) % 1000;
    off.z = (off.z + (n.pDriftZ * dt) / size.z) % 1000;
    if (renderer.getPixelRatio) pUniforms.uPixelRatio.value = renderer.getPixelRatio();
  }

  function dispose() {
    scene.remove(sky);
    scene.remove(skirt);
    scene.remove(points);
    skyGeo.dispose();
    skyMat.dispose();
    skirtGeo.dispose();
    skirtMat.dispose();
    pGeo.dispose();
    pMat.dispose();
    // Restaura la noche neutra de main.js
    if (original.fog && scene.fog) scene.fog.color.copy(original.fog);
    scene.background = original.background;
    renderer.toneMappingExposure = original.exposure;
    if (hemi) { hemi.color.copy(original.hemi[0]); hemi.groundColor.copy(original.hemi[1]); hemi.intensity = original.hemi[2]; }
    if (key) { key.color.copy(original.key[0]); key.intensity = original.key[1]; key.position.copy(original.key[2]); }
    if (rim) { rim.color.copy(original.rim[0]); rim.intensity = original.rim[1]; rim.position.copy(original.rim[2]); }
    if (fill) { fill.color.copy(original.fill[0]); fill.intensity = original.fill[1]; }
    if (original.ground) ground.material.color.copy(original.ground);
    rings.forEach((r, i) => original.rings[i] && r.material.color.copy(original.rings[i]));
    if (typeof window !== "undefined" && window.__envDebug === debug) delete window.__envDebug;
  }

  // Diagnóstico para pruebas
  const debug = () => ({ slug, progress });
  if (typeof window !== "undefined") window.__envDebug = debug;

  // Estado inicial: la primera época, sin fundido (detrás de la portada)
  setStop(Object.keys(ERAS)[0], { instant: true });

  return { setStop, update, dispose };
}
