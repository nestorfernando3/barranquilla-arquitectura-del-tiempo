/* ============================================================
   Entorno de época
   Cada parada tiene su propia atmósfera: cielo, hora del día, temperatura
   de la luz, niebla, tinte del pedestal, partículas y paleta de interfaz.
   Al cambiar de parada todo se funde con una curva exponencial (≈1,9 s),
   interrumpible; con `instant` (o movimiento reducido) el cambio es inmediato.

   Contrato (main.js):
     ERAS                 datos por parada (colores en hex sRGB)
     paletteFor(slug)  -> { accent, terra } para las variables CSS de :root
     scrimFor(slug)    -> color de sombra profunda (#rrggbb) para los velos de interfaz
     createEnvironment({ THREE, scene, renderer, camera, lights, ground, rings, reduced })
                       -> { setStop(slug, { instant }), update(dt, elapsed), dispose() }

   No importa three: THREE llega inyectado para que la paleta funcione sin WebGL.
   ============================================================ */

/* ------------------------------------------------------------
   DATOS DE ÉPOCA — Caribe vivo por hora del día
   sky.zenith/horizon: degradado vivo; sky.low: bruma bajo el horizonte (= color de niebla).
   sun: resplandor en el cielo (az en grados desde +z hacia +x; el sobre el horizonte
        visual). El contraluz (rim) sale de ese mismo azimut.
   scrim: tinte oscuro de sombra (luminancia < 0,035) para contraste > 7:1 en la interfaz.
   horizon: siluetas lejanas — agua, ciudad, palmas, ventanas encendidas y perfiles
            de época (steps: retranqueos déco, spires: campanarios, stacks: chimeneas).
   light: luces existentes de main.js [color, intensidad, (azimut, elevación)].
   particles: un único sistema de puntos; height = fracción de 6 m de altura.
   palette: --accent y --terra (contraste ≥ 4,5:1 sobre #0e1319 y sobre era.scrim).
   ------------------------------------------------------------ */

export const ERAS = Object.freeze({
  "estacion-montoya": {
    mood: "Alba coral y ámbar sobre el Magdalena",
    sky: { zenith: "#2c5385", horizon: "#f29a63", low: "#593b37", stars: 0 },
    sun: { color: "#ffe099", az: 222, el: 4, strength: 0.68, size: 6, disc: 0.35 },
    scrim: "#1a1316",
    horizon: { water: 0.85, city: 0.22, palms: 0.24, windows: 0, windowColor: "#ffc27a", steps: 0, spires: 0.15, stacks: 0.8 },
    light: {
      exposure: 1.06,
      hemi: ["#f2d6b6", "#4f3729", 0.76],
      key: ["#ffe8c4", 2.9, 64, 40],
      rim: ["#ffbb78", 1.55],
      fill: ["#7ba8d4", 0.56],
    },
    ground: "#f0dcc4",
    particles: { color: "#f2cfa8", density: 0.55, size: 16, opacity: 0.04, twinkle: 0, turbulence: 0.45, height: 0.75, drift: [0.22, 0.1, 0.06] },
    palette: { accent: "#f0b868", terra: "#e88a68" },
  },
  "iglesia-san-nicolas": {
    mood: "Atardecer buganvilla y naranja de barrio",
    sky: { zenith: "#3e2d78", horizon: "#e67b8f", low: "#3d223c", stars: 0.25 },
    sun: { color: "#ffbe73", az: 236, el: 2, strength: 0.62, size: 6, disc: 0.2 },
    scrim: "#191024",
    horizon: { water: 0, city: 0.45, palms: 0.35, windows: 0.45, windowColor: "#ffc678", steps: 0, spires: 1, stacks: 0 },
    light: {
      exposure: 1.05,
      hemi: ["#d9b4dc", "#472c32", 0.72],
      key: ["#ffe0bc", 2.8, 54, 44],
      rim: ["#ffa670", 1.65],
      fill: ["#8f8cd8", 0.62],
    },
    ground: "#ebd4dc",
    particles: { color: "#ffd085", density: 0.42, size: 1.5, opacity: 0.52, twinkle: 0.85, turbulence: 0.52, height: 0.55, drift: [0.03, 0.02, 0.02] },
    palette: { accent: "#f2b878", terra: "#e394b4" },
  },
  "antigua-aduana": {
    mood: "Mañana turquesa en Bocas de Ceniza",
    sky: { zenith: "#1b6b93", horizon: "#8ed3d6", low: "#295264", stars: 0 },
    sun: { color: "#fff6dc", az: 205, el: 16, strength: 0.48, size: 4.5, disc: 0.15 },
    scrim: "#0c1b24",
    horizon: { water: 1, city: 0.2, palms: 0.18, windows: 0, windowColor: "#ffd9a0", steps: 0, spires: 0.2, stacks: 0.45 },
    light: {
      exposure: 1.07,
      hemi: ["#bfe8f0", "#3a403c", 0.86],
      key: ["#fff8ea", 2.85, 38, 48],
      rim: ["#d6f2f5", 1.3],
      fill: ["#74c2d4", 0.68],
    },
    ground: "#dfe9eb",
    particles: { color: "#d6f2f5", density: 0.75, size: 22, opacity: 0.032, twinkle: 0, turbulence: 0.48, height: 0.34, drift: [0.24, 0, 0.08] },
    palette: { accent: "#e2ca8a", terra: "#85cbd4" },
  },
  "banco-dugand": {
    mood: "Mediodía azul Caribe y cal dorada",
    sky: { zenith: "#1f5fa8", horizon: "#97c8e8", low: "#35536e", stars: 0 },
    sun: { color: "#fff9e6", az: 212, el: 28, strength: 0.42, size: 4, disc: 0.1 },
    scrim: "#0e1a29",
    horizon: { water: 0, city: 0.6, palms: 0.16, windows: 0, windowColor: "#ffd9a0", steps: 0.3, spires: 0.2, stacks: 0 },
    light: {
      exposure: 1.08,
      hemi: ["#c8e4fc", "#4a3e30", 0.88],
      key: ["#fffaf0", 3.15, 44, 60],
      rim: ["#ffebb8", 1.2],
      fill: ["#7db4e0", 0.64],
    },
    ground: "#f0e8da",
    particles: { color: "#fff4d8", density: 0.4, size: 0.9, opacity: 0.34, twinkle: 0.12, turbulence: 0.28, height: 0.7, drift: [0.03, 0.015, 0.02] },
    palette: { accent: "#ecc268", terra: "#e2986b" },
  },
  "hotel-el-prado": {
    mood: "Hora dorada de jardín: turquesa, palma y oro",
    sky: { zenith: "#1f7a8c", horizon: "#f4b860", low: "#2c4e4a", stars: 0 },
    sun: { color: "#ffdf85", az: 226, el: 7, strength: 0.72, size: 6.5, disc: 0.4 },
    scrim: "#0d1d1c",
    horizon: { water: 0.35, city: 0.08, palms: 1, windows: 0, windowColor: "#ffc27a", steps: 0.2, spires: 0, stacks: 0 },
    light: {
      exposure: 1.08,
      hemi: ["#bfece2", "#473d28", 0.78],
      key: ["#ffe8b8", 3.05, 62, 42],
      rim: ["#ffc05c", 1.75],
      fill: ["#5ec8be", 0.68],
    },
    ground: "#eae9d4",
    particles: { color: "#ffdc85", density: 0.55, size: 1.3, opacity: 0.42, twinkle: 0.5, turbulence: 0.48, height: 0.62, drift: [0.06, 0.03, 0.03] },
    palette: { accent: "#f0be58", terra: "#72d1be" },
  },
  "estadio-romelio-martinez": {
    mood: "Tarde soleada de fútbol y brisa naranja",
    sky: { zenith: "#2466a3", horizon: "#f2a55e", low: "#4d382c", stars: 0 },
    sun: { color: "#ffd27a", az: 244, el: 9, strength: 0.65, size: 6, disc: 0.25 },
    scrim: "#1a1412",
    horizon: { water: 0, city: 0.35, palms: 0.38, windows: 0.12, windowColor: "#ffd08a", steps: 0.3, spires: 0, stacks: 0.35 },
    light: {
      exposure: 1.07,
      hemi: ["#ebd8bc", "#4a3628", 0.78],
      key: ["#ffebd0", 3.05, 56, 46],
      rim: ["#ffbd6e", 1.65],
      fill: ["#82b0dc", 0.6],
    },
    ground: "#f2ddc4",
    particles: { color: "#f2ce96", density: 0.8, size: 1.5, opacity: 0.26, twinkle: 0.1, turbulence: 0.55, height: 0.55, drift: [0.16, 0.08, 0.1] },
    palette: { accent: "#f2b858", terra: "#e88a62" },
  },
  "cine-rex": {
    mood: "Noche eléctrica de estreno: añil, carmesí y ámbar",
    sky: { zenith: "#16205c", horizon: "#8c335e", low: "#261633", stars: 0.7 },
    sun: { color: "#ff7e52", az: 214, el: -2, strength: 0.58, size: 4.5, disc: 0 },
    scrim: "#140e24",
    horizon: { water: 0, city: 0.7, palms: 0.22, windows: 0.9, windowColor: "#ffb86c", steps: 0.8, spires: 0, stacks: 0 },
    light: {
      exposure: 1.02,
      hemi: ["#8fa4e0", "#42282c", 0.64],
      key: ["#ffdfb8", 2.7, 50, 42],
      rim: ["#ff8e66", 1.55],
      fill: ["#7d92e6", 0.66],
    },
    ground: "#c8c2de",
    particles: { color: "#ffa866", density: 0.35, size: 2.0, opacity: 0.4, twinkle: 0.85, turbulence: 0.35, height: 0.6, drift: [0.02, 0.03, 0.01] },
    palette: { accent: "#f5b06e", terra: "#eb7c74" },
  },
  "edificio-scadta": {
    mood: "Cielo alto de aviación: azul cobalto y nubes blancas",
    sky: { zenith: "#1657b0", horizon: "#88c9f2", low: "#2a4e73", stars: 0 },
    sun: { color: "#ffffff", az: 202, el: 22, strength: 0.48, size: 4, disc: 0.15 },
    scrim: "#0c1829",
    horizon: { water: 0, city: 0.28, palms: 0.22, windows: 0, windowColor: "#ffd9a0", steps: 0.5, spires: 0, stacks: 0.2 },
    light: {
      exposure: 1.09,
      hemi: ["#c8e6ff", "#383e48", 0.88],
      key: ["#f7faff", 3.1, 40, 56],
      rim: ["#d8ecff", 1.5],
      fill: ["#88bcf2", 0.68],
    },
    ground: "#dde8f5",
    particles: { color: "#e6f2ff", density: 0.32, size: 0.9, opacity: 0.32, twinkle: 0, turbulence: 0.2, height: 0.9, drift: [0.9, 0.02, 0.2] },
    palette: { accent: "#e8c47a", terra: "#8bc2eb" },
  },
  "intendencia-fluvial": {
    mood: "Brisa esmeralda y turquesa del Magdalena",
    sky: { zenith: "#146e78", horizon: "#7fd4be", low: "#214f4c", stars: 0 },
    sun: { color: "#e8fff4", az: 208, el: 14, strength: 0.44, size: 4.5, disc: 0.1 },
    scrim: "#0b1c1b",
    horizon: { water: 1, city: 0.14, palms: 0.3, windows: 0, windowColor: "#ffd9a0", steps: 0.3, spires: 0, stacks: 0.5 },
    light: {
      exposure: 1.07,
      hemi: ["#c2ede2", "#35403a", 0.9],
      key: ["#f4fcf8", 2.75, 46, 50],
      rim: ["#d2f5ea", 1.25],
      fill: ["#76cbbd", 0.68],
    },
    ground: "#d6ebe4",
    particles: { color: "#c8efe4", density: 0.85, size: 24, opacity: 0.034, twinkle: 0, turbulence: 0.58, height: 0.32, drift: [0.2, 0, 0.08] },
    palette: { accent: "#e0c888", terra: "#7fd6bf" },
  },
  "teatro-colon": {
    mood: "Noche de gala en el Paseo: zafiro, orquídea y oro",
    sky: { zenith: "#1c286b", horizon: "#7a4482", low: "#281b3d", stars: 0.55 },
    sun: { color: "#ffc461", az: 220, el: -1, strength: 0.58, size: 5, disc: 0 },
    scrim: "#141229",
    horizon: { water: 0, city: 0.55, palms: 0.25, windows: 0.95, windowColor: "#ffcc75", steps: 0.5, spires: 0.3, stacks: 0 },
    light: {
      exposure: 1.03,
      hemi: ["#9ea8e4", "#443028", 0.68],
      key: ["#ffe2b8", 2.8, 52, 44],
      rim: ["#ffc05c", 1.65],
      fill: ["#788ee0", 0.66],
    },
    ground: "#dad0e2",
    particles: { color: "#ffdc8c", density: 0.5, size: 1.1, opacity: 0.5, twinkle: 1, turbulence: 0.25, height: 0.85, drift: [0.01, -0.12, 0.01] },
    palette: { accent: "#f0c068", terra: "#e69890" },
  },
  "edificio-garcia": {
    mood: "Vértigo tropical al atardecer: púrpura, coral y mandarina",
    sky: { zenith: "#4c287a", horizon: "#f26b7a", low: "#4d2336", stars: 0.08 },
    sun: { color: "#ffb84d", az: 230, el: 4, strength: 0.78, size: 6.5, disc: 0.45 },
    scrim: "#1d101b",
    horizon: { water: 0, city: 0.8, palms: 0.4, windows: 0.22, windowColor: "#ffb86c", steps: 1, spires: 0, stacks: 0 },
    light: {
      exposure: 1.06,
      hemi: ["#ecc0d4", "#4a2c2e", 0.74],
      key: ["#ffe0c2", 2.95, 58, 42],
      rim: ["#ff8a62", 1.85],
      fill: ["#9c8ed8", 0.6],
    },
    ground: "#f2d6d9",
    particles: { color: "#ffbe85", density: 0.5, size: 1.4, opacity: 0.24, twinkle: 0.2, turbulence: 0.35, height: 0.75, drift: [0.05, 0.25, 0.03] },
    palette: { accent: "#f5b068", terra: "#eb8da8" },
  },
  "bellas-artes": {
    mood: "Tarde soleada de El Prado: azul cálido, ocre y teja",
    sky: { zenith: "#2d6e9e", horizon: "#efb978", low: "#4f3e2e", stars: 0 },
    sun: { color: "#ffe19c", az: 210, el: 12, strength: 0.56, size: 5.5, disc: 0.2 },
    scrim: "#1a1510",
    horizon: { water: 0, city: 0.45, palms: 0.62, windows: 0, windowColor: "#ffc27a", steps: 0.3, spires: 0.3, stacks: 0 },
    light: {
      exposure: 1.07,
      hemi: ["#e6dfc4", "#4a3828", 0.82],
      key: ["#fff3dc", 3.05, 48, 50],
      rim: ["#ffcc82", 1.45],
      fill: ["#84b4d8", 0.62],
    },
    ground: "#f2e2c9",
    particles: { color: "#f0c886", density: 0.52, size: 1.3, opacity: 0.26, twinkle: 0.1, turbulence: 0.45, height: 0.6, drift: [0.1, 0.03, 0.06] },
    palette: { accent: "#e8b460", terra: "#e0926c" },
  },
  "caja-agraria": {
    mood: "Claridad modernista Kodachrome: azul cerúleo y sol dorado",
    sky: { zenith: "#1b4e96", horizon: "#6fb3d9", low: "#263f5c", stars: 0.1 },
    sun: { color: "#ffd08a", az: 240, el: 8, strength: 0.5, size: 6, disc: 0.15 },
    scrim: "#0d1726",
    horizon: { water: 0, city: 1, palms: 0.14, windows: 0.55, windowColor: "#e6f0ff", steps: 0.2, spires: 0, stacks: 0 },
    light: {
      exposure: 1.08,
      hemi: ["#bad8fc", "#343a48", 0.84],
      key: ["#f4f8ff", 2.95, 42, 52],
      rim: ["#ffc484", 1.35],
      fill: ["#7db2f0", 0.72],
    },
    ground: "#d8e4f2",
    particles: { color: "#d8e8ff", density: 0.28, size: 0.9, opacity: 0.32, twinkle: 0.25, turbulence: 0.2, height: 0.8, drift: [0.02, 0.01, 0.015] },
    palette: { accent: "#e2c488", terra: "#7cc2de" },
  },
});

export function paletteFor(slug) {
  const era = ERAS[slug];
  return era ? { ...era.palette } : null;
}

export function scrimFor(slug) {
  const era = ERAS[slug];
  return era ? era.scrim : null;
}

/* ------------------------------------------------------------
   CONSTANTES DE ESCENA
   ------------------------------------------------------------ */

const DURATION = 1.9;          // s, fundido entre épocas
// Horizonte visual: un plano que pasa por la cámara (se proyecta como línea recta) inclinado
// para apoyarse justo sobre el borde más lejano del pedestal. Margen en radianes.
const HORIZON_MARGIN = 0.012;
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
  uniform sampler2D uCloudTex, uHorizonTex, uPalmsTex, uPalmsTexB;
  uniform float uCloudReady, uHorizonReady, uPalmsReady, uPalmsBReady;
  uniform vec3 uHorizonN;  // normal del plano de horizonte visual
  uniform float uTime;
  varying vec3 vDir;

  #define LS_PI          3.14159265359
  #define LS_TAU         6.28318530718
  #define LS_ASPECT      1.5      // 1536 / 1024 exacto (stretch = 1.00x)
  #define LS_E0         -0.010    // base en radianes bajo el horizonte visual
  #define LS_DE          0.165    // alto base de franja costera (rad)
  #define LS_CLOUD_COVER 0.76
  #define LS_RIM         0.0014   // grosor angular de contraluz solar (rad)

  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float lsHash(float n) { return fract(sin(n * 127.1 + 311.7) * 43758.5453123); }
  float lsWrap(float a) { return mod(a + LS_PI, LS_TAU) - LS_PI; }
  float lsLuma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

  float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 w = f * f * (3.0 - 2.0 * f);
    float a = hash(i), b = hash(i + vec2(1.0, 0.0));
    float c = hash(i + vec2(0.0, 1.0)), d = hash(i + vec2(1.0, 1.0));
    return mix(mix(a, b, w.x), mix(c, d, w.x), w.y);
  }

  // Lámina esférica 3:2 sin deformación (stretch = 1.00x a cualquier elevación gracias a cos(el))
  vec4 lsCard(sampler2D tex, float az, float el, float azC, float eB, float hE, float flip, out vec2 uv) {
    float x = lsWrap(az - azC) * cos(el) / (LS_ASPECT * hE) + 0.5;
    uv = vec2(mix(x, 1.0 - x, flip), (el - eB) / hE);
    vec2 inside = step(vec2(0.002), uv) * step(uv, vec2(0.998));
    vec4 s = texture2D(tex, clamp(uv, 0.0, 1.0));
    s.a *= inside.x * inside.y;
    return s;
  }

  vec3 lsCloudShade(vec4 c, vec2 uv, vec4 lt, vec3 sunC, vec3 haze, float far) {
    float L = smoothstep(0.22, 0.90, lsLuma(c.rgb));
    vec3 litDay = mix(uHorizon, vec3(1.0, 0.985, 0.955), 0.78);
    vec3 litGold = mix(uHorizon, sunC, 0.55) * 1.06;
    vec3 litNight = mix(uZenith, uHorizon, 0.58) + sunC * 0.10;
    vec3 lit = mix(mix(litNight, litDay, lt.y), litGold, lt.z);

    vec3 shdDay = mix(uZenith, uHorizon, 0.52);
    vec3 shdGold = mix(uLow, uHorizon, 0.56);
    vec3 shdNight = mix(uLow, uZenith, 0.52);
    vec3 shd = mix(mix(shdNight, shdDay, lt.y), shdGold, lt.z);

    float under = lt.z * (1.0 - smoothstep(0.0, 0.55, uv.y)) * (0.35 + 0.65 * lt.x);
    vec3 cc = mix(shd, lit, clamp(L + 0.48 * under, 0.0, 1.0)) + sunC * under * 0.16;
    float edge = clamp(4.0 * c.a * (1.0 - c.a), 0.0, 1.0);
    cc += sunC * edge * pow(lt.x, 4.5) * (0.20 * lt.y + 0.68 * lt.z);
    return mix(cc, haze, 0.28 * far);
  }

  vec3 lsCloudPlane(vec3 col, float az, float el, float N, float speed,
                    float eB0, float eBJ, float h0, float hJ, float far, float seed,
                    vec4 lt, vec3 sunC, vec3 haze) {
    float P = LS_TAU / N;
    float aL = lsWrap(az - uTime * speed);
    float k0 = floor((aL + LS_PI) / P);
    for (int i = -1; i <= 1; i++) {
      float k = k0 + float(i);
      float id = mod(k, N) + seed;
      float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0);
      float r4 = lsHash(id + 73.0), r5 = lsHash(id + 97.0);
      float azC = -LS_PI + (k + 0.5) * P + (r1 - 0.5) * 0.44 * P;
      float hE = h0 + hJ * r2;
      float eB = eB0 + eBJ * r3;
      float on = smoothstep(r4 - 0.08, r4 + 0.08, LS_CLOUD_COVER);
      vec2 uv;
      vec4 c = lsCard(uCloudTex, aL, el, azC, eB, hE, step(0.5, r5), uv);
      float a = c.a * on * mix(0.86, 0.58, far) * mix(0.52, 0.88, clamp(lt.y + lt.z, 0.0, 1.0)) * uCloudReady;
      col = mix(col, lsCloudShade(c, uv, lt, sunC, haze, far), a);
    }
    return col;
  }

  vec3 lsHorizon(vec3 col, float az, float el, vec4 lt, vec3 sunC, vec3 haze) {
    const float N = 36.0;
    float P = LS_TAU / N;
    float k0 = floor((az + LS_PI) / P);
    float city = clamp(uCity, 0.0, 1.0);
    float water = clamp(uWater, 0.0, 1.0);
    float base = smoothstep(LS_E0, LS_E0 + 0.016, el);
    for (int i = -1; i <= 1; i++) {
      float k = k0 + float(i);
      float id = mod(k, N) + 211.0;
      float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0), r4 = lsHash(id + 73.0);
      float azC = -LS_PI + (k + 0.5) * P + (r1 - 0.5) * 0.14 * P;
      float sec = smoothstep(1.35, 0.42, abs(lsWrap(azC - 0.35)));
      float hE = LS_DE * mix(0.68, 0.96, city * sec) * mix(0.92, 1.0, r2);
      float land = mix(1.0 - 0.58 * water, 1.0, sec);
      float on = smoothstep(r3 - 0.10, r3 + 0.10, land);
      vec2 uv;
      vec4 c = lsCard(uHorizonTex, az, el, azC, LS_E0, hE, step(0.5, r4), uv);
      float L = smoothstep(0.12, 0.85, lsLuma(c.rgb));
      vec3 aer = mix(uLow, haze, 0.56);
      vec3 hc = mix(aer * 0.84, mix(c.rgb, haze, 0.58), 0.45 + 0.35 * lt.y) * mix(0.88, 1.04, L);
      hc += sunC * clamp(4.0 * c.a * (1.0 - c.a), 0.0, 1.0) * pow(lt.x, 5.0) * lt.z * 0.22;
      float a = c.a * on * mix(0.32, 0.64, sec * mix(0.55, 1.0, city)) * base * uHorizonReady;
      col = mix(col, hc, a);
    }
    return col;
  }

  vec3 lsPalms(vec3 col, float az, float el, vec4 lt, vec3 sunC, float sunAz, vec3 haze) {
    const float N = 16.0;
    float P = LS_TAU / N;
    float k0 = floor((az + LS_PI) / P);
    float dens = clamp(uPalms, 0.0, 1.0);
    float base = smoothstep(LS_E0 - 0.002, LS_E0 + 0.018, el);
    for (int i = -1; i <= 1; i++) {
      float k = k0 + float(i);
      float idx = mod(k, N);
      float id = idx + 503.0;
      float r1 = lsHash(id), r2 = lsHash(id + 17.0), r3 = lsHash(id + 41.0);
      float r4 = lsHash(id + 73.0), r5 = lsHash(id + 97.0);
      float azC = -LS_PI + (k + 0.5) * P + (r1 - 0.5) * 0.42 * P;
      float hE = mix(0.145, 0.215, r2);                            // escala arquitectónica natural 1:1
      float eB = -0.032 - 0.008 * r3;                              // nace justo desde la línea de bruma del horizonte
      float flip = step(0.5, r4);
      // Orden estratificado para que incluso con uPalms bajo (0.14–0.25) haya 2–4 grupos sólidos (nunca fantasmas semitransparentes)
      float rank = fract(idx * 0.61803398875 + 0.11);
      float th = 0.07 + 0.86 * rank;
      float on = smoothstep(th - 0.025, th + 0.025, dens);
      float useB = mod(idx, 2.0) * uPalmsBReady;                   // alternancia estricta A / B sin repetición contigua

      vec2 uv;
      vec4 c = (useB > 0.5)
        ? lsCard(uPalmsTexB, az, el, azC, eB, hE, flip, uv)
        : lsCard(uPalmsTex,  az, el, azC, eB, hE, flip, uv);

      float sx = sign(lsWrap(sunAz - azC)) * (1.0 - 2.0 * flip);
      vec2 dUV = vec2(sx * LS_RIM / (LS_ASPECT * hE), 0.55 * LS_RIM / hE);
      float aS = (useB > 0.5)
        ? texture2D(uPalmsTexB, clamp(uv + dUV, 0.0, 1.0)).a
        : texture2D(uPalmsTex,  clamp(uv + dUV, 0.0, 1.0)).a;
      float rim = clamp(c.a - aS, 0.0, 1.0) * step(0.06, uv.y);

      vec3 calmRgb = mix(c.rgb, vec3(lsLuma(c.rgb)), 0.22);
      vec3 botDay = mix(vec3(0.042, 0.075, 0.042), calmRgb, 0.74);
      vec3 botGold = mix(vec3(0.058, 0.044, 0.032), calmRgb * 0.56, 0.42);
      vec3 botNight = mix(vec3(0.015, 0.022, 0.038), calmRgb * 0.25, 0.30);
      vec3 sil = mix(mix(botNight, botDay, lt.y), botGold, lt.z * (0.40 + 0.60 * lt.x));
      // Luz rasante cálida del lado iluminado y filo dorado en contraluz
      sil = mix(sil, calmRgb * mix(vec3(1.0), sunC, 0.45), (lt.y * 0.20 + lt.z * 0.38) * (1.0 - 0.65 * lt.x));
      sil += sunC * rim * (0.26 * lt.y + 1.25 * lt.z * (0.35 + 0.65 * lt.x));
      sil += mix(uHorizon, vec3(0.38, 0.46, 0.68), 0.5) * rim * lt.w * 0.22;
      // Perspectiva aérea armónica para integrar las palmas lejanas con el cielo de cada época
      float aerial = (0.18 + 0.24 * (1.0 - r2)) * (1.0 - 0.28 * lt.z);
      sil = mix(sil, mix(haze, uLow, 0.32), aerial);

      col = mix(col, sil, c.a * on * base * uPalmsReady);
    }
    return col;
  }

  void main() {
    vec3 d = normalize(vDir);
    float e = dot(d, uHorizonN);              // altura sobre el horizonte visual
    float u = atan(d.x, d.z) / 6.2831853 + 0.5; // azimut en [0, 1)
    float aa = max(fwidth(e), 0.0004);

    // Degradado vertical y bruma bajo el horizonte (fusión suave hacia el pedestal)
    float up = clamp(e / 0.34, 0.0, 1.0);
    vec3 col = mix(uHorizon, uZenith, pow(up, 0.58));
    float below = smoothstep(0.025, -0.095, e);
    vec3 mistFloor = mix(uHorizon, uLow, 0.52);
    col = mix(col, mistFloor, below);

    // Resplandor solar / lunar / de marquesina
    float s = max(dot(d, uSunDir), 0.0);
    // bajo el horizonte visual no hay resplandor: el borde del pedestal se funde en la bruma
    float halo = pow(s, 3.0) * 0.16;
    float glow = pow(s, uSunSize * 4.0) * 0.55;
    float core = pow(s, 2000.0) * 0.8;
    float band = exp(-abs(e) * 14.0) * (0.25 + 0.75 * s * s) * 0.28;
    col += uSunColor * uSunStrength * (halo + glow + band + core) * (1.0 - below);
    col += uSunColor * smoothstep(0.99986, 0.99993, s) * uDisc * (1.0 - below);

    // Nubes alisias del Caribe: láminas 3:2 sin deformación en 2 planos de paralaje (respaldo procedural mientras cargan)
    float az = atan(d.z, d.x);
    float el = asin(clamp(e, -1.0, 1.0));
    vec3 sDir = normalize(uSunDir);
    float sunAz = atan(sDir.z, sDir.x);
    float sunEl = asin(clamp(dot(sDir, uHorizonN), -1.0, 1.0));
    float night = clamp(uStars, 0.0, 1.0);
    float day = smoothstep(-0.08, 0.28, sunEl) * (1.0 - night * 0.85);
    float golden = smoothstep(-0.12, 0.02, sunEl) * (1.0 - smoothstep(0.08, 0.36, sunEl)) * (1.0 - night * 0.75);
    float toSun = 0.5 + 0.5 * cos(lsWrap(az - sunAz));
    vec4 lt = vec4(toSun, day, golden, night);
    vec3 hazeCol = mix(uHorizon, uLow, 0.26);

    if (uCloudReady > 0.5 && el > -0.02 && el < 0.62) {
      col = lsCloudPlane(col, az, el, 20.0, 0.0011, 0.020, 0.055, 0.125, 0.055, 1.0,  7.0, lt, uSunColor, hazeCol);
      col = lsCloudPlane(col, az, el, 11.0, 0.0024, 0.055, 0.115, 0.210, 0.105, 0.0, 61.0, lt, uSunColor, hazeCol);
    } else {
      float cloudV = clamp((e - 0.02) / (0.58 - 0.02), 0.0, 1.0);
      float cloudBand = smoothstep(0.02, 0.075, e) * (1.0 - smoothstep(0.46, 0.58, e)) * (1.0 - below);
      if (cloudBand > 0.001) {
        float dayFactor = clamp(1.0 - uStars * 0.78, 0.22, 1.0);
        vec3 topCol = mix(mix(uZenith, uHorizon, 0.62), mix(uHorizon, vec3(1.0), 0.68), dayFactor);
        vec3 bellyCol = mix(mix(uLow, uZenith, 0.55), mix(uZenith, uHorizon, 0.55), dayFactor);
        vec2 cp = vec2((u + uTime * 0.0005) * 10.0, cloudV * 4.5);
        float wisp = vnoise(cp) * 0.65 + vnoise(cp * 2.1 + vec2(3.7, 1.9)) * 0.35;
        float pMask = smoothstep(0.52, 0.84, wisp) * cloudBand;
        vec3 cloudCol = mix(bellyCol, topCol, smoothstep(0.2, 0.85, cloudV * 0.7 + wisp * 0.3));
        col = mix(col, cloudCol, pMask * mix(0.12, 0.26, dayFactor));
      }
    }

    // Agua del Magdalena: reflejo turquesa/dorado del cielo vivo + estela solar
    float sunU = atan(uSunDir.x, uSunDir.z) / 6.2831853 + 0.5;
    float du = abs(fract(u - sunU + 0.5) - 0.5);
    float waterBand = smoothstep(-0.048, -0.010, e) * smoothstep(0.002, -0.002, e);
    float waveA = sin(e * 860.0 + uTime * 1.35 + sin(u * 240.0 + uTime * 0.3) * 2.2);
    float waveB = sin(e * 1420.0 - uTime * 0.95 + cos(u * 380.0) * 1.6);
    float shimmer = 0.52 + 0.30 * waveA + 0.18 * waveB;
    float depthT = clamp((-e) / 0.045, 0.0, 1.0);
    vec3 skyReflect = mix(uHorizon * 0.92, mix(uZenith, uHorizon, 0.45) * 0.85, depthT);
    vec3 rippleTint = mix(skyReflect, uHorizon * 1.05, shimmer * 0.35);
    col = mix(col, rippleTint, uWater * waterBand * 0.78);
    float broadGlint = exp(-du * 12.0) * (0.4 + 0.6 * shimmer) * 0.24;
    float tightGlint = exp(-du * 42.0) * pow(max(shimmer, 0.0), 1.6) * 0.68;
    col += uSunColor * uSunStrength * uWater * waterBand * (broadGlint + tightGlint);

    // Horizonte costero y palmas reales caribeñas proyectadas a escala esférica exacta 1:1 (cero estiramiento)
    if (el > -0.03 && el < 0.28) {
      if (uHorizonReady > 0.5) {
        col = lsHorizon(col, az, el, lt, uSunColor, hazeCol);
      }
      if (uPalmsReady > 0.5 && uPalms > 0.01) {
        col = lsPalms(col, az, el, lt, uSunColor, sunAz, hazeCol);
      }
    }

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

  /* ---------- Cielo: una esfera con degradado, resplandor, nubes y siluetas ---------- */
  const dummyTex = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  dummyTex.needsUpdate = true;
  const loadedTextures = [];
  let disposed = false;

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
    uCloudTex: { value: dummyTex },
    uCloudReady: { value: 0 },
    uHorizonTex: { value: dummyTex },
    uHorizonReady: { value: 0 },
    uPalmsTex: { value: dummyTex },
    uPalmsReady: { value: 0 },
    uPalmsTexB: { value: dummyTex },
    uPalmsBReady: { value: 0 },
    uHorizonN: { value: new THREE.Vector3(0, 1, 0) },
    uTime: { value: 0 },
  };

  function loadOptionalLayer(url, texUniform, readyUniform) {
    if (typeof window === "undefined" || !THREE.TextureLoader) return;
    const loader = new THREE.TextureLoader();
    loader.load(
      url,
      (tex) => {
        if (disposed) { tex.dispose(); return; }
        tex.wrapS = THREE.ClampToEdgeWrapping;
        tex.wrapT = THREE.ClampToEdgeWrapping;
        tex.premultiplyAlpha = false;
        tex.minFilter = THREE.LinearMipmapLinearFilter;
        tex.magFilter = THREE.LinearFilter;
        tex.generateMipmaps = true;
        const maxAniso = renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy
          ? Math.min(8, renderer.capabilities.getMaxAnisotropy())
          : 1;
        tex.anisotropy = maxAniso;
        if ("colorSpace" in tex && THREE.SRGBColorSpace !== undefined) {
          tex.colorSpace = THREE.SRGBColorSpace;
        }
        tex.needsUpdate = true;
        loadedTextures.push(tex);
        texUniform.value = tex;
        readyUniform.value = 1;
      },
      undefined,
      () => { /* capa opcional: el cielo procedural funciona sin textura */ }
    );
  }
  loadOptionalLayer("./assets/caribbean-clouds.png?v=20261206f", skyUniforms.uCloudTex, skyUniforms.uCloudReady);
  loadOptionalLayer("./assets/barranquilla-horizon.png?v=20261206f", skyUniforms.uHorizonTex, skyUniforms.uHorizonReady);
  loadOptionalLayer("./assets/barranquilla-palms.png?v=20261206f", skyUniforms.uPalmsTex, skyUniforms.uPalmsReady);
  loadOptionalLayer("./assets/barranquilla-palms-b.png?v=20261206f", skyUniforms.uPalmsTexB, skyUniforms.uPalmsBReady);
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
    uniforms: {
      uLow: skyUniforms.uLow,
      uHorizon: skyUniforms.uHorizon,
      uInner: { value: groundR * 0.72 },
      uOuter: { value: groundR * 0.99 },
    },
    vertexShader: /* glsl */ `
      varying float vR;
      void main() {
        vR = length(position.xy);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uLow, uHorizon;
      uniform float uInner, uOuter;
      varying float vR;
      void main() {
        vec3 mist = mix(uHorizon, uLow, 0.48);
        gl_FragColor = vec4(mist, smoothstep(uInner, uOuter, vR));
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
    disposed = true;
    scene.remove(sky);
    scene.remove(skirt);
    scene.remove(points);
    skyGeo.dispose();
    skyMat.dispose();
    skirtGeo.dispose();
    skirtMat.dispose();
    pGeo.dispose();
    pMat.dispose();
    dummyTex.dispose();
    for (const tex of loadedTextures) tex.dispose();
    loadedTextures.length = 0;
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
