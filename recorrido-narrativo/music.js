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
const FADE_IN_MS = 2200;
const FADE_OUT_MS = 1400;
const SETTLE_MS = 420;                    // espera breve al pasar paradas rápido
const START_TIMEOUT_MS = 6500;            // si tampoco arranca el respaldo, pide gesto directo
const DEFAULT_STALL_MS = 3400;            // si el video principal queda mudo en -1, prueba respaldo

let apiPromise = null;

function unrefTimer(t) {
  if (t && typeof t === "object" && typeof t.unref === "function") t.unref();
  return t;
}

/** Carga la API de YouTube una sola vez; rechaza si no llega a tiempo. */
function loadApi() {
  if (apiPromise) return apiPromise;
  apiPromise = new Promise((resolve, reject) => {
    if (window.YT && window.YT.Player) { resolve(window.YT); return; }
    const timer = unrefTimer(setTimeout(() => reject(new Error("La API de YouTube no respondió")), 15000));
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
 * @param {number} [o.stallTimeoutMs]  tiempo antes de conmutar a respaldo ante bloqueo silencioso (-1)
 */
export function createMusic({ tracks, el, stallTimeoutMs = DEFAULT_STALL_MS }) {
  let enabled = readPreference();
  let unlocked = false;      // hubo un gesto del visitante que permite sonido
  let primedOther = false;   // habilita el deck secundario dentro del primer gesto para Safari/móvil
  let slug = null;           // parada actual
  let settleTimer = null;
  let startTimer = null;
  let hiddenPause = false;
  let failed = false;
  const trackKeys = Object.keys(tracks);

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
          : "Reintentar la banda sonora",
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
    phase: "idle", // "idle" | "cueing" | "cued" | "loading" | "playing"
    usedBackup: false,
    failed: false,
    volume: 0,
    fade: null,
  }));
  let active = 0;

  function fadeTo(deck, target, ms, done) {
    if (deck.fade) cancelAnimationFrame(deck.fade.raf);
    const from = deck.volume;
    const t0 = performance.now();
    const step = (now) => {
      const k = Math.min((now - t0) / ms, 1);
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
    if (deck.phase === "loading") deck.phase = "cued";
    fadeTo(deck, 0, ms, () => {
      try { deck.player.pauseVideo(); } catch { /* ignorar */ }
    });
  }

  function buildPlayers(YT) {
    const firstSlug = slug && tracks[slug] ? slug : trackKeys[0];
    const secondSlug = trackKeys.find((k) => k !== firstSlug) || firstSlug;
    const initSlugs = [firstSlug, secondSlug];
    const hasHttpOrigin = typeof location !== "undefined" && typeof location.origin === "string" && /^https?:\/\//.test(location.origin);

    return Promise.all(decks.map((deck, i) => new Promise((resolve, reject) => {
      if (!deck.mount) {
        reject(new Error("Falta el contenedor del reproductor"));
        return;
      }
      const initSlug = initSlugs[i];
      const initTrack = tracks[initSlug];
      const initVideoId = initTrack ? initTrack.videoId : undefined;
      deck.slug = initSlug || null;
      deck.videoId = initVideoId || null;
      deck.phase = initVideoId ? "cued" : "idle";

      const playerVars = {
        autoplay: 0,
        controls: 0,
        disablekb: 1,
        fs: 0,
        iv_load_policy: 3,
        modestbranding: 1,
        playsinline: 1,
        rel: 0,
      };
      if (hasHttpOrigin) playerVars.origin = location.origin;
      if (initTrack && initTrack.start) playerVars.start = initTrack.start;

      deck.player = new YT.Player(deck.mount, {
        host: PLAYER_HOST,
        width: "100%",
        height: "100%",
        videoId: initVideoId,
        playerVars,
        events: {
          onReady: () => {
            deck.ready = true;
            try { deck.player.setVolume(0); } catch { /* ignorar */ }
            const frame = deck.player.getIframe && deck.player.getIframe();
            if (frame && frame.setAttribute) {
              frame.setAttribute("title", "Reproductor de la banda sonora");
              frame.setAttribute("tabindex", "-1");
              frame.setAttribute("allow", "autoplay; encrypted-media; picture-in-picture");
              frame.setAttribute("referrerpolicy", "strict-origin-when-cross-origin");
            }
            resolve();
          },
          onStateChange: (e) => onState(deck, i, e.data),
          onError: (e) => onError(deck, i, e.data),
        },
      });
    })));
  }

  function tryBackup(deck, i) {
    const track = tracks[deck.slug];
    if (!track || !track.backupId || deck.usedBackup) return false;
    deck.usedBackup = true;
    deck.failed = false;
    deck.videoId = track.backupId;
    deck.phase = "loading";
    deck.volume = 0;
    try {
      if (deck.player.unMute) deck.player.unMute();
      deck.player.setVolume(0);
    } catch { /* ignorar */ }
    deck.player.loadVideoById({ videoId: track.backupId, startSeconds: 0 });
    if (deck.slug === slug) renderMeta(metaFor(track, true));
    if (i === active && enabled && unlocked) armStartWatchdog(deck, i);
    return true;
  }

  function armStartWatchdog(deck, i) {
    clearTimeout(startTimer);
    const YT = window.YT;
    const waitMs = deck.usedBackup ? START_TIMEOUT_MS : stallTimeoutMs;
    startTimer = unrefTimer(setTimeout(() => {
      if (i !== active || !enabled || !unlocked || document.hidden) return;
      const s = deck.player.getPlayerState ? deck.player.getPlayerState() : -1;
      if (s === YT.PlayerState.PLAYING) return;
      // Si el video principal quedó mudo en -1 (bloqueo silencioso Content-ID), probar respaldo automáticamente
      if (!deck.usedBackup && s !== YT.PlayerState.BUFFERING && tryBackup(deck, i)) {
        return;
      }
      if (s === YT.PlayerState.BUFFERING) {
        startTimer = unrefTimer(setTimeout(() => {
          const s2 = deck.player.getPlayerState ? deck.player.getPlayerState() : -1;
          if (s2 === YT.PlayerState.PLAYING) return;
          if (!deck.usedBackup && tryBackup(deck, i)) return;
          setState("blocked");
        }, 4200));
        return;
      }
      setState("blocked");
    }, waitMs));
  }

  function onState(deck, i, state) {
    const YT = window.YT;
    if (!YT) return;
    if (state === YT.PlayerState.PLAYING) {
      deck.phase = "playing";
      deck.failed = false;
      if (i !== active || !enabled || !unlocked || document.hidden) {
        silence(deck, 250);
        return;
      }
      clearTimeout(startTimer);
      try { if (deck.player.unMute) deck.player.unMute(); } catch { /* ignorar */ }
      setState("playing");
      fadeTo(deck, VOLUME, FADE_IN_MS);
      return;
    }
    if (state === YT.PlayerState.CUED) {
      deck.phase = "cued";
      // Si un cueVideoById en vuelo acaba de asentarse cuando el visitante ya activó el sonido, arrancarlo de inmediato
      if (i === active && enabled && unlocked && !document.hidden) {
        play(deck, i);
      }
      return;
    }
    if (state === YT.PlayerState.ENDED && i === active && enabled) {
      const track = tracks[deck.slug];
      const startAt = deck.usedBackup ? 0 : (track ? track.start || 0 : 0);
      deck.player.seekTo(startAt, true);
      deck.player.playVideo();
    }
  }

  function onError(deck, i, code) {
    // Ignora error 2 espurio si el iframe aún no tenía videoId asignado o no es el deck activo
    if (code === 2 && (!deck.videoId || deck.phase === "idle")) return;
    console.warn("Banda sonora: error del reproductor", code, deck.slug);
    if (tryBackup(deck, i)) return;
    if (i === active) {
      clearTimeout(startTimer);
      deck.failed = true;
      deck.phase = "idle";
      setState("unavailable");
    }
  }

  /** Carga la pieza de `target` en el deck indicado (`autoplay = true` usa `loadVideoById`, que ya inicia reproducción). */
  function cueDeck(deck, i, target, autoplay) {
    const track = tracks[target];
    if (!track || !deck.ready) return false;
    deck.slug = target;
    deck.usedBackup = false;
    deck.failed = false;
    deck.videoId = track.videoId;
    deck.volume = 0;
    try {
      if (autoplay && deck.player.unMute) deck.player.unMute();
      deck.player.setVolume(0);
    } catch { /* ignorar */ }
    const args = { videoId: track.videoId, startSeconds: track.start || 0 };
    if (autoplay) {
      deck.phase = "loading";
      setState("loading");
      deck.player.loadVideoById(args);
      armStartWatchdog(deck, i);
    } else {
      deck.phase = "cueing";
      deck.player.cueVideoById(args);
    }
    return true;
  }

  function play(deck, i = active) {
    const YT = window.YT;
    const currentState = deck.player.getPlayerState ? deck.player.getPlayerState() : -1;
    if (currentState === YT.PlayerState.PLAYING && deck.phase === "playing") {
      setState("playing");
      fadeTo(deck, VOLUME, FADE_IN_MS);
      return;
    }
    // Si un cueVideoById aún está en vuelo (evita error 2 "api.invalidparam"), promover limpiamente a loadVideoById
    if (deck.phase === "cueing" || !deck.videoId) {
      cueDeck(deck, i, deck.slug || slug, true);
      return;
    }
    deck.phase = "loading";
    deck.volume = 0;
    try {
      if (deck.player.unMute) deck.player.unMute();
      deck.player.setVolume(0);
    } catch { /* ignorar */ }
    setState("loading");
    deck.player.playVideo();
    armStartWatchdog(deck, i);
  }

  /** Habilita en silencio el deck secundario dentro del primer gesto directo (Safari / iOS). */
  function primeInactiveDeck() {
    if (primedOther) return;
    const other = decks[1 - active];
    if (!other || !other.ready || !other.player) return;
    primedOther = true;
    try {
      if (other.player.mute) other.player.mute();
      other.player.setVolume(0);
      other.player.playVideo();
      unrefTimer(setTimeout(() => {
        if (decks[active] === other) return;
        try {
          other.player.pauseVideo();
          if (other.player.unMute) other.player.unMute();
          other.player.setVolume(0);
        } catch { /* ignorar */ }
      }, 120));
    } catch { /* ignorar */ }
  }

  /** Lleva el sonido a la parada actual con fundido cruzado. */
  function sync() {
    if (failed || !slug || !tracks[slug]) return;
    const current = decks[active];
    if (!current.ready) return;
    if (!enabled || !unlocked || document.hidden) {
      if (current.slug !== slug) {
        silence(current, 300);
        cueDeck(current, active, slug, false);
      }
      if (!enabled) setState("off");
      else if (!unlocked) setState("idle");
      return;
    }
    if (current.slug === slug) {
      if (current.failed) { setState("unavailable"); return; }
      const s = current.player.getPlayerState ? current.player.getPlayerState() : -1;
      if (s !== window.YT.PlayerState.PLAYING || current.volume < VOLUME - 1) {
        play(current, active);
      }
      return;
    }
    // Fundido cruzado hacia el otro deck (loadVideoById arranca por sí solo sin doble playVideo espurio)
    const nextIndex = 1 - active;
    const incoming = decks[nextIndex];
    silence(current);
    active = nextIndex;
    cueDeck(incoming, active, slug, true);
    el.root.dataset.deck = String(active);
  }

  /* ---------- API pública ---------- */

  const api = {
    /** La parada cambió: actualizar ficha de inmediato; si ya hay gesto, sintonizar con mínima latencia. */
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
      // Si el visitante acaba de desbloquear o aún no sonaba nada, sintonizar sin demora
      if (!decks[active].slug || (enabled && unlocked && decks[active].phase !== "playing")) {
        sync();
        return;
      }
      settleTimer = unrefTimer(setTimeout(sync, SETTLE_MS));
    },
    /** Llamar desde un gesto del visitante (clic, tecla). */
    unlock() {
      unlocked = true;
      if (!enabled || failed) return;
      clearTimeout(settleTimer);
      if (!decks[active].ready) {
        if (slug) setState("loading");
        ensure().then(() => {
          primeInactiveDeck();
          sync();
        });
        return;
      }
      primeInactiveDeck();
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
        const idle = window.requestIdleCallback || ((fn) => unrefTimer(setTimeout(fn, 200)));
        idle(() => ensure().then(sync));
        return;
      }
      if (!decks[active].ready) { setState("loading"); ensure().then(sync); return; }
      sync();
    },
    toggle() {
      if (failed) {
        // Permite reintentar si falló la carga previa de la API por red intermitente
        failed = false;
        ensuring = null;
      }
      const state = el.root.dataset.state;
      // Si aún no suena (enlace directo, bloqueo del navegador o pista no disponible), pulsar activa/reintenta el sonido.
      const needsStart = !enabled || !unlocked || state === "idle" || state === "blocked" || state === "unavailable";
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
      clearTimeout(settleTimer);
      const current = decks[active];
      if (state === "unavailable" || current.failed) {
        current.failed = false;
        current.usedBackup = false;
        current.phase = "idle";
        current.slug = null;
        if (slug && tracks[slug]) renderMeta(tracks[slug]);
      }
      if (!current.ready) {
        setState("loading");
        ensure().then(() => {
          primeInactiveDeck();
          sync();
        });
        return;
      }
      primeInactiveDeck();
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
        if (slug && tracks[slug] && decks[active].slug !== slug && (!enabled || !unlocked)) {
          cueDeck(decks[active], active, slug, false);
        }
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
  // Preparar la API con timeout corto en reposo para que los iframes estén listos antes del primer clic.
  if (enabled) {
    const idle = window.requestIdleCallback || ((fn) => unrefTimer(setTimeout(fn, 120)));
    idle(() => ensure().then(sync), { timeout: 200 });
  }

  return api;
}
