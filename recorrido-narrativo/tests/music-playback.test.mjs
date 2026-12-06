import test from "node:test";
import assert from "node:assert/strict";

function setupDom() {
  const mkEl = (id) => {
    const listeners = {};
    const attrs = {};
    const classes = new Set();
    return {
      id,
      hidden: false,
      disabled: false,
      inert: false,
      textContent: "",
      href: "",
      dataset: { state: "idle", deck: "0" },
      offsetWidth: 100,
      classList: {
        add: (...c) => c.forEach((x) => classes.add(x)),
        remove: (...c) => c.forEach((x) => classes.delete(x)),
        toggle: (c, force) => {
          const on = force === undefined ? !classes.has(c) : Boolean(force);
          if (on) classes.add(c); else classes.delete(c);
          return on;
        },
        contains: (c) => classes.has(c),
      },
      setAttribute: (k, v) => { attrs[k] = String(v); },
      getAttribute: (k) => attrs[k] ?? null,
      addEventListener: (ev, fn) => { (listeners[ev] ||= []).push(fn); },
      click() { (listeners.click || []).forEach((fn) => fn({ stopPropagation() {}, target: this })); },
      contains: () => false,
    };
  };

  const el = {
    root: mkEl("radio"),
    meta: mkEl("radio-meta"),
    title: mkEl("radio-title"),
    artist: mkEl("radio-artist"),
    year: mkEl("radio-year"),
    notes: mkEl("radio-notes"),
    notesTitle: mkEl("radio-notes-title"),
    notesSub: mkEl("radio-notes-sub"),
    note: mkEl("radio-note"),
    origin: mkEl("radio-origin"),
    link: mkEl("radio-link"),
    status: mkEl("radio-status"),
    toggle: mkEl("btn-sound"),
    infoBtn: mkEl("btn-radio-info"),
    deckA: mkEl("yt-a"),
    deckB: mkEl("yt-b"),
  };
  return el;
}

function installFakeBrowser({ stallVideoIds = new Set() } = {}) {
  const storage = new Map();
  const players = [];

  class FakeYTPlayer {
    constructor(mount, cfg) {
      this.mount = mount;
      this.cfg = cfg;
      this.videoId = cfg.videoId || "";
      this.state = -1;
      this.vol = 100;
      this.muted = false;
      this.iframe = {
        setAttribute() {},
      };
      players.push(this);
      setTimeout(() => {
        if (cfg.events?.onReady) cfg.events.onReady({ target: this });
      }, 5);
    }
    getIframe() { return this.iframe; }
    getPlayerState() { return this.state; }
    getVideoData() { return { video_id: this.videoId }; }
    setVolume(v) { this.vol = v; }
    mute() { this.muted = true; }
    unMute() { this.muted = false; }
    pauseVideo() {
      if (this.state === 1) {
        this.state = 2;
        this.cfg.events?.onStateChange?.({ target: this, data: 2 });
      }
    }
    cueVideoById({ videoId }) {
      // Mirrors real YouTube iframe postMessage latency (~40ms):
      // videoId inside the iframe is NOT updated until the async cue settles!
      setTimeout(() => {
        this.videoId = videoId;
        this.state = 5; // YT.PlayerState.CUED
        this.cfg.events?.onStateChange?.({ target: this, data: 5 });
      }, 40);
    }
    loadVideoById({ videoId }) {
      setTimeout(() => {
        this.videoId = videoId;
        if (stallVideoIds.has(videoId)) {
          // Simulates Content-ID silent -1 stall (never transitions to PLAYING, never fires onError)
          this.state = -1;
          this.cfg.events?.onStateChange?.({ target: this, data: -1 });
          return;
        }
        this.state = 3;
        this.cfg.events?.onStateChange?.({ target: this, data: 3 });
        setTimeout(() => {
          // Only transition to PLAYING if not clobbered by a later CUED state!
          if (this.state === 3 && this.videoId === videoId) {
            this.state = 1;
            this.cfg.events?.onStateChange?.({ target: this, data: 1 });
          }
        }, 15);
      }, 15);
    }
    playVideo() {
      // Mirrors exact real YouTube behavior observed in trace:
      // calling playVideo() while iframe still has empty video_id ("") fires onError(2) ("api.invalidparam")!
      if (!this.videoId) {
        setTimeout(() => {
          this.cfg.events?.onError?.({ target: this, data: 2 });
        }, 5);
        return;
      }
      if (stallVideoIds.has(this.videoId)) {
        this.state = -1;
        return;
      }
      setTimeout(() => {
        this.state = 1;
        this.cfg.events?.onStateChange?.({ target: this, data: 1 });
      }, 10);
    }
  }

  globalThis.window = {
    YT: {
      Player: FakeYTPlayer,
      PlayerState: { UNSTARTED: -1, ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
    },
    location: { origin: "https://nestorfernando3.github.io" },
    requestIdleCallback: (fn) => setTimeout(fn, 5),
  };
  globalThis.location = globalThis.window.location;
  globalThis.localStorage = {
    getItem: (k) => storage.get(k) ?? null,
    setItem: (k, v) => storage.set(k, String(v)),
  };
  globalThis.document = {
    hidden: false,
    head: { appendChild() {} },
    createElement: () => ({ setAttribute() {} }),
    getElementById: () => null,
    addEventListener() {},
  };
  globalThis.requestAnimationFrame = (fn) => setTimeout(() => fn(performance.now()), 8);
  globalThis.cancelAnimationFrame = (id) => clearTimeout(id);

  return { players };
}

const SAMPLE_TRACKS = {
  "banco-dugand": {
    videoId: "sQ0ImscDLus",
    backupId: "UXd_VFWh934",
    start: 0,
    title: "Tres lindas cubanas",
    artist: "Sexteto Habanero",
    year: "1926",
    note: "Son de 1926.",
    backup: { title: "No hay quien pase", year: "c. 1925–1931" },
  },
  "intendencia-fluvial": {
    videoId: "STALLED_VID",
    backupId: "WORKING_BKP",
    start: 0,
    title: "Lágrimas negras",
    artist: "Trío Matamoros",
    year: "1931",
    note: "Bolero-son.",
    backup: { title: "Son de la loma", year: "1930" },
  },
};

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

test("clicking Escuchar while initial cueVideoById is in flight plays main track without false onError(2) backup swap", async () => {
  installFakeBrowser();
  const { createMusic } = await import(`../music.js?t=${Date.now()}-1`);
  const el = setupDom();
  const music = createMusic({ tracks: SAMPLE_TRACKS, el });

  music.cue("banco-dugand");
  // Wait 20ms: players ready & cueVideoById("sQ0ImscDLus") dispatched, but 40ms postMessage hasn't settled yet!
  await wait(20);
  // Visitor clicks #btn-sound ("Escuchar")!
  el.toggle.click();
  await wait(120);

  assert.equal(el.root.dataset.state, "playing", `expected playing, got ${el.root.dataset.state}`);
  assert.equal(el.title.textContent, "Tres lindas cubanas", "must play primary track without false error-2 swap to No hay quien pase");
});

test("clicking #btn-sound when already unlocked and in unavailable state retries playback instead of locking into off", async () => {
  installFakeBrowser();
  const { createMusic } = await import(`../music.js?t=${Date.now()}-2`);
  const el = setupDom();
  const music = createMusic({ tracks: SAMPLE_TRACKS, el });

  music.cue("banco-dugand");
  await wait(80);
  // First user gesture unlocks music
  music.unlock();
  await wait(60);
  // Simulate a transient track failure that put the UI into unavailable while unlocked === true
  el.root.dataset.state = "unavailable";
  el.toggle.click();
  await wait(80);

  assert.equal(el.root.dataset.state, "playing", `clicking sound button in unavailable state should retry and play, got ${el.root.dataset.state}`);
});

test("when primary videoId silently stalls at UNSTARTED (-1), watchdog automatically falls back to backupId and plays", async () => {
  installFakeBrowser({ stallVideoIds: new Set(["STALLED_VID"]) });
  const { createMusic } = await import(`../music.js?t=${Date.now()}-3`);
  const el = setupDom();
  const music = createMusic({ tracks: SAMPLE_TRACKS, el, stallTimeoutMs: 60 });

  music.cue("intendencia-fluvial");
  await wait(70);
  el.toggle.click();
  await wait(160);

  assert.equal(el.root.dataset.state, "playing", `expected automatic fallback to play backup track, got ${el.root.dataset.state}`);
  assert.equal(el.title.textContent, "Son de la loma", "metadata must reflect the backup track that is actually playing");
});
