/* ============================================================
   Barranquilla · Arquitectura del tiempo — El recorrido
   Recorrido narrativo guiado · Three.js local (vendor/) · sin build
   ============================================================ */

import { FOCUSES, STOPS_GEO, MAP_ROUTE_LEGS } from "./highlights.js?v=20261206f";

/* Módulos Three.js se cargan dinámicamente (ver bootstrap al final):
   si falla WebGL o la carga, la parte narrativa sigue funcionando sin escena. */
let THREE = null;
let GLTFLoaderClass = null;
let OrbitControlsClass = null;
let MeshoptDecoderLib = null;     // descompresión de las copias web
let RoomEnvironmentClass = null;  // luz ambiental suave (opcional)

/* ------------------------------------------------------------
   DATOS — 13 paradas en orden cronológico
   ------------------------------------------------------------ */

const ACTS = {
  rio: "Acto I · El río y el riel",
  estado: "Acto II · La puerta del Estado",
  deco: "Acto III · Vértigo déco",
  institucional: "Acto IV · La ciudad institucional",
};

const ACT_NUMS = {
  [ACTS.rio]: "I",
  [ACTS.estado]: "II",
  [ACTS.deco]: "III",
  [ACTS.institucional]: "IV",
};

const STOPS = [
  {
    slug: "estacion-montoya",
    name: "Estación Montoya",
    act: ACTS.rio,
    year: "1871",
    short: "1871",
    chips: ["Ladrillo claro", "Hierro forjado inglés", "Restaurada en 1999"],
    paras: [
      "Antes del avión existió el riel. El Ferrocarril de Bolívar —de los primeros del país— ató a Barranquilla con el mar, y esta estación fue el rito del viaje: reloj, andén, silbato, equipajes con etiquetas de ultramar.",
      "Por sus puertas entraron máquinas, tipografías y modas; por ellas salió el café del Magdalena Grande. Cuando el tren calló, en 1940, el edificio quedó como un animal varado junto al río. Hoy es casa de la cultura: todavía conecta, solo que con recuerdos.",
    ],
  },
  {
    slug: "iglesia-san-nicolas",
    name: "Iglesia de San Nicolás",
    act: ACTS.rio,
    year: "Finales del siglo XIX",
    short: "s. XIX",
    chips: ["Nave única", "Dos torres de reloj", "Barrio San Nicolás"],
    paras: [
      "Antes de los planos de urbanización, los barrios se ordenaban alrededor de una plaza y una parroquia. San Nicolás es esa geografía hecha piedra: un campanario que organiza calles, procesiones que marcan el calendario.",
      "Su imagen neogótica —nave única, muros gruesos contra el sol, torres de reloj— preside uno de los barrios más vivos de la ciudad, cuna de talleres, tiendas y Carnaval. Leer la iglesia sin su barrio sería leer solo la portada del libro.",
    ],
  },
  {
    slug: "antigua-aduana",
    name: "Antigua Aduana",
    act: ACTS.estado,
    year: "1919 – 1921",
    short: "1919",
    chips: ["Leslie O. Arbouin", "Monumento nacional 1984"],
    paras: [
      "Barranquilla era un mostrador sobre el Magdalena, y la Aduana ordenaba ese caos fértil: aquí se pesaba, se sellaba y se tasaba todo lo que subía desde Bocas de Ceniza.",
      "Su fachada neoclásica —arcadas, simetría, frontón— no era vanidad: era el Estado plantado frente al agua. Restaurada hace décadas, cambió de oficio sin cambiar de vocación: la misma puerta que registraba mercancías hoy recibe visitantes. Cambió el sello, no la función de umbral.",
    ],
  },
  {
    slug: "banco-dugand",
    name: "Edificio Banco Dugand",
    act: ACTS.estado,
    year: "1920 – 1922",
    short: "1920",
    chips: ["Leslie Arbouin", "Monumento nacional 1996", "Restaurado 2016–2020"],
    paras: [
      "Los bancos de entonces querían parecer indestructibles, y el Dugand lo dijo en lenguaje clásico: una columnata monumental de capiteles corintios que aún sostiene su frontis sobre la calle.",
      "Lo dibujó Leslie Arbouin —el mismo trazo de la Aduana— y duró poco como banco: liquidada la casa en 1925, pasó a Telecom y quedó décadas escondido tras el comercio informal. Restaurado entre 2016 y 2020, espera un uso a su altura. Su lección material: la confianza también se construye con órdenes clásicos.",
    ],
  },
  {
    slug: "hotel-el-prado",
    name: "Hotel El Prado",
    act: ACTS.deco,
    year: "1930",
    short: "1930",
    chips: ["Burdette Higgins", "Barrio-jardín El Prado"],
    paras: [
      "El Prado no fue solo un barrio: fue una idea importada y aclimatada. Su hotel fue la vitrina de esa idea: alas extendidas alrededor de una piscina que se volvió leyenda urbana.",
      "Allí se negociaba, se celebraba y se estrenaba la modernidad doméstica: hielo, ventilación cruzada, automóviles bajo la marquesina. Enseñó que el clima no se combate con muros gruesos sino con sombra, aire y agua. Esa lección sigue siendo la arquitectura más sensata del Caribe.",
    ],
  },
  {
    slug: "estadio-romelio-martinez",
    name: "Estadio Romelio Martínez",
    act: ACTS.deco,
    year: "1934",
    short: "1934",
    chips: ["Art déco deportivo", "Remodelado en la década de 2010"],
    paras: [
      "En 1934 la ciudad se dio un escenario para su nueva religión laica: el fútbol. No eran solo graderías: era arquitectura cívica con aletas déco y torres de acceso como proas.",
      "Aquí Barranquilla ensayó la multitud moderna: tribunas que separaban y reunían, radios que narraban, domingos que se volvían calendario. Las remodelaciones cambiaron su piel. Los gritos, no.",
    ],
  },
  {
    slug: "cine-rex",
    name: "Teatro Rex",
    act: ACTS.deco,
    year: "7 de febrero de 1935",
    short: "1935",
    chips: ["Manuel Carrerá", "Mirador curvo esquinero"],
    paras: [
      "El Rex llevó al centro una experiencia técnica y colectiva: refrigeración, acústica, cine sonoro. Ir al cine era una manera de tocar el futuro con las manos.",
      "Su torre-fachada de aletas verticales sigue en pie, discutida como toda supervivencia. Su pregunta sigue abierta: ¿qué significa que un edificio permanezca cuando su vida pública ya se transformó?",
    ],
  },
  {
    slug: "edificio-scadta",
    name: "Edificio Scadta",
    act: ACTS.deco,
    year: "1935",
    short: "1935",
    chips: ["Manuel Carrerá", "Streamline déco"],
    paras: [
      "En 1919 Barranquilla vio despegar algo más que aviones: vio una idea —que la distancia era negociable. SCADTA hizo del río una pista y de la ciudad la primera capital aerocomercial de América.",
      "Su sede debía parecerse a esa promesa: esquinas curvas como fuselajes, bandas horizontales como estelas. El streamline no era moda aquí: era retrato de una empresa que llevaba correo al interior del país antes de que existieran las carreteras.",
    ],
  },
  {
    slug: "intendencia-fluvial",
    name: "Intendencia Fluvial",
    act: ACTS.deco,
    year: "1935",
    short: "1935",
    chips: ["Galerías al río", "Sede de Cultura, Patrimonio y Turismo"],
    paras: [
      "Si la Aduana era la caja del puerto, la Intendencia era su cerebro operativo: allí se registraban embarcaciones, se ordenaban atraques, se medía el río como se mide a un socio impredecible.",
      "Su arquitectura era la de un trabajo continuo: galerías sombreadas para mirar el agua sin quemarse. Hoy administra otra cosa: es sede de la Secretaría de Cultura. El edificio sigue vigilando el río, solo que ahora vigila memoria.",
    ],
  },
  {
    slug: "teatro-colon",
    name: "Teatro Colón",
    act: ACTS.deco,
    year: "Diseñado en 1937 · construido hacia 1942",
    short: "1937",
    chips: ["Manuel Carrerá", "Fachada que evoca carabelas"],
    paras: [
      "Los teatros fueron las primeras pantallas grandes de la ciudad. En el Colón, Barranquilla ensayó su cosmopolitismo: ópera llegada en vapor, cine mudo con pianista, galas donde se estrenaba vestido y opinión.",
      "Manuel Carrerá dibujó una fachada de planos angulosos que evoca carabelas, con torre-lámpara lateral. La sala ordenaba la sociedad en plateas y palcos; la calle la democratizaba: a la salida, todos comentaban la misma función bajo los faroles del Paseo.",
    ],
  },
  {
    slug: "edificio-garcia",
    name: "Edificio García",
    act: ACTS.deco,
    year: "c. 1939",
    short: "c.39",
    chips: ["Ícono del Paseo Bolívar", "Maqueta interpretativa"],
    paras: [
      "Cuando la ciudad se descubrió moderna quiso edificios a la altura del vértigo. El García respondió con geometría: torre esquinera escalonada, aletas que aceleran la mirada hacia arriba, marquesina que anuncia el comercio como espectáculo.",
      "El déco local no copiaba a Miami: traducía el optimismo de un puerto que se sabía conectado con el mundo. Es de los pocos edificios que la memoria colectiva dibuja de silueta, sin necesidad de fotografía.",
    ],
  },
  {
    slug: "bellas-artes",
    name: "Palacio de Bellas Artes",
    act: ACTS.institucional,
    year: "Mediados del siglo XX",
    short: "s. XX",
    chips: ["Neocolonial revival", "Registro parcialmente abierto"],
    paras: [
      "A mitad de siglo, Barranquilla decidió que la cultura también era infraestructura. Bellas Artes materializó la apuesta con el lenguaje académico de El Prado: pórtico columnado, arquerías que filtran la luz, teja contra el sol.",
      "No era un templo del arte elevado sobre la calle: era un taller abierto, con patios donde se secaban lienzos y pasillos donde sonaban escalas. Generaciones de artistas costeños se formaron bajo sus arcadas.",
    ],
  },
  {
    slug: "caja-agraria",
    name: "Edificio de la Caja Agraria",
    act: ACTS.institucional,
    year: "Concurso premiado en 1961",
    short: "1961",
    chips: ["Fernando Martínez Sanabria", "Maqueta evocativa"],
    paras: [
      "La ciudad-puerto también prestaba dinero al campo. La Caja Agraria puso rostro financiero al Magdalena rural, y lo dijo en vertical: zócalo público de ventanillas, torre de oficinas, quiebrasoles que filtran el sol de la tarde como persianas.",
      "El modernismo creía en la solidez: concreto que promete estabilidad a quien trae la cosecha. Con las crisis, el edificio cambió de manos y de nombre varias veces. Queda la lección material: la confianza también se construye con losas.",
    ],
  },
];

const VISITED_KEY = "adt:visitadas";
const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function autoplayDurationFor(i) {
  const stop = STOPS[i];
  if (!stop) return 26000;
  const words = stop.paras.join(" ").trim().split(/\s+/).length;
  // ~170 palabras/min (~2,8 pal/s) + respiro para observar la maqueta
  return Math.max(24000, Math.round((words / 2.8 + 4) * 1000));
}

function readVisited() {
  const valid = new Set(STOPS.map((s) => s.slug));
  try {
    const raw = JSON.parse(sessionStorage.getItem(VISITED_KEY) || "[]");
    if (Array.isArray(raw)) return new Set(raw.filter((s) => valid.has(s)));
  } catch { /* almacenamiento privado */ }
  return new Set();
}
function writeVisited(set) {
  try { sessionStorage.setItem(VISITED_KEY, JSON.stringify([...set])); } catch { /* ignorar */ }
}

/* ------------------------------------------------------------
   ESTADO DE NAVEGACIÓN
   ------------------------------------------------------------ */

let index = -1;            // parada actual
let travelDir = 1;         // 1 adelante, -1 atrás (dirección del paso de época)
let swapTimer = null;      // temporizador de cambio de panel (interrumpible)
let endcardTimer = null;   // temporizador de cierre suave del epílogo
let indexSheetTimer = null;
let cityMapTimer = null;
let playTimer = null;
let playElapsed = 0;       // milisegundos acumulados en la parada actual
let playLastTick = 0;
let panelHovering = false; // pausa el avance automático mientras se lee con el puntero
let hasOrbited = false;    // registra el giro manual del modelo 3D
let gestureHintDismissed = false;
let activeFocusId = null;  // enfoque arquitectónico activo (highlights.js)
let focusGoal = null;      // { pos: Vector3, target: Vector3, restoreAuto: boolean }
const visited = readVisited();

const $ = (id) => document.getElementById(id);
const panel = $("panel");
const intro = $("intro");
const endcard = $("endcard");
const stopIndexEl = $("stop-index");
const cityMapEl = $("city-map");
const topBar = $("top-bar");
const ui = $("ui");

document.body.dataset.mobileMode = "story";
document.body.dataset.modelReady = "true";

// La portada es modal: la interfaz narrativa y la barra superior no participan del foco hasta entrar.
topBar.inert = true;
ui.inert = true;
$("btn-start").focus();

function isEndcardOpen() {
  return !endcard.hidden && endcard.classList.contains("open");
}
function isStopIndexOpen() {
  return Boolean(stopIndexEl && !stopIndexEl.hidden && stopIndexEl.classList.contains("open"));
}
function isCityMapOpen() {
  return Boolean(cityMapEl && !cityMapEl.hidden && cityMapEl.classList.contains("open"));
}
function syncModalInert() {
  const blocked = !intro.classList.contains("gone") || isEndcardOpen() || isStopIndexOpen();
  topBar.inert = blocked;
  ui.inert = blocked;
  document.body.classList.toggle("on-intro", !intro.classList.contains("gone"));
}
syncModalInert();

/* ------------------------------------------------------------
   UI — render de parada, timeline, índice y contadores
   ------------------------------------------------------------ */

const CONTINUERS = new Set(["de", "del", "el", "la", "los", "las", "un", "una", "en", "su", "al", "y", "a"]);

function formatLeadIn(text) {
  const words = text.split(" ");
  if (words.length < 4) return text;
  let count = 2;
  const w1 = words[0].toLowerCase().replace(/[.,:;—–¿¡?]/g, "");
  const w2 = words[1].toLowerCase().replace(/[.,:;—–¿¡?]/g, "");
  const stopsAt2 = /[.,:;—–]$/.test(words[1]);
  if (!stopsAt2 && (CONTINUERS.has(w2) || (words[0].length + words[1].length < 8 && w1 !== "en" && w1 !== "el" && w1 !== "la"))) {
    count = 3;
    const w3 = words[2].toLowerCase().replace(/[.,:;—–¿¡?]/g, "");
    if (!/[.,:;—–]$/.test(words[2]) && CONTINUERS.has(w3)) count = 4;
  }
  const head = words.slice(0, count).join(" ");
  const rest = words.slice(count).join(" ");
  return `<span class="lead-in">${head}</span> ${rest}`;
}

function syncNavButtons(i) {
  $("btn-prev").disabled = i <= 0;
  const nxt = $("btn-next");
  nxt.disabled = false;
  const esUltima = i === STOPS.length - 1;
  nxt.classList.toggle("final", esUltima);
  const label = esUltima ? "Terminar y ver el epílogo" : "Parada siguiente";
  nxt.setAttribute("aria-label", label);
  nxt.title = label;
  const nextText = $("next-label");
  if (nextText) nextText.textContent = esUltima ? "Epílogo" : "";
}

function syncPanelOverflow() {
  const hasOverflow = panel.scrollHeight > panel.clientHeight + 8;
  const atEnd = panel.scrollTop + panel.clientHeight >= panel.scrollHeight - 8;
  panel.classList.toggle("has-overflow", hasOverflow);
  panel.classList.toggle("at-end", !hasOverflow || atEnd);
}

function renderStop(i) {
  const s = STOPS[i];
  $("stop-act").textContent = s.act;
  $("stop-counter").textContent =
    String(i + 1).padStart(2, "0") + " / " + String(STOPS.length).padStart(2, "0");
  $("stop-year").textContent = s.year;
  $("stop-name").textContent = s.name;
  $("stop-body").innerHTML = s.paras
    .map((p, idx) => `<p>${idx === 0 ? formatLeadIn(p) : p}</p>`)
    .join("");
  $("stop-chips").innerHTML = s.chips.map((c) => `<span>${c}</span>`).join("");
  renderFocuses(s.slug);
  syncNavButtons(i);
}

/* ---------- Enfoques arquitectónicos 3D ---------- */
function syncFocusButtons() {
  const box = $("stop-focuses");
  if (!box) return;
  box.querySelectorAll(".focus-btn").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(btn.dataset.focusId === activeFocusId));
  });
}

function clearFocus(opts = {}) {
  activeFocusId = null;
  const noteEl = $("focus-note");
  if (noteEl) {
    noteEl.textContent = "";
    noteEl.hidden = true;
  }
  syncFocusButtons();
  if (opts.glide && camera && controls && webglOK && THREE) {
    const defaultTarget = new THREE.Vector3(0, camGoal.targetY, 0);
    const offset = new THREE.Vector3(5.4, 3.4, 7)
      .normalize()
      .multiplyScalar(camGoal.dist);
    const defaultPos = defaultTarget.clone().add(offset);
    if (REDUCED) {
      focusGoal = null;
      controls.target.copy(defaultTarget);
      camera.position.copy(defaultPos);
      controls.update();
    } else {
      focusGoal = { pos: defaultPos, target: defaultTarget, restoreAuto: !REDUCED };
    }
  } else {
    focusGoal = null;
  }
}

function toggleFocus(focus) {
  if (activeFocusId === focus.id) {
    clearFocus({ glide: true });
    requestAnimationFrame(syncPanelOverflow);
    return;
  }
  activeFocusId = focus.id;
  syncFocusButtons();
  const noteEl = $("focus-note");
  if (noteEl) {
    noteEl.textContent = focus.note;
    noteEl.hidden = false;
  }
  requestAnimationFrame(syncPanelOverflow);
  if (camera && controls && webglOK && THREE) {
    clearTimeout(resumeTimer);
    controls.autoRotate = false;
    const goalPos = new THREE.Vector3(...focus.pos);
    const goalTarget = new THREE.Vector3(...focus.target);
    if (REDUCED) {
      focusGoal = null;
      controls.target.copy(goalTarget);
      camera.position.copy(goalPos);
      controls.update();
    } else {
      focusGoal = { pos: goalPos, target: goalTarget, restoreAuto: false };
    }
  }
}

function renderFocuses(slug) {
  const box = $("stop-focuses");
  if (!box) return;
  clearFocus({ glide: false });
  box.innerHTML = "";
  const list = FOCUSES[slug] || [];
  list.forEach((f) => {
    const btn = document.createElement("button");
    btn.className = "focus-btn";
    btn.type = "button";
    btn.dataset.focusId = f.id;
    btn.setAttribute("aria-pressed", "false");
    btn.innerHTML =
      `<svg class="ico" viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="4.5" stroke="currentColor" stroke-width="1.5"/><path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>` +
      `<span>${f.label}</span>`;
    btn.addEventListener("click", () => {
      toggleFocus(f);
      unlockMusic();
    });
    box.appendChild(btn);
  });
}

function syncGestureHint() {
  const el = $("model-gesture-hint");
  if (!el) return;
  const modelReady = webglOK && document.body.dataset.modelReady !== "false";
  const show =
    modelReady &&
    document.body.dataset.mobileMode === "model" &&
    !hasOrbited &&
    !gestureHintDismissed;
  el.hidden = !show;
}

function syncRecenterVisibility() {
  const btn = $("btn-recenter");
  if (btn) {
    const modelReady = webglOK && document.body.dataset.modelReady !== "false";
    btn.hidden = !(modelReady && hasOrbited);
  }
  syncGestureHint();
}

function setMobileMode(mode) {
  const modelMode = mode === "model";
  document.body.dataset.mobileMode = modelMode ? "model" : "story";
  $("btn-mobile-mode").setAttribute("aria-pressed", String(modelMode));
  $("btn-mobile-mode").textContent = modelMode ? "Leer historia" : "Ver modelo";
  if (camera) {
    updateViewOffset();
    camera.updateProjectionMatrix();
    applyFraming();
    if (REDUCED && !userInteracting) resetView();
  }
  syncRecenterVisibility();
  requestAnimationFrame(syncPanelOverflow);
}

function showStageFallback(title, copy, canRetry) {
  const box = $("stage-fallback");
  if (!box) return;
  $("stage-fallback-title").textContent = title;
  $("stage-fallback-copy").textContent = copy;
  $("btn-retry-model").hidden = !canRetry;
  box.hidden = false;
}
function hideStageFallback() {
  const box = $("stage-fallback");
  if (box) box.hidden = true;
}

function buildTimeline() {
  const tl = $("timeline");
  tl.innerHTML = "";
  STOPS.forEach((s, i) => {
    const b = document.createElement("button");
    b.className = "tl-dot";
    b.id = "tab-" + s.slug;
    b.type = "button";
    b.setAttribute("role", "tab");
    b.setAttribute("aria-controls", "panel");
    b.setAttribute("tabindex", i === 0 ? "0" : "-1");
    b.setAttribute("aria-label", `${i + 1}. ${s.name}, ${s.year}`);
    const actStart = i > 0 && STOPS[i - 1].act !== s.act;
    if (actStart) b.classList.add("act-start");
    if (i === 0) b.classList.add("act-first");
    const actMark = i === 0 || actStart
      ? `<span class="tl-act" aria-hidden="true">${ACT_NUMS[s.act] || ""}</span>`
      : "";
    b.innerHTML =
      actMark +
      `<span class="tl-year">${s.short}</span>` +
      `<span class="tl-tip" aria-hidden="true"><b>${s.short}</b> ${s.name}</span>`;
    b.addEventListener("click", () => go(i));
    tl.appendChild(b);
  });

  tl.addEventListener("keydown", (e) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    e.stopPropagation();
    const cur = index >= 0 ? index : 0;
    let target = cur;
    if (e.key === "ArrowRight") target = Math.min(STOPS.length - 1, cur + 1);
    else if (e.key === "ArrowLeft") target = Math.max(0, cur - 1);
    else if (e.key === "Home") target = 0;
    else if (e.key === "End") target = STOPS.length - 1;
    go(target);
    unlockMusic();
    if (tl.children[target]) tl.children[target].focus();
  });
}

function buildStopIndex() {
  const list = $("stop-index-list");
  if (!list) return;
  list.innerHTML = "";
  let currentAct = null;
  STOPS.forEach((s, i) => {
    if (s.act !== currentAct) {
      currentAct = s.act;
      const h = document.createElement("h3");
      h.className = "index-act";
      h.textContent = s.act;
      list.appendChild(h);
    }
    const b = document.createElement("button");
    b.className = "index-item";
    b.type = "button";
    b.dataset.index = String(i);
    b.innerHTML =
      `<span class="index-num">${String(i + 1).padStart(2, "0")}</span>` +
      `<span class="index-name">${s.name}</span>` +
      `<span class="index-check" aria-hidden="true"></span>` +
      `<span class="sr-only index-sr"></span>` +
      `<span class="index-year">${s.short}</span>`;
    b.addEventListener("click", () => {
      hideStopIndex();
      go(i);
      unlockMusic();
    });
    list.appendChild(b);
  });
}

function syncStopIndex() {
  const list = $("stop-index-list");
  if (!list) return;
  list.querySelectorAll(".index-item").forEach((btn) => {
    const i = Number(btn.dataset.index);
    const active = i === index;
    const seen = visited.has(STOPS[i].slug);
    btn.toggleAttribute("aria-current", active);
    if (active) btn.setAttribute("aria-current", "true");
    btn.classList.toggle("active", active);
    btn.classList.toggle("visited", seen);
    const sr = btn.querySelector(".index-sr");
    if (sr) sr.textContent = seen && !active ? " (visitada)" : "";
  });
}

function syncIndexOverflow() {
  const sheet = stopIndexEl && stopIndexEl.querySelector(".index-sheet");
  if (!sheet) return;
  const hasOverflow = sheet.scrollHeight > sheet.clientHeight + 6;
  const atEnd = sheet.scrollTop + sheet.clientHeight >= sheet.scrollHeight - 8;
  sheet.classList.toggle("has-overflow", hasOverflow);
  sheet.classList.toggle("at-end", !hasOverflow || atEnd);
}

function openStopIndex() {
  if (!stopIndexEl) return;
  stopPlay();
  hideCityMap();
  clearTimeout(indexSheetTimer);
  syncStopIndex();
  stopIndexEl.hidden = false;
  void stopIndexEl.offsetWidth;
  stopIndexEl.classList.add("open");
  $("btn-index").setAttribute("aria-expanded", "true");
  syncModalInert();
  requestAnimationFrame(() => {
    syncIndexOverflow();
    const active = stopIndexEl.querySelector(".index-item.active");
    (active || $("btn-index-close")).focus();
  });
}

function hideStopIndex(opts = {}) {
  if (!stopIndexEl || stopIndexEl.hidden) return;
  stopIndexEl.classList.remove("open");
  $("btn-index").setAttribute("aria-expanded", "false");
  syncModalInert();
  if (opts.restoreFocus) $("btn-index").focus();
  clearTimeout(indexSheetTimer);
  indexSheetTimer = setTimeout(() => {
    stopIndexEl.hidden = true;
    indexSheetTimer = null;
  }, REDUCED ? 160 : 260);
}

/* ---------- Mapa cronológico de Barranquilla (SVG) ---------- */
function formatApproxCoords(geo) {
  const ns = geo.lat >= 0 ? "N" : "S";
  const ew = geo.lon >= 0 ? "E" : "O";
  return `Coord. aprox. ${Math.abs(geo.lat).toFixed(2)}° ${ns}, ${Math.abs(geo.lon).toFixed(2)}° ${ew}`;
}

function updateMapReadout(i) {
  const s = STOPS[i];
  if (!s) return;
  const geo = STOPS_GEO[s.slug];
  const nameEl = $("map-readout-name");
  const yearEl = $("map-readout-year");
  const zoneEl = $("map-readout-zone");
  const coordsEl = $("map-readout-coords");
  if (nameEl) nameEl.textContent = `${String(i + 1).padStart(2, "0")} · ${s.name}`;
  if (yearEl) yearEl.textContent = s.short;
  if (zoneEl && geo) zoneEl.textContent = geo.zone;
  if (coordsEl && geo) coordsEl.textContent = formatApproxCoords(geo);
}

function buildRoutePoints(legCount) {
  if (legCount <= 0) return "";
  const count = Math.min(legCount, MAP_ROUTE_LEGS.length);
  const pts = [];
  for (let k = 0; k < count; k++) {
    const leg = MAP_ROUTE_LEGS[k];
    if (!leg || leg.length === 0) continue;
    const startIdx =
      pts.length > 0 &&
      pts[pts.length - 1][0] === leg[0][0] &&
      pts[pts.length - 1][1] === leg[0][1]
        ? 1
        : 0;
    for (let j = startIdx; j < leg.length; j++) {
      pts.push(leg[j]);
    }
  }
  return pts.map(([x, y]) => `${x},${y}`).join(" ");
}

function buildCityMap() {
  const stopsLayer = $("map-stops");
  const trailAll = $("map-trail-all");
  if (!stopsLayer) return;
  const svgNS = "http://www.w3.org/2000/svg";
  stopsLayer.innerHTML = "";

  STOPS.forEach((s, i) => {
    const geo = STOPS_GEO[s.slug];
    if (!geo) return;

    const g = document.createElementNS(svgNS, "g");
    g.setAttribute("class", "map-stop");
    g.setAttribute("role", "button");
    g.setAttribute("tabindex", "0");
    g.dataset.index = String(i);
    g.setAttribute("aria-label", `${i + 1}. ${s.name} (${s.short}), ${geo.zone}`);

    const hit = document.createElementNS(svgNS, "circle");
    hit.setAttribute("class", "map-hit");
    hit.setAttribute("cx", String(geo.x));
    hit.setAttribute("cy", String(geo.y));
    hit.setAttribute("r", "18");
    hit.setAttribute("fill", "transparent");

    const ring = document.createElementNS(svgNS, "circle");
    ring.setAttribute("class", "map-ring");
    ring.setAttribute("cx", String(geo.x));
    ring.setAttribute("cy", String(geo.y));
    ring.setAttribute("r", "12");

    const dot = document.createElementNS(svgNS, "circle");
    dot.setAttribute("class", "map-dot");
    dot.setAttribute("cx", String(geo.x));
    dot.setAttribute("cy", String(geo.y));
    dot.setAttribute("r", "5.5");

    g.appendChild(hit);
    g.appendChild(ring);
    g.appendChild(dot);

    const selectStop = () => {
      hideCityMap();
      go(i);
      unlockMusic();
    };
    g.addEventListener("click", selectStop);
    g.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        selectStop();
      }
    });
    g.addEventListener("pointerenter", () => updateMapReadout(i));
    g.addEventListener("focus", () => updateMapReadout(i));
    g.addEventListener("pointerleave", () => {
      if (index >= 0) updateMapReadout(index);
    });
    g.addEventListener("blur", () => {
      if (index >= 0) updateMapReadout(index);
    });

    stopsLayer.appendChild(g);
  });

  if (trailAll) trailAll.setAttribute("points", buildRoutePoints(MAP_ROUTE_LEGS.length));
}

function syncCityMap() {
  const stopsLayer = $("map-stops");
  const trailDone = $("map-trail-done");
  const cur = index >= 0 ? index : 0;
  if (stopsLayer) {
    stopsLayer.querySelectorAll(".map-stop").forEach((g) => {
      const i = Number(g.dataset.index);
      const active = i === cur;
      g.classList.toggle("active", active);
      g.classList.toggle("done", i < cur);
      const dot = g.querySelector(".map-dot");
      if (dot) dot.setAttribute("r", active ? "7" : "5.5");
      if (active) g.setAttribute("aria-current", "location");
      else g.removeAttribute("aria-current");
    });
  }
  if (trailDone) {
    trailDone.setAttribute("points", buildRoutePoints(cur));
  }
  updateMapReadout(cur);
}

function openCityMap() {
  if (!cityMapEl) return;
  stopPlay();
  hideStopIndex();
  clearTimeout(cityMapTimer);
  syncCityMap();
  cityMapEl.hidden = false;
  void cityMapEl.offsetWidth;
  cityMapEl.classList.add("open");
  if ($("btn-map")) $("btn-map").setAttribute("aria-expanded", "true");
  if ($("btn-map-mobile")) $("btn-map-mobile").setAttribute("aria-expanded", "true");
  requestAnimationFrame(() => {
    const active = cityMapEl.querySelector(".map-stop.active");
    (active || $("btn-map-close")).focus();
  });
}

function hideCityMap(opts = {}) {
  if (!cityMapEl || cityMapEl.hidden) return;
  cityMapEl.classList.remove("open");
  if ($("btn-map")) $("btn-map").setAttribute("aria-expanded", "false");
  if ($("btn-map-mobile")) $("btn-map-mobile").setAttribute("aria-expanded", "false");
  if (opts.restoreFocus) {
    const deskBtn = $("btn-map");
    if (deskBtn && deskBtn.offsetParent !== null) deskBtn.focus();
    else if ($("btn-index")) $("btn-index").focus();
  }
  clearTimeout(cityMapTimer);
  cityMapTimer = setTimeout(() => {
    cityMapEl.hidden = true;
    cityMapTimer = null;
  }, REDUCED ? 140 : 220);
}

function syncTimeline() {
  const tl = $("timeline");
  [...tl.children].forEach((d, i) => {
    const active = i === index;
    d.classList.toggle("active", active);
    d.classList.toggle("done", i < index);
    d.setAttribute("aria-selected", active ? "true" : "false");
    d.setAttribute("tabindex", active || (index < 0 && i === 0) ? "0" : "-1");
  });
  const ratio = index <= 0 ? 0 : index / (STOPS.length - 1);
  tl.style.setProperty("--progress", ratio.toFixed(4));
  const mp = $("mobile-progress");
  if (mp) mp.style.setProperty("--progress", ratio.toFixed(4));
  const idxLabel = $("index-label");
  if (idxLabel && index >= 0) {
    idxLabel.textContent =
      String(index + 1).padStart(2, "0") + " / " + String(STOPS.length).padStart(2, "0");
  }
  syncStopIndex();
  syncCityMap();
}

/* ------------------------------------------------------------
   NAVEGACIÓN
   ------------------------------------------------------------ */

function go(i, opts = {}) {
  i = Math.max(0, Math.min(STOPS.length - 1, i));
  if (i === index) return;
  const from = index;
  const dir = from === -1 ? 1 : i >= from ? 1 : -1;
  const actChanged = from !== -1 && STOPS[from].act !== STOPS[i].act;
  travelDir = dir;
  index = i;
  visited.add(STOPS[i].slug);
  writeVisited(visited);

  if (!opts.fromAuto) stopPlay();
  else resetPlayProgress();
  hideEndcard();
  hideStopIndex();
  hideCityMap();
  clearFocus({ glide: false });
  syncModalInert();
  syncTimeline();
  syncNavButtons(i);

  if (from === -1 && camera) {
    updateViewOffset();
    camera.updateProjectionMatrix();
  }

  // Panel: salida direccional (más rápida) → contenido → entrada en dos tiempos
  const alreadyLeaving = Boolean(swapTimer);
  clearTimeout(swapTimer);
  swapTimer = null;
  panel.dataset.dir = dir > 0 ? "fwd" : "back";

  const swap = () => {
    renderStop(i);
    syncTimeline();
    panel.scrollTop = 0;
    panel.classList.toggle("act-shift", actChanged);
    panel.classList.remove("leaving", "arrived");
    panel.classList.add("entering");
    void panel.offsetWidth;
    panel.classList.remove("entering");
    panel.classList.add("arrived");
    panel.classList.remove("has-overflow");
    setTimeout(syncPanelOverflow, REDUCED ? 260 : 540);
  };
  if (from === -1) {
    swap();
  } else {
    panel.classList.add("leaving");
    panel.classList.remove("arrived");
    swapTimer = setTimeout(() => {
      swapTimer = null;
      swap();
    }, REDUCED ? 130 : alreadyLeaving ? 130 : 220);
  }

  history.replaceState(null, "", "#parada=" + encodeURIComponent(STOPS[i].slug));
  applyEra(STOPS[i].slug, from === -1);
  if (!webglOK) {
    showStageFallback(
      "Vista 3D no disponible en este navegador",
      "El recorrido narrativo y su banda sonora continúan normalmente sin aceleración 3D.",
      false
    );
  } else {
    showModel(STOPS[i].slug).then(() => preloadNeighbors(i));
  }
}

/* ---------- Entorno de época ----------
   environment.js describe, por parada, la luz, el cielo y la paleta de su época.
   Es opcional: si falla, el recorrido conserva su noche neutra. */
let eraModule = null;
const eraReady = import("./environment.js?v=20261206f")
  .then((m) => {
    eraModule = m;
    if (index >= 0) applyPalette(STOPS[index].slug);
    else applyPalette(STOPS[0].slug);
    return m;
  })
  .catch((err) => {
    console.warn("Entorno de época no disponible:", err);
    return null;
  });

function applyPalette(slug) {
  const palette = eraModule && eraModule.paletteFor ? eraModule.paletteFor(slug) : null;
  if (!palette) return;
  const root = document.documentElement.style;
  for (const [key, value] of Object.entries(palette)) root.setProperty(`--${key}`, value);
  const scrim = eraModule && eraModule.scrimFor ? eraModule.scrimFor(slug) : null;
  if (scrim) root.setProperty("--scrim-tint", scrim);
}

function applyEra(slug, instant) {
  document.body.dataset.era = slug;
  applyPalette(slug);
  if (env) env.setStop(slug, { instant: instant || REDUCED });
  if (music) music.cue(slug);
}

/* ---------- Banda sonora ----------
   music.js + soundtrack.js: una pieza por parada, con fundido cruzado.
   La API de YouTube se pide en reposo y sólo suena tras un gesto. */
let music = null;
Promise.all([import("./music.js?v=20261206g"), import("./soundtrack.js?v=20261206g")])
  .then(([{ createMusic }, { SOUNDTRACK }]) => {
    music = createMusic({
      tracks: SOUNDTRACK,
      el: {
        root: $("radio"),
        meta: $("radio-meta"),
        title: $("radio-title"),
        artist: $("radio-artist"),
        year: $("radio-year"),
        notes: $("radio-notes"),
        notesTitle: $("radio-notes-title"),
        notesSub: $("radio-notes-sub"),
        note: $("radio-note"),
        origin: $("radio-origin"),
        link: $("radio-link"),
        status: $("radio-status"),
        toggle: $("btn-sound"),
        infoBtn: $("btn-radio-info"),
        deckA: $("yt-a"),
        deckB: $("yt-b"),
      },
    });
    syncIntroSound();
    if (index >= 0) music.cue(STOPS[index].slug);
  })
  .catch((err) => {
    $("btn-intro-sound").hidden = true;
    console.warn("Banda sonora no disponible:", err);
  });

function syncIntroSound() {
  const on = music ? music.enabled : true;
  $("btn-intro-sound").setAttribute("aria-pressed", String(on));
  $("intro-sound-label").textContent = on ? "Con banda sonora de época" : "Sin banda sonora";
  const notesBtn = $("btn-notes-sound");
  const radioEl = $("radio");
  if (notesBtn && radioEl) {
    const state = radioEl.dataset.state || "idle";
    notesBtn.disabled = state === "unavailable" && $("btn-sound").disabled;
    notesBtn.textContent = state === "playing" || state === "loading" ? "Silenciar" : "Escuchar";
  }
}

// Cualquier primer gesto dentro del recorrido habilita el sonido (si está activado).
function unlockMusic() {
  if (music) music.unlock();
}

/** Precarga la parada siguiente (y la anterior) cuando la actual ya está en pantalla. */
function preloadNeighbors(i) {
  if (!webglOK || !GLTFLoaderClass) return;
  const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 400));
  idle(() => {
    for (const j of [i + 1, i - 1]) {
      if (STOPS[j]) loadModel(STOPS[j].slug).catch(() => {});
    }
  });
}

const next = (opts) => {
  if (index >= STOPS.length - 1) { showEndcard(); return; }
  go(index + 1, opts);
};
const prev = () => go(index - 1);

/* ---------- Recorrido automático ---------- */
function resetPlayProgress() {
  playElapsed = 0;
  playLastTick = performance.now();
  $("btn-play").style.setProperty("--play-p", "0");
}
function syncPlayLabel() {
  if (!playTimer) return;
  $("play-label").textContent = userInteracting
    ? "Explorando…"
    : panelHovering
      ? "Leyendo…"
      : "Pausar";
  const shortEl = $("play-short");
  if (shortEl) shortEl.textContent = "Pausa";
}
function startPlay() {
  if (playTimer) return;
  $("btn-play").setAttribute("aria-pressed", "true");
  resetPlayProgress();
  playTimer = setInterval(() => {
    const now = performance.now();
    const dt = Math.min(now - playLastTick, 300);
    playLastTick = now;
    if (
      swapTimer ||
      document.hidden ||
      userInteracting ||
      panelHovering ||
      !endcard.hidden ||
      isStopIndexOpen() ||
      isCityMapOpen() ||
      $("about").open
    ) return;
    const duration = autoplayDurationFor(index);
    playElapsed += dt;
    const ratio = Math.min(playElapsed / duration, 1);
    $("btn-play").style.setProperty("--play-p", ratio.toFixed(4));
    if (playElapsed >= duration) {
      resetPlayProgress();
      next({ fromAuto: true });
    }
  }, 80);
  syncPlayLabel();
}
function stopPlay() {
  if (!playTimer) return;
  clearInterval(playTimer);
  playTimer = null;
  playElapsed = 0;
  $("btn-play").style.setProperty("--play-p", "0");
  $("btn-play").setAttribute("aria-pressed", "false");
  $("play-label").textContent = "Recorrido automático";
  const shortEl = $("play-short");
  if (shortEl) shortEl.textContent = "Auto";
}
function togglePlay() {
  if (playTimer) { stopPlay(); } else { hideEndcard(); startPlay(); }
}

/* ---------- Tarjeta final ---------- */
function showEndcard() {
  stopPlay();
  hideCityMap();
  clearTimeout(endcardTimer);
  const colophon = $("end-colophon");
  if (colophon) {
    colophon.textContent =
      visited.size >= STOPS.length
        ? `Recorriste las ${STOPS.length} paradas · 1871 – 1961`
        : `Visitaste ${visited.size} de ${STOPS.length} paradas · puedes volver a cualquiera en el recorrido`;
  }
  endcard.hidden = false;
  void endcard.offsetWidth;
  endcard.classList.add("open");
  syncModalInert();
  void endcard.offsetWidth;
  $("btn-restart").focus();
  requestAnimationFrame(() => {
    if (isEndcardOpen() && document.activeElement !== $("btn-restart")) {
      $("btn-restart").focus();
    }
  });
}
function hideEndcard(opts = {}) {
  if (endcard.hidden) return;
  endcard.classList.remove("open");
  syncModalInert();
  if (opts.restoreFocus) $("btn-next").focus();
  clearTimeout(endcardTimer);
  endcardTimer = setTimeout(() => {
    endcard.hidden = true;
    endcardTimer = null;
  }, REDUCED ? 200 : 360);
}

function openAbout() {
  hideCityMap();
  const dlg = $("about");
  dlg.showModal();
  $("btn-about-close").focus();
}

function dismissIntroToTour() {
  intro.classList.add("gone");
  ui.inert = false;
  syncModalInert();
  if (index < 0) {
    go(0);
  } else if (camera) {
    updateViewOffset();
    camera.updateProjectionMatrix();
    applyFraming();
  }
  unlockMusic();
}

/* ------------------------------------------------------------
   EVENTOS UI
   ------------------------------------------------------------ */

buildTimeline();
buildStopIndex();
buildCityMap();

$("btn-prev").addEventListener("click", prev);
$("btn-next").addEventListener("click", next);
$("btn-play").addEventListener("click", togglePlay);
if ($("btn-map")) {
  $("btn-map").addEventListener("click", () => {
    if (isCityMapOpen()) hideCityMap({ restoreFocus: true });
    else openCityMap();
  });
}
if ($("btn-map-mobile")) {
  $("btn-map-mobile").addEventListener("click", () => {
    openCityMap();
  });
}
if ($("btn-map-close")) {
  $("btn-map-close").addEventListener("click", () => hideCityMap({ restoreFocus: true }));
}
document.addEventListener("pointerdown", (e) => {
  if (!isCityMapOpen()) return;
  if (
    cityMapEl.contains(e.target) ||
    (e.target.closest && e.target.closest("#btn-map, #btn-map-mobile"))
  ) return;
  hideCityMap();
});
if ($("model-gesture-hint")) {
  $("model-gesture-hint").addEventListener("click", () => {
    gestureHintDismissed = true;
    syncGestureHint();
  });
}
$("btn-index").addEventListener("click", () => {
  if (isStopIndexOpen()) hideStopIndex({ restoreFocus: true });
  else openStopIndex();
});
$("btn-index-close").addEventListener("click", () => hideStopIndex({ restoreFocus: true }));
stopIndexEl.addEventListener("click", (e) => {
  if (e.target === stopIndexEl) hideStopIndex({ restoreFocus: true });
});
$("btn-mobile-mode").addEventListener("click", () => {
  setMobileMode(document.body.dataset.mobileMode === "model" ? "story" : "model");
});
$("btn-recenter").addEventListener("click", () => {
  clearFocus({ glide: false });
  resetView();
  hasOrbited = false;
  syncRecenterVisibility();
});
$("btn-retry-model").addEventListener("click", () => {
  if (index < 0 || !webglOK) return;
  const slug = STOPS[index].slug;
  loadPromises.delete(slug);
  showModel(slug);
});
$("btn-start").addEventListener("click", () => {
  intro.classList.add("gone");
  ui.inert = false;
  go(0);
});
$("btn-start").addEventListener("click", unlockMusic);
$("btn-start").addEventListener("click", () => {
  syncModalInert();
  if (camera) {
    updateViewOffset();
    camera.updateProjectionMatrix();
  }
});
$("btn-intro-resume").addEventListener("click", dismissIntroToTour);
$("btn-intro-sound").addEventListener("click", () => {
  if (!music) return;
  music.setEnabled(!music.enabled);
  syncIntroSound();
});
$("btn-sound").addEventListener("click", () => {
  syncIntroSound();
  setTimeout(syncIntroSound, 60);
});
if ($("btn-notes-sound")) {
  $("btn-notes-sound").addEventListener("click", () => {
    if (!music) return;
    music.toggle();
    syncIntroSound();
    setTimeout(syncIntroSound, 60);
  });
}
if ($("radio")) {
  new MutationObserver(syncIntroSound).observe($("radio"), { attributes: true, attributeFilter: ["data-state"] });
}
const indexSheetEl = stopIndexEl && stopIndexEl.querySelector(".index-sheet");
if (indexSheetEl) indexSheetEl.addEventListener("scroll", syncIndexOverflow, { passive: true });
for (const type of ["pointerdown", "keydown"]) {
  // En enlaces directos no hay portada: el primer gesto en el recorrido despierta la música.
  ui.addEventListener(type, unlockMusic, { once: true, capture: true });
  $("stage").addEventListener(type, () => {
    if (intro.classList.contains("gone")) unlockMusic();
  }, { once: true, capture: true });
}
$("brand-home").addEventListener("click", (e) => {
  e.preventDefault();
  stopPlay();
  hideEndcard();
  hideStopIndex();
  hideCityMap();
  intro.classList.remove("gone");
  const resumeBtn = $("btn-intro-resume");
  if (resumeBtn) {
    if (index > 0) {
      resumeBtn.textContent = `Seguir en ${STOPS[index].name}`;
      resumeBtn.hidden = false;
    } else {
      resumeBtn.hidden = true;
    }
  }
  syncModalInert();
  if (camera) {
    updateViewOffset();
    camera.updateProjectionMatrix();
    applyFraming();
  }
  (index > 0 && resumeBtn ? resumeBtn : $("btn-start")).focus();
});
$("btn-restart").addEventListener("click", () => {
  hideEndcard();
  go(0);
});
$("btn-end-close").addEventListener("click", () => hideEndcard({ restoreFocus: true }));
$("btn-end-explore").addEventListener("click", () => hideEndcard({ restoreFocus: true }));
endcard.addEventListener("click", (e) => {
  if (e.target === endcard) hideEndcard({ restoreFocus: true });
});
$("btn-about-end").addEventListener("click", openAbout);
$("btn-about").addEventListener("click", openAbout);
$("btn-about-close").addEventListener("click", () => $("about").close());
$("about").addEventListener("click", (e) => {
  // Clic fuera del cuadro cierra el diálogo metodológico
  if (e.target === $("about")) $("about").close();
});
$("stage").addEventListener("dblclick", () => {
  if (intro.classList.contains("gone") && endcard.hidden && !isStopIndexOpen()) {
    clearFocus({ glide: false });
    resetView();
    hasOrbited = false;
    syncRecenterVisibility();
  }
});
panel.addEventListener("scroll", syncPanelOverflow, { passive: true });
panel.addEventListener("transitionend", (e) => {
  if (e.target === panel || e.target.id === "stop-chips") syncPanelOverflow();
});
panel.addEventListener("pointerenter", (e) => {
  if (e.pointerType !== "mouse") return;
  panelHovering = true;
  syncPlayLabel();
});
panel.addEventListener("pointerleave", (e) => {
  if (e.pointerType !== "mouse") return;
  panelHovering = false;
  syncPlayLabel();
});
document.addEventListener("visibilitychange", () => {
  document.body.classList.toggle("tab-hidden", document.hidden);
});

// Enlaces #parada=<slug> abiertos con la página ya cargada (p. ej. desde otra parada).
window.addEventListener("hashchange", () => {
  const slug = decodeURIComponent((location.hash.match(/parada=([^&]+)/) || [])[1] || "");
  const target = STOPS.findIndex((s) => s.slug === slug);
  if (target < 0 || target === index) return;
  intro.classList.add("gone");
  ui.inert = false;
  syncModalInert();
  go(target);
});

function orbitByKey(dTheta, dPhi, zoomFactor) {
  if (!camera || !controls || !webglOK) return;
  clearFocus({ glide: false });
  controls.autoRotate = false;
  clearTimeout(resumeTimer);
  const offset = camera.position.clone().sub(controls.target);
  const sph = new THREE.Spherical().setFromVector3(offset);
  sph.theta += dTheta;
  sph.phi = Math.max(0.28, Math.min(Math.PI * 0.49, sph.phi + dPhi));
  sph.radius = Math.max(controls.minDistance, Math.min(controls.maxDistance, sph.radius * zoomFactor));
  offset.setFromSpherical(sph);
  camera.position.copy(controls.target).add(offset);
  camGoal.dist = sph.radius;
  controls.update();
  hasOrbited = true;
  syncRecenterVisibility();
}

document.addEventListener("keydown", (e) => {
  if ($("about").open) return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;

  if (isCityMapOpen()) {
    if (e.key === "Escape") {
      e.preventDefault();
      hideCityMap({ restoreFocus: true });
    }
    return;
  }

  if (isStopIndexOpen()) {
    if (e.key === "Escape") hideStopIndex({ restoreFocus: true });
    return;
  }

  if (isEndcardOpen()) {
    if (e.key === "Escape") {
      hideEndcard({ restoreFocus: true });
    } else if (e.key === "m" || e.key === "M") {
      if (music) { music.toggle(); syncIntroSound(); }
    }
    return;
  }

  if (!intro.classList.contains("gone")) {
    if (e.key === "ArrowRight") {
      e.preventDefault();
      dismissIntroToTour();
    } else if (e.key === "Escape" && index >= 0) {
      e.preventDefault();
      dismissIntroToTour();
    } else if (e.key === "m" || e.key === "M") {
      if (music) {
        music.setEnabled(!music.enabled);
        syncIntroSound();
      }
    }
    return;
  }

  const inTimeline = Boolean(e.target && e.target.closest("#timeline"));
  if (e.shiftKey && !inTimeline) {
    if (e.key === "ArrowLeft") { e.preventDefault(); orbitByKey(0.22, 0, 1); return; }
    if (e.key === "ArrowRight") { e.preventDefault(); orbitByKey(-0.22, 0, 1); return; }
    if (e.key === "ArrowUp") { e.preventDefault(); orbitByKey(0, -0.14, 1); return; }
    if (e.key === "ArrowDown") { e.preventDefault(); orbitByKey(0, 0.14, 1); return; }
  }
  if (!inTimeline && (e.key === "+" || e.key === "=")) { e.preventDefault(); orbitByKey(0, 0, 0.88); }
  else if (!inTimeline && (e.key === "-" || e.key === "_")) { e.preventDefault(); orbitByKey(0, 0, 1.14); }
  else if (!inTimeline && e.key === "ArrowRight") { next(); unlockMusic(); }
  else if (!inTimeline && e.key === "ArrowLeft") { prev(); unlockMusic(); }
  else if (!inTimeline && e.key === "Home") { go(0); unlockMusic(); }
  else if (!inTimeline && e.key === "End") { go(STOPS.length - 1); unlockMusic(); }
  else if (e.key === "m" || e.key === "M") {
    if (music) {
      music.toggle();
      syncIntroSound();
    }
  }
  else if (e.key === "r" || e.key === "R") {
    clearFocus({ glide: false });
    resetView();
    hasOrbited = false;
    syncRecenterVisibility();
  }
  else if (e.key === " ") {
    if (e.target && e.target.closest("button, a, input, select, textarea, [role='button'], [role='tab']")) return;
    e.preventDefault();
    togglePlay();
  }
});

/* ------------------------------------------------------------
   ESCENA 3D
   ------------------------------------------------------------ */

const TARGET_SIZE = 3.2;          // dimensión máxima normalizada del modelo
const BG = 0x10151c;
// Versionado por contenido de las copias web (models/web/). La prueba estática
// recalcula los hashes, así que este mapa no puede quedar desfasado.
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

let renderer = null;
let scene, camera, controls;
let keyLight, hemi, rimLight, fillLight;
let ground = null;
const rings = [];                 // anillos del pedestal (interior, acento, exterior)
let env = null;                   // entorno de época (environment.js), opcional
let clock = null;
let webglOK = true;
const preparedBounds = new WeakMap(); // objeto preparado -> límites normalizados
const loadPromises = new Map();   // slug -> Promise
let modelRequestId = 0;           // evita que una carga vieja cambie el loader actual

let currentHolder = null;         // grupo visible actualmente
let fadeState = null;             // salida secuencial {holder, t, dur, dir, onDone}
let depthPrepassMat = null;       // material compartido para pre-pasada de profundidad sin rayos X
let lastModelH = 1.4;             // altura escalada del modelo actual

// cámara: distancia y objetivo con llegada suave
const camGoal = { dist: 7, targetY: 1.1 };
let userInteracting = false;
let resumeTimer = null;

function isStackedLayout() {
  return window.innerWidth <= 720 || (window.innerWidth <= 960 && window.innerHeight > window.innerWidth);
}

/** Distancia de encuadre según pantalla: en retrato cabe por ancho, no por alto. */
function applyFraming() {
  const h = lastModelH;
  camGoal.targetY = Math.max(0.7, h * 0.42);
  let dist = TARGET_SIZE * 2.1 + h * 0.25;
  if (camera && camera.aspect < 1) {
    // pantallas verticales: garantizar que el ancho y la altura del modelo quepan en su banda
    const halfVFov = THREE.MathUtils.degToRad(camera.fov / 2);
    const halfHFov = Math.atan(Math.tan(halfVFov) * camera.aspect);
    dist = Math.max(dist, (TARGET_SIZE * 0.72) / Math.tan(halfHFov));
    if (isStackedLayout() && (window.innerWidth > 720 || document.body.dataset.mobileMode !== "model")) {
      // en móvil relato y tableta vertical el modelo luce en la franja superior sin rozar la cabecera
      const heightFactor = window.innerWidth <= 720 ? 1.95 : 1.9;
      dist = Math.max(dist, (Math.max(h, 1.85) * heightFactor) / Math.tan(halfVFov));
    }
  }
  const area = camera && freeArea();
  if (area) {
    // escritorio: el modelo (≈ 1,2 × TARGET_SIZE de ancho aparente) cabe en la franja libre
    const halfHFov = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
    const fraction = area.width / window.innerWidth;
    dist = Math.max(dist, (TARGET_SIZE * 0.6) / (fraction * Math.tan(halfHFov)));
  }
  camGoal.dist = Math.max(4.6, Math.min(18, dist));
  // la niebla sólo debe disolver el suelo lejano, nunca el edificio
  if (scene && scene.fog) {
    scene.fog.near = camGoal.dist + 4;
    scene.fog.far = camGoal.dist + 19;
  }
}

function resetView() {
  if (!camera || !controls) return;
  clearTimeout(resumeTimer);
  controls.autoRotate = false;
  controls.enableDamping = false;
  controls.update();

  const offset = new THREE.Vector3(5.4, 3.4, 7)
    .normalize()
    .multiplyScalar(camGoal.dist);
  controls.target.set(0, camGoal.targetY, 0);
  camera.position.copy(controls.target).add(offset);
  controls.update();

  controls.enableDamping = !REDUCED;
  controls.autoRotate = !REDUCED;
}

const gltfLoader = () => {
  const loader = new GLTFLoaderClass();
  if (MeshoptDecoderLib) loader.setMeshoptDecoder(MeshoptDecoderLib);
  return loader;
};

/** Copia web comprimida; si falla (decodificador o red), el GLB canónico. */
function modelUrls(slug) {
  const version = MODEL_VERSIONS[slug];
  const web = `./models/web/${slug}.glb${version ? `?v=${version}` : ""}`;
  const canonical = `./models/${slug}.glb${version ? `?v=${version}` : ""}`;
  return MeshoptDecoderLib ? [web, canonical] : [canonical];
}

/**
 * Franja libre a la derecha del panel narrativo (escritorio y tableta apaisada).
 * El modelo se centra en ella y la cámara se aleja lo necesario para no pisar el texto.
 */
function freeArea() {
  if (isStackedLayout()) return null;
  const w = window.innerWidth;
  const left = $("panel").offsetLeft + $("panel").offsetWidth + 24;
  const arrows = document.querySelector(".arrows");
  const right = (arrows ? arrows.getBoundingClientRect().left : w) - 16;
  if (right - left < w * 0.3) return { center: w * 0.62, width: w * 0.3 };
  return { center: (left + right) / 2, width: right - left };
}

/** Desplaza el centro óptico hacia la franja libre (derecha en escritorio, superior en retrato). */
function updateViewOffset() {
  if (!camera) return;
  const w = window.innerWidth, h = window.innerHeight;
  if (!intro.classList.contains("gone")) {
    camera.clearViewOffset();
    return;
  }
  if (w <= 720) {
    const yFrac = document.body.dataset.mobileMode === "model" ? 0.11 : 0.24;
    camera.setViewOffset(w, h, 0, Math.round(h * yFrac), w, h);
    return;
  }
  if (isStackedLayout()) {
    camera.setViewOffset(w, h, 0, Math.round(h * 0.18), w, h);
    return;
  }
  const area = freeArea();
  const yOff = Math.round(h * 0.03);
  if (area) camera.setViewOffset(w, h, w / 2 - area.center, yOff, w, h);
  else camera.setViewOffset(w, h, 0, yOff, w, h);
}

function initScene() {
  const canvas = $("stage");
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  } catch (err) {
    webglOK = false;
    document.body.dataset.webgl = "off";
    document.body.dataset.modelReady = "false";
    canvas.style.display = "none";
    syncRecenterVisibility();
    console.warn("WebGL no disponible:", err);
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  // Neutral conserva el tono de las fachadas (ACES las lavaba hacia el beige).
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  scene = new THREE.Scene();
  scene.background = new THREE.Color(BG);
  scene.fog = new THREE.Fog(BG, 11, 26);
  if (RoomEnvironmentClass) {
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironmentClass(), 0.04).texture;
    scene.environmentIntensity = 0.50;
    pmrem.dispose();
  }

  camera = new THREE.PerspectiveCamera(
    38,
    window.innerWidth / window.innerHeight,
    0.1,
    100
  );
  camera.position.set(5.4, 3.4, 7);
  updateViewOffset();

  controls = new OrbitControlsClass(camera, canvas);
  controls.enableDamping = !REDUCED;
  controls.dampingFactor = 0.08;
  controls.target.set(0, 1.1, 0);
  controls.minDistance = 3.2;
  controls.maxDistance = 13;
  controls.maxPolarAngle = Math.PI * 0.52;
  controls.autoRotateSpeed = REDUCED ? 0 : 0.6;
  controls.enablePan = false;

  controls.addEventListener("start", () => {
    userInteracting = true;
    clearFocus({ glide: false });
    controls.autoRotate = false;
    clearTimeout(resumeTimer);
    syncPlayLabel();
    if (!hasOrbited) {
      hasOrbited = true;
      syncRecenterVisibility();
      const hint = $("hint-drag");
      if (hint) {
        hint.classList.add("updated");
        hint.textContent = "Doble clic o tecla R para centrar · ← → paradas · M música";
      }
    }
  });
  controls.addEventListener("end", () => {
    userInteracting = false;
    clearTimeout(resumeTimer);
    syncPlayLabel();
    if (REDUCED) {
      controls.autoRotate = false;
      return;
    }
    resumeTimer = setTimeout(() => {
      controls.autoRotate = true;
    }, 3500);
  });

  // Luces — iluminación arquitectónica de 3 puntos con sombras suaves de alta resolución
  hemi = new THREE.HemisphereLight(0xcbe0f2, 0x352b24, 0.72);
  scene.add(hemi);

  keyLight = new THREE.DirectionalLight(0xfff1dc, 2.85);
  keyLight.position.set(5.5, 8.2, 4.8);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.near = 1.0;
  keyLight.shadow.camera.far = 26;
  keyLight.shadow.camera.left = -3.8;
  keyLight.shadow.camera.right = 3.8;
  keyLight.shadow.camera.top = 4.2;
  keyLight.shadow.camera.bottom = -2.8;
  keyLight.shadow.bias = -0.00025;
  keyLight.shadow.normalBias = 0.018; // elimina acné de sombra y preserva detalle fino
  keyLight.shadow.radius = 2.6;
  scene.add(keyLight);

  rimLight = new THREE.DirectionalLight(0xffb574, 1.35);
  rimLight.position.set(-6.5, 4.5, -5.5);
  scene.add(rimLight);

  fillLight = new THREE.DirectionalLight(0x88acd4, 0.58);
  fillLight.position.set(-4.5, 3.0, 5.5);
  scene.add(fillLight);

  // Suelo de pedestal museográfico en piedra coralina/terrazo caribeño
  const floorTexCanvas = document.createElement("canvas");
  floorTexCanvas.width = 512;
  floorTexCanvas.height = 512;
  const fctx = floorTexCanvas.getContext("2d");
  if (fctx) {
    const grad = fctx.createRadialGradient(256, 256, 12, 256, 256, 256);
    grad.addColorStop(0.0, "#dcd5c8");
    grad.addColorStop(0.32, "#cfc7b8");
    grad.addColorStop(0.68, "#b7afa0");
    grad.addColorStop(1.0, "#8f8a80");
    fctx.fillStyle = grad;
    fctx.fillRect(0, 0, 512, 512);
  }
  const floorTex = new THREE.CanvasTexture(floorTexCanvas);
  floorTex.colorSpace = THREE.SRGBColorSpace;
  const groundMat = new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.88, metalness: 0.04 });
  ground = new THREE.Mesh(
    new THREE.CircleGeometry(4.6, 72),
    groundMat
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  if (THREE.TextureLoader) {
    const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    new THREE.TextureLoader().load(
      "./assets/pedestal-stone.png?v=20261206b",
      (tex) => {
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.anisotropy = maxAniso;
        tex.needsUpdate = true;
        groundMat.map = tex;
        groundMat.needsUpdate = true;
        floorTex.dispose();
      },
      undefined,
      () => { /* conserva el lienzo procedural */ }
    );
  }

  const ringMat = new THREE.MeshBasicMaterial({
    color: 0x4b5868,
    transparent: true,
    opacity: 0.85,
  });
  const ring = new THREE.Mesh(new THREE.RingGeometry(2.76, 2.80, 128), ringMat);
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = 0.005;
  scene.add(ring);

  const ringAccent = new THREE.Mesh(
    new THREE.RingGeometry(2.84, 2.86, 128),
    new THREE.MeshBasicMaterial({ color: 0x8a6d43, transparent: true, opacity: 0.48 })
  );
  ringAccent.rotation.x = -Math.PI / 2;
  ringAccent.position.y = 0.005;
  scene.add(ringAccent);

  const ring2 = new THREE.Mesh(
    new THREE.RingGeometry(3.82, 3.85, 128),
    new THREE.MeshBasicMaterial({ color: 0x273240, transparent: true, opacity: 0.72 })
  );
  ring2.rotation.x = -Math.PI / 2;
  ring2.position.y = 0.005;
  scene.add(ring2);
  rings.push(ring, ringAccent, ring2);

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    updateViewOffset();
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    applyFraming(); // reencuadrar al girar el teléfono o cambiar orientación
    syncRecenterVisibility();
    syncPanelOverflow();
    if (REDUCED && !userInteracting) resetView();
  });

  clock = new THREE.Clock();
}

/* ---------- Carga y preparación de modelos ---------- */

function getBuildingBounds(obj) {
  const box = new THREE.Box3();
  obj.updateMatrixWorld(true);
  obj.traverse((node) => {
    if (node.isMesh && node.userData.role !== "context") {
      const nodeBox = new THREE.Box3().setFromObject(node);
      box.union(nodeBox);
    }
  });
  return box.isEmpty() ? new THREE.Box3().setFromObject(obj) : box;
}

function prepare(gltfScene) {
  const obj = gltfScene.clone(true);

  // materiales listos para sombras y filtrado anisotrópico PBR
  const maxAniso = renderer ? Math.min(8, renderer.capabilities.getMaxAnisotropy()) : 4;
  obj.traverse((node) => {
    if (node.isMesh) {
      node.castShadow = true;
      node.receiveShadow = true;
      const mats = Array.isArray(node.material) ? node.material : [node.material];
      for (const m of mats) {
        if (!m) continue;
        const matId = `${node.name || ""} ${m.name || ""}`;
        if (/vitral|vidrio|cristal|ventana/.test(matId)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -4;
          m.polygonOffsetUnits = -4;
        } else if (/agua_piscina/.test(matId)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -3;
          m.polygonOffsetUnits = -3;
        } else if (/azulejo_piscina/.test(matId)) {
          m.polygonOffset = true;
          m.polygonOffsetFactor = -1.5;
          m.polygonOffsetUnits = -1.5;
        }
        for (const key of ["map", "normalMap", "roughnessMap", "metalnessMap", "aoMap"]) {
          if (m[key]) {
            m[key].anisotropy = maxAniso;
            m[key].needsUpdate = true;
          }
        }
      }
    }
  });

  // Normalizar por edificio. El contexto recibe la misma transformación para
  // conservar su relación espacial, pero no altera escala, centro ni altura.
  const buildingBox = getBuildingBounds(obj);
  const unscaledSize = buildingBox.getSize(new THREE.Vector3());
  const maxDim = Math.max(unscaledSize.x, unscaledSize.y, unscaledSize.z) || 1;
  const scale = TARGET_SIZE / maxDim;
  obj.scale.setScalar(scale);

  if (!buildingBox.isEmpty()) {
    const scaledBuildingBox = getBuildingBounds(obj);
    const center = scaledBuildingBox.getCenter(new THREE.Vector3());
    obj.position.x -= center.x;
    obj.position.z -= center.z;
    obj.position.y -= scaledBuildingBox.min.y;
  }

  obj.updateMatrixWorld(true);
  const normalizedBuildingBounds = getBuildingBounds(obj);
  const normalizedFullBounds = new THREE.Box3().setFromObject(obj);
  const modelSize = normalizedBuildingBounds.getSize(new THREE.Vector3());
  const scaledHeight = modelSize.y;
  preparedBounds.set(obj, {
    buildingBounds: normalizedBuildingBounds,
    fullBounds: normalizedFullBounds,
  });

  return { obj, scaledHeight, modelSize };
}

function loadModel(slug) {
  if (loadPromises.has(slug)) return loadPromises.get(slug);
  const p = (async () => {
    let lastError;
    for (const url of modelUrls(slug)) {
      try {
        const gltf = await gltfLoader().loadAsync(url);
        return prepare(gltf.scene);
      } catch (err) {
        lastError = err;
        console.warn("Fallo al cargar", url, err);
      }
    }
    throw lastError;
  })();
  loadPromises.set(slug, p);
  p.catch(() => {
    if (loadPromises.get(slug) === p) loadPromises.delete(slug);
  });
  return p;
}

function setOpacity(group, v) {
  const target = group.userData.content || group;
  target.traverse((node) => {
    if (node.isMesh) {
      const mats = Array.isArray(node.material) ? node.material : [node.material];
      for (const m of mats) m.opacity = v;
    }
  });
}

/**
 * Crea una copia liviana que escribe sólo profundidad (colorWrite: false) después
 * del cielo (renderOrder 1001), evitando paredes interiores en «rayos X» al fundir.
 */
function buildDepthPrepass(obj) {
  if (!depthPrepassMat) {
    depthPrepassMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: true });
  }
  const clone = obj.clone(true);
  clone.traverse((node) => {
    if (node.isMesh) {
      node.material = depthPrepassMat;
      node.castShadow = false;
      node.receiveShadow = false;
      node.renderOrder = 1001;
    }
  });
  clone.visible = false;
  return clone;
}

/** Activa/desactiva fundido con pre-pasada de profundidad: exterior sólido sin pop final. */
function setBlending(group, transparent) {
  if (group.userData.depthPrepass) group.userData.depthPrepass.visible = transparent;
  const target = group.userData.content || group;
  target.traverse((node) => {
    if (node.isMesh) {
      node.renderOrder = transparent ? 1002 : 0;
      const mats = Array.isArray(node.material) ? node.material : [node.material];
      for (const m of mats) {
        m.transparent = transparent;
        m.depthWrite = !transparent;
        m.depthFunc = THREE.LessEqualDepth;
        m.needsUpdate = true;
      }
    }
  });
}

/** Monta la Estación Montoya con giro pausado detrás de la portada sin alterar el historial. */
async function previewIntroModel() {
  if (!webglOK || !GLTFLoaderClass) return;
  const slug = STOPS[0].slug;
  try {
    const prepared = await loadModel(slug);
    if (index >= 0 || currentHolder) return;
    const holder = new THREE.Group();
    const depthPrepass = buildDepthPrepass(prepared.obj);
    holder.userData.slug = slug;
    holder.userData.content = prepared.obj;
    holder.userData.depthPrepass = depthPrepass;
    holder.add(depthPrepass);
    holder.add(prepared.obj);
    setBlending(holder, true);
    setOpacity(holder, 0);
    scene.add(holder);
    currentHolder = holder;
    lastModelH = prepared.scaledHeight;
    updateViewOffset();
    camera.updateProjectionMatrix();
    applyFraming();
    resetView();
    controls.autoRotateSpeed = REDUCED ? 0 : 0.32;
    fadeIn = { holder, t: 0, dur: REDUCED ? 0.2 : 0.9, dir: 1 };
  } catch {
    // Si falla detrás de la portada, showModel manejará el error al entrar.
  }
}

async function showModel(slug) {
  if (!webglOK) return;
  const loaderChip = $("loader");
  const requestId = ++modelRequestId;
  delete loaderChip.dataset.state;
  hideStageFallback();

  let prepared;
  const loaderDelay = setTimeout(() => {
    if (requestId === modelRequestId) {
      delete loaderChip.dataset.state;
      loaderChip.textContent = "Cargando modelo…";
      loaderChip.hidden = false;
    }
  }, 140);
  try {
    prepared = await loadModel(slug);
  } catch (err) {
    clearTimeout(loaderDelay);
    console.error("No se pudo cargar el modelo", slug, err);
    if (requestId === modelRequestId && STOPS[index] && STOPS[index].slug === slug) {
      if (fadeIn) fadeIn = null;
      if (fadeState) { scene.remove(fadeState.holder); fadeState = null; }
      if (currentHolder) { scene.remove(currentHolder); currentHolder = null; }
      document.body.dataset.modelReady = "false";
      if (document.body.dataset.mobileMode === "model") setMobileMode("story");
      syncRecenterVisibility();
      loaderChip.textContent = "Modelo no disponible";
      loaderChip.dataset.state = "error";
      loaderChip.hidden = false;
      showStageFallback(
        "No se pudo cargar la maqueta 3D",
        "El texto y la banda sonora siguen disponibles. Puedes intentar cargarla de nuevo.",
        true
      );
    }
    return;
  }
  clearTimeout(loaderDelay);

  // Si mientras cargaba se cambió de parada, descartar
  if (requestId !== modelRequestId || !STOPS[index] || STOPS[index].slug !== slug) return;
  delete loaderChip.dataset.state;
  loaderChip.hidden = true;
  hideStageFallback();
  document.body.dataset.modelReady = "true";
  syncRecenterVisibility();

  let holder;
  if (currentHolder && currentHolder.userData.slug === slug) {
    // Reutilizar la maqueta precargada detrás de la portada sin parpadeo
    holder = currentHolder;
    lastModelH = prepared.scaledHeight;
    updateViewOffset();
    camera.updateProjectionMatrix();
    applyFraming();
    controls.minDistance = 2.6;
    controls.maxDistance = 18;
    controls.autoRotateSpeed = REDUCED ? 0 : 0.6;
    if (REDUCED && !userInteracting) resetView();
  } else {
    // Salida secuencial del modelo anterior (sin solapar dos edificios en el mismo espacio)
    if (fadeIn) fadeIn = null;
    if (fadeState) {
      scene.remove(fadeState.holder);
      fadeState = null;
    }

    holder = new THREE.Group();
    const depthPrepass = buildDepthPrepass(prepared.obj);
    holder.userData.slug = slug;
    holder.userData.content = prepared.obj;
    holder.userData.depthPrepass = depthPrepass;
    holder.add(depthPrepass);
    holder.add(prepared.obj);
    // Llegada a escala de maqueta: asentamiento suave en lugar de crecer desde cero.
    holder.scale.setScalar(REDUCED ? 1 : 0.93);
    holder.position.y = REDUCED ? 0 : 0.1;
    holder.rotation.y = REDUCED ? 0 : travelDir * 0.12;
    setBlending(holder, true);
    setOpacity(holder, 0);

    const mountIncoming = () => {
      if (requestId !== modelRequestId || !STOPS[index] || STOPS[index].slug !== slug) return;
      scene.add(holder);
      currentHolder = holder;

      // Encuadre según altura real del modelo
      lastModelH = prepared.scaledHeight;
      updateViewOffset();
      camera.updateProjectionMatrix();
      applyFraming();
      controls.minDistance = 2.6;
      controls.maxDistance = 18;
      controls.autoRotateSpeed = REDUCED ? 0 : 0.6;
      if (!userInteracting) resetView();

      const inDur = REDUCED ? 0.18 : 0.48; // segundos
      fadeIn = { holder, t: 0, dur: inDur, dir: travelDir };
    };

    if (currentHolder) {
      const old = currentHolder;
      let startOp = 1;
      const content = old.userData.content || old;
      content.traverse((n) => {
        if (startOp === 1 && n.isMesh) {
          const m = Array.isArray(n.material) ? n.material[0] : n.material;
          if (m && typeof m.opacity === "number") startOp = m.opacity;
        }
      });
      const outDur = REDUCED ? 0.12 : 0.19; // salida rápida antes de montar la nueva maqueta
      setBlending(old, true);
      fadeState = { holder: old, phase: "out", t: 0, dur: outDur, dir: travelDir, startOp, onDone: mountIncoming };
      currentHolder = null;
    } else {
      mountIncoming();
    }
  }

  const serializeBounds = (box) => ({
    min: box.min.toArray().map((v) => Number.isFinite(v) ? v : null),
    max: box.max.toArray().map((v) => Number.isFinite(v) ? v : null),
  });
  const normalizedBounds = preparedBounds.get(prepared.obj);
  const buildingBounds = serializeBounds(normalizedBounds.buildingBounds);
  const fullBounds = serializeBounds(normalizedBounds.fullBounds);
  let meshes = 0;
  prepared.obj.traverse((node) => { if (node.isMesh) meshes++; });

  // Gancho de diagnóstico (invisible; usado por pruebas automatizadas)
  window.__recorridoDebug = () => ({
    slug,
    meshes,
    buildingBounds,
    fullBounds,
    mobileMode: document.body.dataset.mobileMode || "story",
    opacity: (() => {
      const live = fadeState ? fadeState.holder : holder;
      const content = live.userData.content || prepared.obj;
      let o = null;
      content.traverse((n) => {
        if (o === null && n.isMesh) {
          const m = Array.isArray(n.material) ? n.material[0] : n.material;
          o = m.opacity;
        }
      });
      return o;
    })(),
    camDist: camera.position.distanceTo(controls.target),
    scale: (fadeState ? fadeState.holder : holder).scale.x,
    posY: (fadeState ? fadeState.holder : holder).position.y,
    rotY: (fadeState ? fadeState.holder : holder).rotation.y,
    phase: fadeState ? "out" : fadeIn ? "in" : "settled",
  });
}

let fadeIn = null;

// Diagnóstico del bucle
const __anim = { ticks: 0, sumDt: 0, lastDt: 0 };

/* ---------- Bucle ---------- */

function easeOutQuart(x) {
  return 1 - Math.pow(1 - x, 4);
}

function animate() {
  requestAnimationFrame(animate);
  if (!webglOK) return;
  const dt = Math.min(clock.getDelta(), 0.1);
  if (document.hidden) return;

  // Estadísticas de diagnóstico (sin costo apreciable)
  __anim.ticks++;
  __anim.sumDt += dt;
  __anim.lastDt = dt;

  // salida secuencial del modelo anterior
  if (fadeState) {
    fadeState.t += dt;
    const k = Math.min(fadeState.t / fadeState.dur, 1);
    const e = k * k; // salida acelerada (más rápida que la entrada)
    if (fadeState.phase === "out") {
      setOpacity(fadeState.holder, (fadeState.startOp ?? 1) * (1 - e));
      if (!REDUCED) {
        // Sin bajar de y=0 para que el zócalo nunca quede cortado por el suelo del pedestal.
        fadeState.holder.position.y = 0;
        fadeState.holder.scale.setScalar(1 - 0.03 * e);
        fadeState.holder.rotation.y = -fadeState.dir * 0.05 * e;
      }
      if (k >= 1) {
        const done = fadeState.onDone;
        scene.remove(fadeState.holder);
        fadeState = null;
        if (done) done();
      }
    }
  }

  // entrada del modelo nuevo (maqueta sólida que se asienta en el pedestal)
  if (fadeIn) {
    fadeIn.t += dt;
    const k = Math.min(fadeIn.t / fadeIn.dur, 1);
    const e = easeOutQuart(k);
    setOpacity(fadeIn.holder, e);
    if (!REDUCED) {
      fadeIn.holder.scale.setScalar(0.93 + 0.07 * e);
      fadeIn.holder.position.y = 0.1 * (1 - e);
      fadeIn.holder.rotation.y = fadeIn.dir * 0.12 * (1 - e);
    }
    if (k >= 1) {
      setOpacity(fadeIn.holder, 1);
      fadeIn.holder.scale.setScalar(1);
      fadeIn.holder.position.y = 0;
      fadeIn.holder.rotation.y = 0;
      setBlending(fadeIn.holder, false); // sólido de nuevo: pixel-idéntico por pre-pasada Z
      fadeIn = null;
    }
  }

  // Llegada suave de cámara: enfoque arquitectónico o encuadre por defecto.
  // Con movimiento reducido, resetView y toggleFocus aplican la pose final al instante.
  if (focusGoal && !userInteracting) {
    const alpha = 1 - Math.exp(-5.5 * dt);
    camera.position.lerp(focusGoal.pos, alpha);
    controls.target.lerp(focusGoal.target, alpha);
    if (
      camera.position.distanceTo(focusGoal.pos) < 0.015 &&
      controls.target.distanceTo(focusGoal.target) < 0.015
    ) {
      camera.position.copy(focusGoal.pos);
      controls.target.copy(focusGoal.target);
      const shouldRestore = focusGoal.restoreAuto;
      focusGoal = null;
      if (shouldRestore && !REDUCED) controls.autoRotate = true;
    }
  } else if (!REDUCED && !userInteracting && !activeFocusId) {
    const offset = camera.position.clone().sub(controls.target);
    const len = offset.length();
    const goalLen = camGoal.dist;
    const newLen = len + (goalLen - len) * (1 - Math.exp(-dt * 2.2));
    if (Math.abs(goalLen - newLen) > 0.005) {
      offset.multiplyScalar(newLen / len);
      camera.position.copy(controls.target).add(offset);
    }

    const ty = controls.target.y;
    const ny = ty + (camGoal.targetY - ty) * (1 - Math.exp(-dt * 2.2));
    if (Math.abs(camGoal.targetY - ny) > 0.002) {
      controls.target.y = ny;
    }
  }

  controls.update();
  if (env) env.update(dt, clock.elapsedTime);
  renderer.render(scene, camera);
}

/* ------------------------------------------------------------
   ARRANQUE — carga dinámica de Three.js con degradación elegante
   ------------------------------------------------------------ */

(async function bootstrap() {
  try {
    THREE = await import("three");
    const [orbit, gltf, ...optional] = await Promise.allSettled([
      import("three/addons/controls/OrbitControls.js"),
      import("three/addons/loaders/GLTFLoader.js"),
      import("three/addons/libs/meshopt_decoder.module.js"),
      import("three/addons/environments/RoomEnvironment.js"),
    ]);
    if (orbit.status === "rejected") throw orbit.reason;
    if (gltf.status === "rejected") throw gltf.reason;
    OrbitControlsClass = orbit.value.OrbitControls;
    GLTFLoaderClass = gltf.value.GLTFLoader;
    // Opcionales: sin ellos se usan los GLB canónicos y la luz directa.
    const [meshopt, room] = optional;
    if (meshopt.status === "fulfilled") {
      try {
        await meshopt.value.MeshoptDecoder.ready;
        MeshoptDecoderLib = meshopt.value.MeshoptDecoder;
      } catch (err) {
        console.warn("Decodificador meshopt no disponible:", err);
      }
    }
    if (room.status === "fulfilled") RoomEnvironmentClass = room.value.RoomEnvironment;
    initScene();
    const eras = await eraReady;
    if (eras && webglOK && renderer) {
      try {
        env = eras.createEnvironment({
          THREE,
          scene,
          renderer,
          camera,
          lights: { hemi, key: keyLight, rim: rimLight, fill: fillLight },
          ground,
          rings,
          reduced: REDUCED,
        });
        if (index >= 0) env.setStop(STOPS[index].slug, { instant: true });
      } catch (err) {
        env = null;
        console.warn("No se pudo montar el entorno de época:", err);
      }
    }
  } catch (err) {
    webglOK = false;
    document.body.dataset.webgl = "off";
    document.body.dataset.modelReady = "false";
    $("stage").style.display = "none";
    syncRecenterVisibility();
    console.warn("Escena 3D no disponible (¿sin red o sin WebGL?):", err);
  }
  animate();

  // ¿deep-link? #parada=edificio-garcia
  const hashSlug = decodeURIComponent(
    (location.hash.match(/parada=([^&]+)/) || [])[1] || ""
  );
  const startIndex = STOPS.findIndex((s) => s.slug === hashSlug);
  // Compatibilidad con el enlace del atlas anterior: el slug permanente ahora
  // sirve este recorrido narrativo, así que #/recorrido debe abrir su primera
  // parada en lugar de dejar la portada sin una ruta reconocida.
  const legacyRoute = location.hash === "#/recorrido";

  if (legacyRoute || startIndex > 0) {
    intro.classList.add("gone"); // salta la portada
    ui.inert = false;
    syncModalInert();
    go(legacyRoute ? 0 : startIndex);
  } else if (startIndex === 0) {
    intro.classList.add("gone");
    ui.inert = false;
    syncModalInert();
    go(0);
  } else if (webglOK) {
    // Alba y silueta de la Estación Montoya respirando detrás de la portada
    if (env) env.setStop(STOPS[0].slug, { instant: true });
    applyPalette(STOPS[0].slug);
    previewIntroModel();
  }
})();
