/* ============================================================
   Banda sonora de época — reproductor discreto con fundidos cruzados
   ------------------------------------------------------------
   Cada parada tiene una pieza (soundtrack.js). No se aloja audio: suena
   mediante el reproductor embebido de YouTube (youtube-nocookie), en una
   pantalla mínima visible dentro del «dial». Dos reproductores alternan
   para que una pieza se desvanezca mientras entra la siguiente.
   Todo es opcional: sin red o sin la API de YouTube, el dial permanece
   visible como ficha de lectura con enlace a YouTube y el recorrido sigue
   en silencio.
   ============================================================ */

const API_SRC = "https://www.youtube.com/iframe_api";
const PLAYER_HOST = "https://www.youtube-nocookie.com";
const STORAGE_KEY = "adt:banda-sonora";   // "on" | "off"
const VOLUME = 34;                        // volumen de fondo (0–100)
const FADE_IN_MS = 2600;
const FADE_OUT_MS = 1500;
const SETTLE_MS = 650;                    // espera a que el visitante se detenga en una parada
const START_TIMEOUT_MS = 6500;            // si no arranca, el navegador pide un gesto

let apiPromise = null;

/** Carga la API de YouTube una sola vez; rechaza si no llega a tiempo. */
function loadApi() {
  if (apiPromise) return apiPromise;
  apiPromise = new Promise((resolve, reject) => {
    if (window.YT && window.YT.Player) { resolve(window.YT); return; }
    const timer = setTimeout(() => reject(new Error("La API de YouTube no respondió")), 15000);
    const previous = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => {
      clearTimeout(timer);
      if (typeof previous === "function") previous();
      resolve(window.YT);
    };
    const script = document.createElement("script");
    script.src = API_SRC;
    script.async = true;
    script.onerror = () => { clearTimeout(timer); reject(new Error("No se pudo cargar la API de YouTube")); };
    document.head.appendChild(script);
  });
  apiPromise.catch(() => { apiPromise = null; });
  return apiPromise;
}

const readPreference = () => {
  try { return localStorage.getItem(STORAGE_KEY) !== "off"; } catch { return true; }
};
const writePreference = (on) => {
  try { localStorage.setItem(STORAGE_KEY, on ? "on" : "off"); } catch { /* modo privado */ }
};

/**
 * @param {object} o
 * @param {Record<string, object>} o.tracks  SOUNDTRACK
 * @param {object} o.el  referencias del DOM del dial
 */
export function createMusic({ tracks, el }) {
  let enabled = readPreference();
  let unlocked = false;      // hubo un gesto del visitante que permite sonido
  let slug = null;           // parada actual
  let settleTimer = null;
  let startTimer = null;
  let hiddenPause = false;
  let failed = false;

  /* ---------- Estado visible ---------- */

  function setState(state) {
    // idle · loading · playing · off · blocked · unavailable
    el.root.dataset.state = state;
    const apiUnavailable = state === "unavailable" && failed;
    const on = state !== "off" && state !== "unavailable";
    if (el.toggle) {
      el.toggle.disabled = apiUnavailable;
      el.toggle.setAttribute("aria-pressed", String(on && enabled));
      const labels = {
        idle: "Activar la banda sonora",
        blocked: "Activar la banda sonora",
        loading: "Silenciar la banda sonora",
        playing: "Silenciar la banda sonora",
        off: "Activar la banda sonora",
        unavailable: apiUnavailable
          ? "Audio embebido no disponible; abre la ficha para escuchar en YouTube"
          : "Banda sonora no disponible",
      };
      const label = labels[state] || labels.idle;
      el.toggle.setAttribute("aria-label", label);
      el.toggle.title = label;
    }
    if (el.status) {
      const text = {
        idle: "Escuchar",
        blocked: "Toca para oír",
        loading: "Sintonizando…",
        playing: "Sonando",
        off: "Silenciado",
        unavailable: "Sin audio",
      };
      el.status.textContent = text[state] || "";
    }
  }

  /** Ficha visible: la pieza principal o, si suena el respaldo, la que realmente suena. */
  function metaFor(track, backup) {
    if (!track || !backup) return track;
    return { ...track, ...(track.backup || {}), videoId: track.backupId, start: 0 };
  }

  function renderMeta(track) {
    if (!track) return;
    if (el.title) el.title.textContent = track.title;
    if (el.artist) el.artist.textContent = track.artist;
    if (el.year) el.year.textContent = track.year;
    if (el.notesTitle) el.notesTitle.textContent = track.title;
    if (el.notesSub) el.notesSub.textContent = `${track.artist} · ${track.year}`;
    if (el.note) el.note.textContent = track.note || "";
    if (el.origin) el.origin.textContent = track.origin || "";
    if (el.link) {
      const t = track.start ? `&t=${track.start}s` : "";
      el.link.href = `https://www.youtube.com/watch?v=${track.videoId}${t}`;
    }
    // reinicia la entrada del texto para que el cambio de pieza se note sin ruido
    if (el.meta) {
      el.meta.classList.remove("swap");
      void el.meta.offsetWidth;
      el.meta.classList.add("swap");
    }
  }

  /* ---------- Reproductores ---------- */

  const decks = [el.deckA, el.deckB].map((mount) => ({
    mount,
    player: null,
    ready: false,
    slug: null,
    videoId: null,
    usedBackup: false,
    failed: false,
    volume: 0,
    fade: null,
  }));
  let active = 0; // índice del deck que suena (o sonará)

  function fadeTo(deck, target, ms, done) {
    if (deck.fade) cancelAnimationFrame(deck.fade.raf);
    const from = deck.volume;
    const t0 = performance.now();
    const step = (now) => {
      const k = Math.min((now - t0) / ms, 1);
      // curva perceptual: el oído percibe el volumen de forma logarítmica
      const e = target > from ? 1 - Math.pow(1 - k, 2) : Math.pow(1 - k, 2);
      deck.volume = target > from ? from + (target - from) * e : target + (from - target) * e;
      try { deck.player.setVolume(Math.round(deck.volume)); } catch { /* reproductor aún no listo */ }
      if (k < 1) deck.fade = { raf: requestAnimationFrame(step) };
      else { deck.fade = null; if (done) done(); }
    };
    deck.fade = { raf: requestAnimationFrame(step) };
  }

  function silence(deck, ms = FADE_OUT_MS) {
    if (!deck.player || !deck.ready) return;
    fadeTo(deck, 0, ms, () => {
      try { deck.player.pauseVideo(); } catch { /* ignorar */ }
    });
  }

  function buildPlayers(YT) {
    return Promise.all(decks.map((deck, i) => new Promise((resolve, reject) => {
      if (!deck.mount) {
        reject(new Error("Falta el contenedor del reproductor"));
        return;
      }
      deck.player = new YT.Player(deck.mount, {
        host: PLAYER_HOST,
        width: "100%",
        height: "100%",
        playerVars: {
          autoplay: 0, controls: 0, disablekb: 1, fs: 0, iv_load_policy: 3,
          modestbranding: 1, playsinline: 1, rel: 0,
          origin: location.origin,
        },
        events: {
          onReady: () => {
            deck.ready = true;
            const frame = deck.player.getIframe();
            frame.setAttribute("title", "Reproductor de la banda sonora");
            frame.setAttribute("tabindex", "-1");
            frame.setAttribute("allow", "autoplay; encrypted-media; picture-in-picture");
            resolve();
          },
          onStateChange: (e) => onState(deck, i, e.data),
          onError: (e) => onError(deck, i, e.data),
        },
      });
    })));
  }

  function onState(deck, i, state) {
    const YT = window.YT;
    if (state === YT.PlayerState.PLAYING) {
      // Si la pieza terminó de cargar cuando ya se silenció o se cambió de parada, callarla.
      if (i !== active || !enabled || !unlocked || document.hidden) {
        silence(deck, 250);
        return;
      }
      clearTimeout(startTimer);
      setState("playing");
      fadeTo(deck, VOLUME, FADE_IN_MS);
    }
    if (state === YT.PlayerState.ENDED && i === active && enabled) {
      // la pieza se repite mientras el visitante permanezca en la parada
      const track = tracks[deck.slug];
      deck.player.seekTo(track ? track.start || 0 : 0, true);
      deck.player.playVideo();
    }
  }

  function onError(deck, i, code) {
    const track = tracks[deck.slug];
    console.warn("Banda sonora: error del reproductor", code, deck.slug);
    if (track && track.backupId && !deck.usedBackup) {
      deck.usedBackup = true;
      deck.videoId = track.backupId;
      deck.volume = 0;
      try { deck.player.setVolume(0); } catch { /* ignorar */ }
      deck.player.loadVideoById({ videoId: track.backupId, startSeconds: 0 });
      // si el respaldo es otra pieza, la ficha debe decirlo
      if (deck.slug === slug) renderMeta(metaFor(track, true));
      return;
    }
    if (i === active) {
      clearTimeout(startTimer);
      deck.failed = true;
      setState("unavailable");
    }
  }

  /** Carga (sin sonar) la pieza de `target` en el deck indicado. */
  function cueDeck(deck, target, autoplay) {
    const track = tracks[target];
    if (!track || !deck.ready) return false;
    deck.slug = target;
    deck.usedBackup = false;
    deck.failed = false;
    deck.videoId = track.videoId;
    deck.volume = 0;
    deck.player.setVolume(0);
    const args = { videoId: track.videoId, startSeconds: track.start || 0 };
    if (autoplay) deck.player.loadVideoById(args);
    else deck.player.cueVideoById(args);
    return true;
  }

  function play(deck) {
    clearTimeout(startTimer);
    const YT = window.YT;
    const currentState = deck.player.getPlayerState ? deck.player.getPlayerState() : -1;
    if (currentState === YT.PlayerState.PLAYING) {
      setState("playing");
      fadeTo(deck, VOLUME, FADE_IN_MS);
      return;
    }
    deck.volume = 0;
    try { deck.player.setVolume(0); } catch { /* ignorar */ }
    setState("loading");
    deck.player.playVideo();
    const checkStarted = (grace) => {
      // Algunos navegadores (Safari, iOS) exigen un gesto directo: se pide uno.
      const s = deck.player.getPlayerState ? deck.player.getPlayerState() : -1;
      if (s === YT.PlayerState.PLAYING) return;
      if (s === YT.PlayerState.BUFFERING && grace) {
        startTimer = setTimeout(() => checkStarted(false), 4500);
        return;
      }
      setState("blocked");
    };
    startTimer = setTimeout(() => checkStarted(true), START_TIMEOUT_MS);
  }

  /** Lleva el sonido a la parada actual con fundido cruzado. */
  function sync() {
    if (failed || !slug || !tracks[slug]) return;
    const current = decks[active];
    if (!current.ready) return;
    if (!enabled || !unlocked || document.hidden) {
      // sin permiso para sonar: sólo dejar preparada la pieza en el deck activo
      if (current.slug !== slug) {
        silence(current, 300);
        cueDeck(current, slug, false);
      }
      if (!enabled) setState("off");
      else if (!unlocked) setState("idle");
      return;
    }
    if (current.slug === slug) {
      if (current.failed) { setState("unavailable"); return; }
      const s = current.player.getPlayerState();
      if (s !== window.YT.PlayerState.PLAYING || current.volume < VOLUME - 1) play(current);
      return;
    }
    // fundido cruzado hacia el otro deck
    const nextIndex = 1 - active;
    const incoming = decks[nextIndex];
    silence(current);
    active = nextIndex;
    cueDeck(incoming, slug, true);
    play(incoming);
    el.root.dataset.deck = String(active);
  }

  /* ---------- API pública ---------- */

  const api = {
    /** La parada cambió: actualizar ficha de inmediato, sonido al asentarse. */
    cue(nextSlug) {
      slug = nextSlug;
      const playing = decks.find((d) => d.slug === nextSlug);
      renderMeta(metaFor(tracks[nextSlug], playing && playing.usedBackup));
      el.root.hidden = false;
      clearTimeout(settleTimer);
      if (failed) {
        setState("unavailable");
        return;
      }
      settleTimer = setTimeout(sync, decks[active].slug ? SETTLE_MS : 0);
    },
    /** Llamar desde un gesto del visitante (clic, tecla). */
    unlock() {
      unlocked = true;
      if (!enabled || failed) return;
      clearTimeout(settleTimer);
      if (!decks[active].ready) { ensure().then(sync); return; }
      sync();
    },
    /** Cambia la preferencia sin arrancar sonido si todavía no hubo gesto en el recorrido. */
    setEnabled(on) {
      enabled = Boolean(on);
      writePreference(enabled);
      if (failed) {
        setState("unavailable");
        return;
      }
      if (!enabled) {
        decks.forEach((d) => silence(d, 700));
        clearTimeout(startTimer);
        setState("off");
        return;
      }
      if (!unlocked) {
        setState("idle");
        const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 600));
        idle(() => ensure().then(sync));
        return;
      }
      if (!decks[active].ready) { setState("loading"); ensure().then(sync); return; }
      sync();
    },
    toggle() {
      if (failed) {
        setState("unavailable");
        return;
      }
      const state = el.root.dataset.state;
      // Si aún no suena (enlace directo o bloqueo del navegador), pulsar activa el sonido.
      const needsStart = !enabled || !unlocked || state === "idle" || state === "blocked";
      unlocked = true; // pulsar el control es en sí un gesto
      if (!needsStart) {
        enabled = false;
        writePreference(false);
        decks.forEach((d) => silence(d, 700));
        clearTimeout(startTimer);
        setState("off");
        return;
      }
      enabled = true;
      writePreference(true);
      if (!decks[active].ready) { setState("loading"); ensure().then(sync); return; }
      sync();
    },
    get enabled() { return enabled; },
  };

  /* ---------- Arranque perezoso ---------- */

  let ensuring = null;
  function ensure() {
    if (ensuring) return ensuring;
    ensuring = loadApi()
      .then(buildPlayers)
      .then(() => {
        // Con la portada abierta, dejar lista la primera pieza: el clic de
        // «Comenzar» podrá hacerla sonar dentro del mismo gesto.
        if (!slug) cueDeck(decks[active], Object.keys(tracks)[0], false);
      })
      .catch((err) => {
        failed = true;
        clearTimeout(startTimer);
        console.warn("Banda sonora no disponible:", err);
        setState("unavailable");
        if (el.toggle) el.toggle.disabled = true;
        if (slug) el.root.hidden = false;
      });
    return ensuring;
  }

  if (el.toggle) el.toggle.addEventListener("click", () => api.toggle());

  /* Ficha desplegable explícita (clic, táctil y teclado), inerte al cerrarse. */
  const notes = el.notes !== undefined
    ? el.notes
    : (el.infoBtn && typeof document !== "undefined"
      ? document.getElementById(el.infoBtn.getAttribute("aria-controls") || "")
      : null);

  if (el.infoBtn) {
    const setOpen = (open) => {
      el.root.classList.toggle("open", open);
      el.infoBtn.setAttribute("aria-expanded", String(open));
      if (notes) notes.inert = !open;
    };
    setOpen(false);
    el.infoBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      setOpen(!el.root.classList.contains("open"));
    });
    document.addEventListener("click", (e) => {
      if (el.root.classList.contains("open") && !el.root.contains(e.target)) setOpen(false);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && el.root.classList.contains("open")) {
        setOpen(false);
        el.infoBtn.focus();
      }
    });
  } else if (notes) {
    notes.inert = true;
  }

  document.addEventListener("visibilitychange", () => {
    const deck = decks[active];
    if (!deck.ready || !enabled || !unlocked) return;
    if (document.hidden) {
      hiddenPause = true;
      silence(deck, 400);
    } else if (hiddenPause) {
      hiddenPause = false;
      sync();
    }
  });

  setState(enabled ? "idle" : "off");
  // Preparar la API en reposo para que el primer gesto pueda sonar al instante.
  if (enabled) {
    const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 1200));
    idle(() => ensure().then(sync));
  }

  return api;
}
