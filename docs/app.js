const audio = document.querySelector("#audio");
const viewEl = document.querySelector("#view");
const tagList = document.querySelector("#tag-list");
const searchInput = document.querySelector("#search");
const panel = document.querySelector("#panel");
const panelBody = document.querySelector("#panel-body");
const shell = document.querySelector(".shell");

const NUEVOS_DIAS = 15;
const LS_NUEVOS_DIAS = "ml-nuevos-dias";

const state = {
  tracks: [],
  tags: [],
  view: "inicio",
  tag: "",
  query: "",
  queue: [],
  index: -1,
  shuffle: false,
  repeat: "off",
  tab: "letra",
  likes: new Set(JSON.parse(localStorage.getItem("suno-likes") || "[]")),
  recent: JSON.parse(localStorage.getItem("suno-recent") || "[]"),
  lyrics: new Map(),
  karaokeTimelines: new Map(),
  karaokeMeta: new Map(),
  karaokeDomCache: new Map(),
  karaokeOffsetsByTrack: (() => {
    try {
      return JSON.parse(localStorage.getItem("suno-karaoke-offsets") || "{}");
    } catch {
      return {};
    }
  })(),
  karaokeActive: -1,
  audioLeadSec: 0,
  seeking: false,
  localApi: "",
  nuevos: [],
  nuevosDias: NUEVOS_DIAS,
  syncing: false,
  tieneSesion: false,
  embedTimer: 0,
  embedTick: 0,
  embedStarted: 0,
  usingEmbed: false,
  embedPool: new Map(),
  warmVisibleTimer: 0,
  hoverWarmTimer: 0,
  karaokeRaf: 0,
  karaokeScrollAt: 0,
  prefetching: new Set(),
};

const EMBED_POOL_MAX = 8;
const SUNO_AUTOPLAY_LEAD = 1.15;
const MODEL_EMBED_LEAD = [
  [/v4|chirp|auk/i, 1.05],
  [/v3\.5/i, 1.1],
  [/v3/i, 1.16],
  [/v2/i, 1.22],
  [/alpha|beta/i, 1.12],
];
const CLOUDFRONT_CLIP = (id) => `https://d2lwuy8qc234o3.cloudfront.net/1/clip/${encodeURIComponent(id)}.m4a`;

const PLAY = `<svg viewBox="0 0 24 24"><path d="M8 5v14l12-7z"/></svg>`;
const PAUSE = `<svg viewBox="0 0 24 24"><path d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>`;

function formatTime(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
  const total = Math.floor(seconds);
  const minutes = Math.floor(total / 60);
  const rest = String(total % 60).padStart(2, "0");
  return `${minutes}:${rest}`;
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString("es-AR", { day: "numeric", month: "short", year: "numeric" });
}

function hue(text) {
  let hash = 0;
  for (const char of text) hash = (hash * 33 + char.charCodeAt(0)) >>> 0;
  return hash % 360;
}

function coverStyle(track) {
  const color = `hsl(${hue(track.titulo)} 42% 32%)`;
  const safeUrl = String(track.portada || "").replaceAll("'", "%27");
  if (!safeUrl) return `background-color:${color}`;
  return `background-color:${color};background-image:url('${safeUrl}');background-size:cover;background-position:center`;
}

function currentTrack() {
  return state.queue[state.index] || null;
}

function isEmbedPlaying() {
  return state.usingEmbed && Boolean(state.embedStarted);
}

function isPlaybackPaused() {
  if (isEmbedPlaying()) return false;
  if (!currentTrack()) return true;
  return audio.paused;
}

function isTrackPlaying(track) {
  if (!track || currentTrack()?.id !== track.id) return false;
  return isEmbedPlaying() || !audio.paused;
}

function matchesQuery(track, query) {
  if (!query) return true;
  const haystack = `${track.titulo} ${track.estilo} ${track.etiquetas.join(" ")} ${track.autor}`.toLowerCase();
  return query.split(/\s+/).every((word) => haystack.includes(word));
}

function clampNuevosDias(n) {
  if (!Number.isFinite(n)) return NUEVOS_DIAS;
  return Math.min(365, Math.max(1, Math.round(n)));
}

function loadNuevosDiasFromStorage() {
  const raw = localStorage.getItem(LS_NUEVOS_DIAS);
  if (raw === null || raw === "") return null;
  const n = Number(raw);
  if (!Number.isFinite(n)) return null;
  return clampNuevosDias(n);
}

function saveNuevosDiasToStorage(n) {
  const v = clampNuevosDias(n);
  localStorage.setItem(LS_NUEVOS_DIAS, String(v));
  state.nuevosDias = v;
  return v;
}

function nuevosDiasVentana() {
  const local = loadNuevosDiasFromStorage();
  if (local !== null) return local;
  const fromPayload = Number(state.nuevosDias);
  return Number.isFinite(fromPayload) && fromPayload > 0 ? fromPayload : NUEVOS_DIAS;
}

function isRecentCreated(iso) {
  if (!iso) return false;
  const created = new Date(iso);
  if (Number.isNaN(created.getTime())) return false;
  const ageMs = Date.now() - created.getTime();
  if (ageMs < 0) return false;
  return ageMs <= nuevosDiasVentana() * 86400000;
}

function trackIsNuevo(track) {
  if (state.nuevos.includes(track.id)) return true;
  return isRecentCreated(track.creado);
}

function visibleTracks() {
  const query = state.query.trim().toLowerCase();
  return state.tracks.filter((track) => {
    if (state.view === "gustos" && !state.likes.has(track.id)) return false;
    if (state.view === "nuevos" && !trackIsNuevo(track)) return false;
    if (state.tag && !track.etiquetas.includes(state.tag)) return false;
    return matchesQuery(track, query);
  });
}

function byId(id) {
  return state.tracks.find((track) => track.id === id);
}

function saveLikes() {
  localStorage.setItem("suno-likes", JSON.stringify([...state.likes]));
}

function updateLikesBadge() {
  const count = state.likes.size;
  document.querySelectorAll("[data-likes-badge]").forEach((badge) => {
    badge.textContent = String(count);
    badge.hidden = count === 0;
  });
}

function paintLikeButtons(track) {
  const currentId = track?.id || currentTrack()?.id || "";
  document.querySelectorAll("#like-btn, #ficha-like").forEach((button) => {
    const on = Boolean(currentId && state.likes.has(currentId));
    button.classList.toggle("is-on", on);
    button.textContent = on ? "♥" : "♡";
    button.setAttribute("aria-pressed", on ? "true" : "false");
  });
  document.querySelectorAll("[data-like]").forEach((button) => {
    const liked = state.likes.has(button.dataset.like);
    button.classList.toggle("is-on", liked);
    button.textContent = liked ? "♥" : "♡";
    button.setAttribute("aria-pressed", liked ? "true" : "false");
  });
}

function toggleLike(trackId) {
  if (!trackId) return;
  if (state.likes.has(trackId)) state.likes.delete(trackId);
  else state.likes.add(trackId);
  saveLikes();
  updateLikesBadge();
  paintLikeButtons(byId(trackId));
  paintPlayer();
  if (state.view === "gustos" || state.view === "inicio") render();
}

function seedLikesFromCatalog() {
  let added = false;
  for (const track of state.tracks) {
    if (track.me_gusta && !state.likes.has(track.id)) {
      state.likes.add(track.id);
      added = true;
    }
  }
  if (added) saveLikes();
  updateLikesBadge();
}

function remember(track) {
  state.recent = [track.id, ...state.recent.filter((id) => id !== track.id)].slice(0, 24);
  localStorage.setItem("suno-recent", JSON.stringify(state.recent));
}

function syncNavUi(name, tag = "") {
  document.querySelectorAll(".sidebar .nav-btn, .mobile-nav [data-view]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.view === name && !tag);
  });
  document.querySelectorAll(".tag-btn").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.tag === tag);
  });
}

/** Cambia la vista del catálogo sin pausar ni cambiar el tema en reproducción. */
function navigateTo(name, { tag = "", clearSearch = true } = {}) {
  state.view = name;
  state.tag = tag;
  if (clearSearch) {
    state.query = "";
    searchInput.value = "";
  }
  syncNavUi(name, tag);
  closeFicha();
  render();
  paintPlayer();
}

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Buenos días";
  if (hour < 19) return "Buenas tardes";
  return "Buenas noches";
}

function card(track) {
  const playing = isTrackPlaying(track);
  const liked = state.likes.has(track.id);
  return `
    <article class="card" data-id="${track.id}">
      <div class="card-cover" style="${coverStyle(track)}"></div>
      <button class="card-like ${liked ? "is-on" : ""}" data-like="${track.id}" aria-label="Me gusta" aria-pressed="${liked}">${liked ? "♥" : "♡"}</button>
      <button class="play-fab" data-play="${track.id}" aria-label="Reproducir">${playing ? PAUSE : PLAY}</button>
      <h3>${escapeHtml(track.titulo)}${trackIsNuevo(track) ? '<span class="badge-new">NUEVO</span>' : ""}</h3>
      <p>${escapeHtml(track.etiquetas.slice(0, 2).join(" · ") || track.autor)}</p>
    </article>`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function row(track, index) {
  const playing = isTrackPlaying(track);
  const chips = track.etiquetas.map((tag) => `<span class="chip">${escapeHtml(tag)}</span>`).join("");
  return `
    <tr class="track ${playing ? "is-current" : ""}" data-id="${track.id}">
      <td class="num">${playing ? "▶" : index + 1}</td>
      <td>
        <div class="title-cell">
          <div class="row-cover" style="${coverStyle(track)}"></div>
          <div class="stack">
            <strong>${escapeHtml(track.titulo)}${trackIsNuevo(track) ? '<span class="badge-new">NUEVO</span>' : ""}</strong>
            <span class="muted">${escapeHtml(track.autor)}${track.instrumental ? " · Instrumental" : ""}</span>
          </div>
        </div>
      </td>
      <td><div class="chips">${chips}</div></td>
      <td class="when">${formatDate(track.creado)}</td>
      <td class="dur">${formatTime(track.duracion_seg)}</td>
    </tr>`;
}

function table(tracks, title) {
  if (!tracks.length) {
    return `<div class="empty">No hay temas para mostrar.</div>`;
  }
  const rows = tracks.map((track, index) => row(track, index)).join("");
  return `
    <div class="section-head"><h2>${escapeHtml(title)}</h2><span class="muted">${tracks.length} temas</span></div>
    <table class="list">
      <thead><tr><th>#</th><th>Título</th><th>Estilo</th><th>Fecha</th><th>Duración</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

function rowStrip(title, tracks, action) {
  if (!tracks.length) return "";
  return `
    <section>
      <div class="section-head">
        <h2>${escapeHtml(title)}</h2>
        ${action ? `<button class="linkish" data-jump="${action}">Mostrar todo</button>` : ""}
      </div>
      <div class="cards">${tracks.slice(0, 14).map(card).join("")}</div>
    </section>`;
}

function renderHome() {
  const latest = state.tracks[0];
  const recent = state.recent.map(byId).filter(Boolean);
  const popular = [...state.tracks].sort((a, b) => b.reproducciones - a.reproducciones).slice(0, 14);
  const liked = state.tracks.filter((track) => state.likes.has(track.id));
  const hero = latest
    ? `
      <section class="hero">
        <div class="hero-cover" style="${coverStyle(latest)}">
          <button class="play-fab" data-play="${latest.id}" aria-label="Reproducir">${PLAY}</button>
        </div>
        <div>
          <div class="kicker">Recién bajado</div>
          <h1>${escapeHtml(latest.titulo)}</h1>
          <p>${escapeHtml(latest.estilo_corto || latest.autor)}</p>
          <div class="row-actions">
            <button class="btn-green" data-play-all="recientes">Reproducir</button>
            <button class="btn-ghost" data-jump="biblioteca">Ver biblioteca</button>
          </div>
        </div>
      </section>`
    : `<div class="empty">Todavía no hay temas bajados.</div>`;

  viewEl.innerHTML = `
    <div class="kicker">${greeting()}</div>
    ${hero}
    ${rowStrip("Escuchados hace un rato", recent)}
    ${rowStrip("Los más reproducidos en Suno", popular)}
    ${rowStrip("Últimos ${nuevosDiasVentana()} días en Suno", state.tracks.filter((track) => trackIsNuevo(track)), "nuevos")}
    ${rowStrip("Tus me gusta", liked, "gustos")}
    ${rowStrip("Últimos temas", state.tracks.slice(0, 14), "biblioteca")}`;
}

function renderSettings() {
  const dias = nuevosDiasVentana();
  viewEl.innerHTML = `
    <div class="section-head"><h2>Ajustes</h2></div>
    <section class="settings-panel">
      <label class="settings-label" for="nuevos-dias-input">Días para temas nuevos</label>
      <input id="nuevos-dias-input" class="settings-input" type="number" min="1" max="365" step="1" value="${dias}" />
      <p class="session-help">Los temas creados en Suno dentro de ese período aparecen en Nuevos. Al actualizar la biblioteca se usa el mismo valor.</p>
    </section>`;
}

function render() {
  if (state.view === "ajustes") {
    renderSettings();
    return;
  }
  const tracks = visibleTracks();
  if (state.view === "inicio" && !state.query && !state.tag) {
    renderHome();
    scheduleWarmVisible();
    return;
  }
  if (state.view === "buscar" && !state.query && !state.tag) {
    viewEl.innerHTML = `
      <div class="section-head"><h2>Buscar en la biblioteca</h2></div>
      <div class="cards wrap">${state.tracks.slice(0, 18).map(card).join("")}</div>`;
    scheduleWarmVisible();
    return;
  }
  if (state.view === "gustos" && !tracks.length) {
    viewEl.innerHTML = `<div class="empty">Todavía no marcaste ningún tema. Tocá ♡ en una tarjeta o en la ficha para guardarlo acá.</div>`;
    return;
  }
  const title =
    state.tag ||
    (state.view === "gustos"
      ? "Me gusta"
      : state.view === "nuevos"
        ? `Temas nuevos (últimos ${nuevosDiasVentana()} días)`
        : state.query
          ? `Resultados de “${state.query}”`
          : "Tu biblioteca");
  if (state.view === "buscar" || state.tag) {
    viewEl.innerHTML = `
      <div class="section-head"><h2>${escapeHtml(title)}</h2><span class="muted">${tracks.length} temas</span></div>
      <div class="cards wrap">${tracks.map(card).join("") || `<div class="empty">Nada coincide con esa búsqueda.</div>`}</div>
      ${tracks.length ? table(tracks, "Lista") : ""}`;
    scheduleWarmVisible();
    return;
  }
  viewEl.innerHTML = table(tracks, title);
  scheduleWarmVisible();
}

function renderTags() {
  tagList.innerHTML = state.tags
    .map((tag) => `<button type="button" class="tag-btn" data-tag="${escapeHtml(tag)}"><span class="dot"></span>${escapeHtml(tag)}</button>`)
    .join("");
}

function paintPlayer() {
  const track = currentTrack();
  const title = document.querySelector("#now-title");
  const artist = document.querySelector("#now-artist");
  const cover = document.querySelector("#now-cover");
  const link = document.querySelector("#suno-link");
  const isPaused = isPlaybackPaused();
  document.querySelector("#play-icon").outerHTML = isPaused ? PLAY.replace("<svg", '<svg id="play-icon"') : PAUSE.replace("<svg", '<svg id="play-icon"');
  document.querySelector("#shuffle").classList.toggle("is-on", state.shuffle);
  document.querySelector("#repeat").classList.toggle("is-on", state.repeat !== "off");
  document.querySelector("#repeat").dataset.mode = state.repeat;
  if (!track) {
    title.textContent = "Elegí un tema";
    artist.textContent = `${state.tracks.length} temas en la biblioteca`;
    cover.style.cssText = "";
    paintLikeButtons(null);
    link.hidden = true;
    return;
  }
  title.textContent = track.titulo;
  artist.textContent = track.etiquetas[0] || track.autor;
  cover.style.cssText = coverStyle(track);
  paintLikeButtons(track);
  link.hidden = true;
  document.title = `${track.titulo} — Suno`;
  paintFicha(isPaused);
}

function fichaEl() {
  return document.querySelector("#ficha");
}

function openFicha() {
  fichaEl().hidden = false;
  paintFicha(isPlaybackPaused());
}

function closeFicha() {
  fichaEl().hidden = true;
}

async function paintFicha(isPaused) {
  const sheet = fichaEl();
  if (!sheet || sheet.hidden) return;
  const track = currentTrack();
  if (!track) return;
  document.querySelector("#ficha-cover").style.cssText = coverStyle(track);
  document.querySelector("#ficha-bg").style.cssText = coverStyle(track);
  document.querySelector("#ficha-title").textContent = track.titulo;
  document.querySelector("#ficha-artist").textContent = track.etiquetas.join(" · ") || track.autor;
  document.querySelector("#ficha-chips").innerHTML = track.etiquetas
    .map((tag) => `<span class="chip">${escapeHtml(tag)}</span>`)
    .join("");
  document.querySelector("#ficha-play-icon").outerHTML = isPaused
    ? PLAY.replace("<svg", '<svg id="ficha-play-icon"')
    : PAUSE.replace("<svg", '<svg id="ficha-play-icon"');
  document.querySelector("#ficha-total").textContent = formatTime(track.duracion_seg);
  const sunoBtn = document.querySelector("#ficha-suno-link");
  if (sunoBtn) sunoBtn.hidden = !track.url_suno;
  paintLikeButtons(track);
  const lyricsBox = document.querySelector("#ficha-lyrics");
  paintKaraokeOffset();
  await ensureKaraokeMounted(track, lyricsBox);
  if (currentTrack()?.id !== track.id || sheet.hidden) return;
  updateKaraokeHighlight(playbackElapsed());
}

function audioUrl(track) {
  if (!track?.id) return "";
  if (state.localApi) return `${state.localApi}/api/audio/${track.id}`;
  if (track.audio_web) return track.audio_web;
  return CLOUDFRONT_CLIP(track.id);
}

function embedFrame() {
  return document.querySelector("#embed-player");
}

function embedPoolEl() {
  return document.querySelector("#embed-pool");
}

function embedPlayUrl(trackId) {
  return `https://suno.com/embed/${encodeURIComponent(trackId)}?autoplay=1`;
}

function embedWarmUrl(trackId) {
  return `https://suno.com/embed/${encodeURIComponent(trackId)}`;
}

function shouldUseEmbedPool() {
  if (state.localApi) return false;
  return false;
}

function embedLeadForTrack(track) {
  if (!track) return SUNO_AUTOPLAY_LEAD;
  const meta = state.karaokeMeta.get(track.id);
  if (meta?.lead > 0) return meta.lead;
  const model = String(meta?.modelo || track.modelo || "");
  for (const [pattern, lead] of MODEL_EMBED_LEAD) {
    if (pattern.test(model)) return lead;
  }
  return SUNO_AUTOPLAY_LEAD;
}

function prefetchClipMedia(trackId) {
  if (!trackId) return;
  fetch(CLOUDFRONT_CLIP(trackId), { mode: "no-cors", cache: "force-cache" }).catch(() => {});
}

function cacheKaraokeForTrack(track) {
  if (!track?.id) return;
  const lyrics = track.letra || state.lyrics.get(track.id) || "";
  if (track.letra) state.lyrics.set(track.id, track.letra);
  const timeline = karaokeTimelineForTrack(track, lyrics);
  state.karaokeTimelines.set(track.id, timeline);
  if (!state.karaokeDomCache.has(track.id)) {
    state.karaokeDomCache.set(track.id, renderKaraokeDom(timeline));
  }
}

function prefetchTrackBundle(trackOrId) {
  const track = typeof trackOrId === "string" ? byId(trackOrId) : trackOrId;
  if (!track?.id || state.prefetching.has(track.id)) return;
  state.prefetching.add(track.id);
  cacheKaraokeForTrack(track);
  prefetchClipMedia(track.id);
  if (shouldUseEmbedPool()) warmEmbed(track.id);
  window.setTimeout(() => state.prefetching.delete(track.id), 8000);
}

function warmKaraokeCacheBatch(ids) {
  for (const id of ids) {
    const track = byId(id);
    if (track) cacheKaraokeForTrack(track);
  }
}

function evictEmbedPool(keepIds = new Set()) {
  if (state.embedPool.size < EMBED_POOL_MAX) return;
  const playingId = currentTrack()?.id;
  if (playingId) keepIds.add(playingId);
  for (const [trackId, entry] of state.embedPool) {
    if (state.embedPool.size < EMBED_POOL_MAX) break;
    if (keepIds.has(trackId)) continue;
    entry.iframe.remove();
    state.embedPool.delete(trackId);
  }
}

function warmQueueNeighbors() {
  if (!shouldUseEmbedPool()) return;
  const warmIds = new Set();
  for (const offset of [-2, -1, 1, 2]) {
    const neighbor = state.queue[state.index + offset];
    if (neighbor) warmIds.add(neighbor.id);
  }
  for (const id of state.recent.slice(0, 4)) warmIds.add(id);
  const playingId = currentTrack()?.id;
  if (playingId) warmIds.delete(playingId);
  warmIds.forEach((trackId) => {
    prefetchTrackBundle(trackId);
  });
}

function warmEmbed(trackId) {
  if (!shouldUseEmbedPool() || !trackId) return;
  if (state.embedPool.has(trackId)) return;
  evictEmbedPool(new Set([trackId]));
  const pool = embedPoolEl();
  if (!pool) return;
  const iframe = document.createElement("iframe");
  iframe.className = "embed-engine embed-pool-frame";
  iframe.title = "Precarga";
  iframe.allow = "autoplay; encrypted-media; clipboard-write";
  iframe.src = embedWarmUrl(trackId);
  pool.appendChild(iframe);
  const entry = { iframe, status: "loading", trackId };
  state.embedPool.set(trackId, entry);
  iframe.addEventListener(
    "load",
    () => {
      if (state.embedPool.get(trackId) === entry) entry.status = "ready";
    },
    { once: true },
  );
  prefetchClipMedia(trackId);
}

function visibleTrackIds() {
  const ids = [];
  const seen = new Set();
  for (const node of viewEl.querySelectorAll(".card[data-id], tr.track[data-id]")) {
    const rect = node.getBoundingClientRect();
    if (rect.bottom < -24 || rect.top > window.innerHeight + 24) continue;
    const id = node.dataset.id;
    if (!id || seen.has(id)) continue;
    seen.add(id);
    ids.push(id);
  }
  return ids.slice(0, EMBED_POOL_MAX);
}

function scheduleWarmVisible() {
  if (!shouldUseEmbedPool()) return;
  window.clearTimeout(state.warmVisibleTimer);
  state.warmVisibleTimer = window.setTimeout(() => {
    visibleTrackIds().forEach((trackId, index) => {
      window.setTimeout(() => prefetchTrackBundle(trackId), index * 120);
    });
  }, 60);
}

function retireEmbedFrame(iframe) {
  if (!iframe) return;
  iframe.removeAttribute("id");
  iframe.className = "embed-engine embed-pool-frame";
  iframe.removeAttribute("src");
  embedPoolEl()?.appendChild(iframe);
}

function attachMainEmbed(iframe) {
  const current = embedFrame();
  if (current === iframe) return;
  if (current) retireEmbedFrame(current);
  iframe.id = "embed-player";
  iframe.className = "embed-engine";
  iframe.title = "Audio";
  document.body.appendChild(iframe);
}

function clearEmbedPool() {
  for (const [, entry] of state.embedPool) {
    entry.iframe.removeAttribute("src");
    entry.iframe.remove();
  }
  state.embedPool.clear();
}

function stopKaraokeRaf() {
  if (state.karaokeRaf) cancelAnimationFrame(state.karaokeRaf);
  state.karaokeRaf = 0;
}

function resetKaraokeVisuals() {
  document.querySelectorAll("#ficha-lyrics .karaoke-line, #panel-body .karaoke-line").forEach((node) => {
    node.classList.remove("is-past", "is-active", "is-next");
    node.querySelector(".karaoke-fill")?.style.setProperty("--fill", "0");
  });
}

function stopCurrentTrack() {
  window.clearTimeout(state.embedTimer);
  window.clearInterval(state.embedTick);
  stopKaraokeRaf();
  audio.pause();
  audio.removeAttribute("src");
  state.usingEmbed = false;
  state.embedStarted = 0;
  state.audioLeadSec = 0;
  state.karaokeActive = -1;
  const frame = embedFrame();
  if (frame) frame.removeAttribute("src");
  clearEmbedPool();
  resetKaraokeVisuals();
}

function stopAllPlayback() {
  stopCurrentTrack();
  clearEmbedPool();
}

function stopEmbed() {
  stopAllPlayback();
}

function tickEmbedProgress() {
  const track = currentTrack();
  if (!state.usingEmbed || !track || !state.embedStarted) return;
  const elapsed = playbackElapsed();
  document.querySelector("#time-current").textContent = formatTime(elapsed);
  document.querySelector("#time-total").textContent = formatTime(track.duracion_seg);
  document.querySelector("#ficha-current").textContent = formatTime(elapsed);
  document.querySelector("#ficha-total").textContent = formatTime(track.duracion_seg);
  if (track.duracion_seg) {
    const value = String(Math.floor((elapsed / track.duracion_seg) * 1000));
    document.querySelector("#seek").value = value;
    document.querySelector("#ficha-seek").value = value;
  }
  updateKaraokeHighlight(elapsed);
}

function startEmbedTimers(track) {
  window.clearTimeout(state.embedTimer);
  window.clearInterval(state.embedTick);
  stopKaraokeRaf();
  const loop = () => {
    if (!state.usingEmbed || currentTrack()?.id !== track.id) return;
    tickEmbedProgress();
    state.karaokeRaf = requestAnimationFrame(loop);
  };
  tickEmbedProgress();
  state.karaokeRaf = requestAnimationFrame(loop);
  if (track.duracion_seg > 0) {
    const waitMs = Math.max(1000, (track.duracion_seg + state.audioLeadSec) * 1000);
    state.embedTimer = window.setTimeout(() => step(1), waitMs);
  }
}

function startEmbedClock(autoplayAt) {
  const track = currentTrack();
  state.audioLeadSec = embedLeadForTrack(track);
  state.embedStarted = autoplayAt || Date.now();
}

function playInPage(track) {
  state.usingEmbed = true;
  prefetchClipMedia(track.id);
  const pooled = state.embedPool.get(track.id);
  if (pooled?.iframe) {
    state.embedPool.delete(track.id);
    attachMainEmbed(pooled.iframe);
    pooled.iframe.src = embedPlayUrl(track.id);
  } else {
    const frame = embedFrame();
    if (!frame) return;
    frame.src = embedPlayUrl(track.id);
  }
  startEmbedClock(Date.now());
  startEmbedTimers(track);
  warmQueueNeighbors();
  scheduleWarmVisible();
}

async function loadLyrics(track) {
  if (track.letra) return track.letra;
  if (state.lyrics.has(track.id)) return state.lyrics.get(track.id);
  const response = await fetch(`/api/temas/${track.id}`);
  if (!response.ok) return "";
  const detail = await response.json();
  state.lyrics.set(track.id, detail.letra || "");
  return detail.letra || "";
}

function parseLyricLines(text) {
  return String(text || "")
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => ({ kind: /^\[[^\]]+\]$/.test(line) ? "section" : "line", text: line }));
}

function buildLineTimeline(items, durationSec) {
  const duration = Math.max(Number(durationSec) || 0, 1);
  const intro = Math.min(9, Math.max(6, duration * 0.05));
  const outro = Math.min(8, Math.max(5, duration * 0.045));
  const singableWindow = Math.max(duration - intro - outro, duration * 0.72);
  const weights = items.map((item) => (item.kind === "line" ? Math.max(item.text.length, 10) : 0));
  const totalWeight = weights.reduce((sum, value) => sum + value, 0) || 1;
  let cursor = intro;
  let lineIndex = 0;
  return items.map((item, index) => {
    if (item.kind !== "line") return { ...item, startSec: 0, endSec: 0, lineIndex: -1 };
    const span = (weights[index] / totalWeight) * singableWindow;
    const startSec = cursor;
    cursor += span;
    const current = lineIndex;
    lineIndex += 1;
    return { ...item, startSec, endSec: cursor, lineIndex: current };
  });
}

function buildLineTimelineFromStarts(items, starts, durationSec, ends) {
  const duration = Math.max(Number(durationSec) || 0, 1);
  const stamps = Array.isArray(starts) ? starts : [];
  const endStamps = Array.isArray(ends) ? ends : [];
  let lineIndex = 0;
  return items.map((item) => {
    if (item.kind !== "line") return { ...item, startSec: 0, endSec: 0, lineIndex: -1 };
    const startSec = Number(stamps[lineIndex]) || 0;
    const nextStart = Number(stamps[lineIndex + 1]);
    const explicitEnd = Number(endStamps[lineIndex]);
    const endSec = Number.isFinite(explicitEnd) && explicitEnd > startSec
      ? Math.min(explicitEnd, duration)
      : Number.isFinite(nextStart)
        ? Math.min(nextStart, duration)
        : Math.min(startSec + 3.5, duration);
    const current = lineIndex;
    lineIndex += 1;
    return { ...item, startSec, endSec, lineIndex: current };
  });
}

function karaokeTimelineForTrack(track, lyrics) {
  const items = parseLyricLines(lyrics);
  const meta = state.karaokeMeta.get(track.id);
  if (meta?.starts?.length) {
    return buildLineTimelineFromStarts(items, meta.starts, track.duracion_seg, meta.ends);
  }
  return buildLineTimeline(items, track.duracion_seg);
}

function renderKaraokeDom(items) {
  if (!items.length) return `<p class="muted">Este tema no tiene letra guardada.</p>`;
  return items
    .map((item) => (
      item.kind === "section"
        ? `<p class="karaoke-section">${escapeHtml(item.text)}</p>`
        : `<p class="karaoke-line" data-i="${item.lineIndex}"><span class="karaoke-text">${escapeHtml(item.text)}</span><span class="karaoke-fill" aria-hidden="true">${escapeHtml(item.text)}</span></p>`
    ))
    .join("");
}

function mountKaraoke(track, lyrics, target) {
  const timeline = karaokeTimelineForTrack(track, lyrics);
  state.karaokeTimelines.set(track.id, timeline);
  state.karaokeActive = -1;
  const html = renderKaraokeDom(timeline);
  target.innerHTML = html;
  state.karaokeDomCache.set(track.id, html);
  const first = timeline.find((item) => item.kind === "line");
  updateKaraokeNow(first?.text || "La letra aparece acá cuando arranca el tema", true);
}

function karaokeOffsetFor(trackId) {
  if (!trackId) return 0;
  return Number(state.karaokeOffsetsByTrack[trackId]) || 0;
}

function saveKaraokeOffsets() {
  localStorage.setItem("suno-karaoke-offsets", JSON.stringify(state.karaokeOffsetsByTrack));
}

function playbackElapsed() {
  const track = currentTrack();
  const offset = karaokeOffsetFor(track?.id);
  if (state.usingEmbed && state.embedStarted) {
    const raw = (Date.now() - state.embedStarted) / 1000 - state.audioLeadSec + offset;
    return Math.min(track?.duracion_seg || 0, Math.max(0, raw));
  }
  return Math.max(0, (audio.currentTime || 0) + offset);
}

function paintKaraokeOffset() {
  const track = currentTrack();
  const offset = karaokeOffsetFor(track?.id);
  const label = document.querySelector("#karaoke-offset");
  if (label) label.textContent = `${offset > 0 ? "+" : ""}${offset.toFixed(1)}s`;
}

function nudgeKaraoke(delta) {
  const track = currentTrack();
  if (!track) return;
  const limit = Math.max(Number(track.duracion_seg) || 0, 60);
  const next = Math.round((karaokeOffsetFor(track.id) + delta) * 10) / 10;
  state.karaokeOffsetsByTrack[track.id] = Math.max(-limit, Math.min(limit, next));
  saveKaraokeOffsets();
  paintKaraokeOffset();
  updateKaraokeHighlight(playbackElapsed());
}

async function ensureKaraokeMounted(track, target) {
  if (!track || !target) return;
  target.setAttribute("contenteditable", "false");
  if (target.dataset.track === track.id && state.karaokeTimelines.has(track.id)) {
    updateKaraokeHighlight(playbackElapsed());
    return;
  }
  const cachedHtml = state.karaokeDomCache.get(track.id);
  if (cachedHtml) {
    target.dataset.track = track.id;
    target.innerHTML = cachedHtml;
    if (!state.karaokeTimelines.has(track.id)) {
      const lyrics = track.letra || state.lyrics.get(track.id) || "";
      state.karaokeTimelines.set(track.id, karaokeTimelineForTrack(track, lyrics));
    }
    state.karaokeActive = -1;
    updateKaraokeHighlight(playbackElapsed());
    return;
  }
  target.dataset.track = track.id;
  target.innerHTML = `<p class="muted">Cargando letra…</p>`;
  const lyrics = await loadLyrics(track);
  if (currentTrack()?.id !== track.id) return;
  mountKaraoke(track, lyrics, target);
}

function restartCurrentTrack() {
  const track = currentTrack();
  if (!track) return;
  if (state.usingEmbed) {
    startEmbedClock(Date.now());
    startEmbedTimers(track);
  } else {
    audio.currentTime = 0;
    audio.play().catch(() => {});
  }
  state.karaokeActive = -1;
  resetKaraokeVisuals();
  updateKaraokeHighlight(0);
  paintPlayer();
  paintFicha(isPlaybackPaused());
}

function updateKaraokeNow(text, waiting) {
  const now = document.querySelector("#ficha-karaoke-now");
  if (!now) return;
  now.classList.toggle("is-waiting", Boolean(waiting));
  now.textContent = text;
}

function updateKaraokeHighlight(elapsedSec) {
  const track = currentTrack();
  if (!track) return;
  const timeline = state.karaokeTimelines.get(track.id);
  if (!timeline) return;
  const singable = timeline.filter((item) => item.kind === "line");
  if (!singable.length) {
    updateKaraokeNow("Este tema no tiene letra para cantar", true);
    return;
  }
  let active = -1;
  for (const item of singable) {
    if (elapsedSec >= item.startSec) active = item.lineIndex;
  }
  const current = singable[Math.max(active, 0)];
  const waiting = elapsedSec < singable[0].startSec;
  const span = Math.max((current.endSec - current.startSec) || 0.35, 0.25);
  const fill = waiting ? 0 : Math.max(0, Math.min(1, (elapsedSec - current.startSec) / span));
  updateKaraokeNow(waiting ? current.text : current.text, waiting);
  document.querySelectorAll("#ficha-lyrics .karaoke-line, #panel-body .karaoke-line").forEach((node) => {
    const index = Number(node.dataset.i);
    node.classList.toggle("is-past", !waiting && index < active);
    node.classList.toggle("is-active", !waiting && index === active);
    node.classList.toggle("is-next", waiting ? index === 0 : index === active + 1);
    const paint = node.querySelector(".karaoke-fill");
    if (paint) paint.style.setProperty("--fill", index === active && !waiting ? String(fill) : "0");
  });
  const lineChanged = state.karaokeActive !== active;
  if (lineChanged) state.karaokeActive = active;
  scrollKaraokeLyrics(lineChanged);
}

function scrollKaraokeLyrics(force) {
  const now = Date.now();
  if (!force && state.karaokeScrollAt && now - state.karaokeScrollAt < 400) return;
  for (const box of document.querySelectorAll("#ficha-lyrics, #panel-body")) {
    const focus =
      box.querySelector(".karaoke-line.is-active")
      || box.querySelector(".karaoke-line.is-next");
    if (!focus) continue;
    const boxRect = box.getBoundingClientRect();
    const focusRect = focus.getBoundingClientRect();
    const margin = Math.min(72, box.clientHeight * 0.22);
    const clipped = focusRect.top < boxRect.top + margin || focusRect.bottom > boxRect.bottom - margin;
    if (!force && !clipped) continue;
    focus.scrollIntoView({ block: "center", behavior: force ? "smooth" : "auto", inline: "nearest" });
    state.karaokeScrollAt = now;
    break;
  }
}

function formatLyrics(text) {
  const track = currentTrack();
  const timeline = track ? karaokeTimelineForTrack(track, text) : buildLineTimeline(parseLyricLines(text), 1);
  return renderKaraokeDom(timeline);
}

async function renderPanel() {
  if (panel.hidden) return;
  const track = currentTrack();
  if (state.tab === "cola") {
    panelBody.innerHTML = state.queue
      .map((item, index) => `
        <button class="queue-item ${index === state.index ? "is-current" : ""}" data-queue="${index}">
          <div class="row-cover" style="${coverStyle(item)}"></div>
          <div class="stack"><strong>${escapeHtml(item.titulo)}</strong><span class="muted">${formatTime(item.duracion_seg)}</span></div>
        </button>`)
      .join("") || `<p class="muted">La cola está vacía.</p>`;
    return;
  }
  if (!track) {
    panelBody.innerHTML = `<p class="muted">Reproducí un tema para ver la letra.</p>`;
    return;
  }
  panelBody.innerHTML = `<p class="muted">Cargando letra…</p>`;
  const lyrics = await loadLyrics(track);
  if (currentTrack()?.id !== track.id || state.tab !== "letra") return;
  mountKaraoke(track, lyrics, panelBody);
  updateKaraokeHighlight(playbackElapsed());
}

function openPanel(tab) {
  state.tab = tab;
  panel.hidden = false;
  shell.classList.add("has-panel");
  document.querySelectorAll(".panel-tabs button[data-tab]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.tab === tab);
  });
  renderPanel();
}

function closePanel() {
  panel.hidden = true;
  shell.classList.remove("has-panel");
}

function shuffled(list) {
  const copy = [...list];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(Math.random() * (index + 1));
    [copy[index], copy[swap]] = [copy[swap], copy[index]];
  }
  return copy;
}

function playTrack(track, queue, options = {}) {
  const light = options.light === true;
  if (queue) {
    state.queue = state.shuffle ? [track, ...shuffled(queue.filter((item) => item.id !== track.id))] : [...queue];
    state.index = state.queue.findIndex((item) => item.id === track.id);
  }
  if (state.index < 0) return;
  cacheKaraokeForTrack(track);
  prefetchTrackBundle(track);
  stopCurrentTrack();
  const source = audioUrl(track);
  if (source) {
    state.usingEmbed = false;
    state.embedStarted = 0;
    state.audioLeadSec = 0;
    clearEmbedPool();
    const frame = embedFrame();
    if (frame) frame.removeAttribute("src");
    audio.src = source;
    const started = audio.play();
    if (started?.catch) started.catch(() => playInPage(track));
  } else {
    playInPage(track);
  }
  state.karaokeActive = -1;
  resetKaraokeVisuals();
  updateKaraokeHighlight(0);
  remember(track);
  openFicha();
  paintPlayer();
  if (light) {
    paintFicha(isPlaybackPaused());
    if (!panel.hidden) renderPanel();
  } else {
    render();
    renderPanel();
  }
}

function playFromList(trackId, list) {
  prefetchTrackBundle(trackId);
  const track = list.find((item) => item.id === trackId) || byId(trackId);
  if (!track) return;
  if (currentTrack()?.id === trackId) {
    if (state.usingEmbed) {
      stopAllPlayback();
      paintPlayer();
      return;
    }
    if (audio.paused) audio.play();
    else audio.pause();
    return;
  }
  const queue = list.length ? list : state.tracks;
  playTrack(track, queue);
}

function step(direction, options = {}) {
  if (!state.queue.length) return;
  if (direction > 0 && state.repeat === "one") {
    restartCurrentTrack();
    return;
  }
  let next = state.index + direction;
  if (next >= state.queue.length) {
    if (state.repeat !== "all" && direction > 0) {
      stopAllPlayback();
      paintPlayer();
      return;
    }
    next = 0;
  }
  if (next < 0) next = 0;
  state.index = next;
  playTrack(state.queue[state.index], null, { light: true, ...options });
}

viewEl.addEventListener("mouseover", (event) => {
  const playFab = event.target.closest("[data-play]");
  const row = event.target.closest(".card[data-id], tr.track[data-id]");
  const trackId = playFab?.dataset.play || row?.dataset.id;
  if (!trackId) return;
  window.clearTimeout(state.hoverWarmTimer);
  state.hoverWarmTimer = window.setTimeout(() => prefetchTrackBundle(trackId), 40);
});

viewEl.addEventListener("input", (event) => {
  if (event.target.id !== "nuevos-dias-input") return;
  const v = saveNuevosDiasToStorage(Number(event.target.value));
  event.target.value = String(v);
  updateNuevosBadge();
  if (state.view !== "ajustes") {
    render();
    paintPlayer();
  }
});

document.body.addEventListener(
  "pointerdown",
  (event) => {
    const playFab = event.target.closest("[data-play]");
    const row = event.target.closest(".card[data-id], tr.track[data-id]");
    const trackId = playFab?.dataset.play || row?.dataset.id;
    if (trackId) prefetchTrackBundle(trackId);
  },
  true,
);

searchInput.addEventListener("input", () => {
  state.query = searchInput.value;
  if (state.query && state.view === "inicio") {
    navigateTo("buscar", { clearSearch: false });
    return;
  }
  syncNavUi(state.view, state.tag);
  render();
  paintPlayer();
});

document.body.addEventListener("click", (event) => {
  const nav = event.target.closest(".sidebar .nav [data-view], .mobile-nav [data-view]");
  if (nav) {
    navigateTo(nav.dataset.view);
    return;
  }
  const tag = event.target.closest(".tag-btn");
  if (tag) {
    navigateTo("buscar", { tag: tag.dataset.tag });
    return;
  }
  const jump = event.target.closest("[data-jump]");
  if (jump) {
    navigateTo(jump.dataset.jump);
    return;
  }
  const playAll = event.target.closest("[data-play-all]");
  if (playAll) {
    const list = state.tracks;
    if (list[0]) playFromList(list[0].id, list);
    return;
  }
  const likeHit = event.target.closest("[data-like]");
  if (likeHit) {
    event.stopPropagation();
    toggleLike(likeHit.dataset.like);
    return;
  }
  const fab = event.target.closest("[data-play]");
  if (fab) {
    event.stopPropagation();
    const list = state.view === "inicio" && !state.query ? state.tracks : visibleTracks();
    playFromList(fab.dataset.play, list);
    return;
  }
  const rowClick = event.target.closest("tr.track, .card");
  if (rowClick?.dataset.id) {
    const list = visibleTracks();
    playFromList(rowClick.dataset.id, list.length ? list : state.tracks);
    return;
  }
  const queueItem = event.target.closest("[data-queue]");
  if (queueItem) {
    state.index = Number(queueItem.dataset.queue);
    playTrack(state.queue[state.index], null, { light: true });
  }
});

document.querySelector("#now-cover").addEventListener("click", () => {
  if (currentTrack()) openFicha();
});
document.querySelector("#now-title").addEventListener("click", () => {
  if (currentTrack()) openFicha();
});
document.querySelector("#ficha-back").addEventListener("click", closeFicha);
document.querySelector("#ficha-play").addEventListener("click", () => document.querySelector("#play").click());
document.querySelector("#ficha-prev").addEventListener("click", () => document.querySelector("#prev").click());
document.querySelector("#ficha-next").addEventListener("click", () => document.querySelector("#next").click());
document.querySelector("#ficha-seek").addEventListener("input", (event) => {
  document.querySelector("#seek").value = event.target.value;
  document.querySelector("#seek").dispatchEvent(new Event("input"));
});
document.querySelector("#ficha-seek").addEventListener("change", (event) => {
  document.querySelector("#seek").value = event.target.value;
  document.querySelector("#seek").dispatchEvent(new Event("change"));
});

document.querySelector("#play").addEventListener("click", () => {
  if (!currentTrack()) {
    if (state.tracks[0]) playFromList(state.tracks[0].id, state.tracks);
    return;
  }
  if (state.usingEmbed) {
    stopAllPlayback();
    paintPlayer();
    return;
  }
  if (audio.paused) {
    const started = audio.play();
    if (started?.catch) started.catch(() => playInPage(currentTrack()));
  } else {
    audio.pause();
  }
});
document.querySelector("#next").addEventListener("click", () => step(1));
document.querySelector("#prev").addEventListener("click", () => {
  if (playbackElapsed() > 3) {
    restartCurrentTrack();
    return;
  }
  step(-1);
});
document.querySelector("#shuffle").addEventListener("click", () => {
  state.shuffle = !state.shuffle;
  const track = currentTrack();
  if (track && state.queue.length) {
    const rest = state.queue.filter((item) => item.id !== track.id);
    state.queue = state.shuffle ? [track, ...shuffled(rest)] : [track, ...rest];
    state.index = 0;
  }
  paintPlayer();
  renderPanel();
});
document.querySelector("#repeat").addEventListener("click", () => {
  state.repeat = state.repeat === "off" ? "all" : state.repeat === "all" ? "one" : "off";
  paintPlayer();
});
document.querySelector("#like-btn").addEventListener("click", () => {
  const track = currentTrack();
  if (track) toggleLike(track.id);
});
document.querySelector("#ficha-like").addEventListener("click", () => {
  const track = currentTrack();
  if (track) toggleLike(track.id);
});
document.querySelector("#karaoke-late").addEventListener("click", () => nudgeKaraoke(-0.5));
document.querySelector("#karaoke-early").addEventListener("click", () => nudgeKaraoke(0.5));
document.querySelector("#lyrics-btn").addEventListener("click", () => {
  if (!panel.hidden && state.tab === "letra") closePanel();
  else openPanel("letra");
});
document.querySelector("#close-panel").addEventListener("click", closePanel);
document.querySelectorAll(".panel-tabs button[data-tab]").forEach((button) => {
  button.addEventListener("click", () => openPanel(button.dataset.tab));
});

const seek = document.querySelector("#seek");
seek.addEventListener("pointerdown", () => {
  state.seeking = true;
});
seek.addEventListener("input", () => {
  if (!audio.duration) return;
  document.querySelector("#time-current").textContent = formatTime((seek.value / 1000) * audio.duration);
});
seek.addEventListener("change", () => {
  if (!state.usingEmbed && audio.duration) {
    audio.currentTime = (seek.value / 1000) * audio.duration;
    syncHtml5UiFromAudio();
  }
  state.seeking = false;
});
document.querySelector("#volume").addEventListener("input", (event) => {
  audio.volume = Number(event.target.value);
  localStorage.setItem("suno-volume", String(audio.volume));
});

function syncHtml5UiFromAudio() {
  if (state.usingEmbed) return;
  const elapsed = playbackElapsed();
  const total = audio.duration || currentTrack()?.duracion_seg || 0;
  document.querySelector("#time-current").textContent = formatTime(elapsed);
  document.querySelector("#time-total").textContent = formatTime(total);
  document.querySelector("#ficha-current").textContent = formatTime(elapsed);
  document.querySelector("#ficha-total").textContent = formatTime(total);
  if (total > 0) {
    const value = String(Math.floor((elapsed / total) * 1000));
    if (!state.seeking) seek.value = value;
    document.querySelector("#ficha-seek").value = value;
  }
  updateKaraokeHighlight(elapsed);
}

audio.addEventListener("timeupdate", syncHtml5UiFromAudio);
audio.addEventListener("play", () => {
  paintPlayer();
  syncHtml5UiFromAudio();
});
audio.addEventListener("pause", () => {
  paintPlayer();
  syncHtml5UiFromAudio();
});
audio.addEventListener("ended", () => step(1));
audio.addEventListener("error", () => {
  const artist = document.querySelector("#now-artist");
  const track = currentTrack();
  if (!track) return;
  if (state.localApi) {
    artist.textContent = "No se pudo abrir el audio local";
    return;
  }
  playInPage(track);
});

document.addEventListener("keydown", (event) => {
  if (event.target.matches("input, textarea")) return;
  if (event.key === "/" && !event.metaKey && !event.ctrlKey && !event.altKey) {
    event.preventDefault();
    document.querySelector("#search")?.focus();
    return;
  }
  if (event.code === "Space") {
    event.preventDefault();
    document.querySelector("#play").click();
  } else if (event.code === "ArrowRight") {
    audio.currentTime = Math.min((audio.duration || 0), audio.currentTime + 5);
  } else if (event.code === "ArrowLeft") {
    audio.currentTime = Math.max(0, audio.currentTime - 5);
  }
});

function setSyncControls() {
  const sessionBtn = document.querySelector("#session-btn");
  const openLocal = document.querySelector("#open-local");
  if (sessionBtn) sessionBtn.hidden = Boolean(state.localApi && state.tieneSesion);
  if (openLocal) openLocal.hidden = Boolean(state.localApi);
}

function setSyncStatus(text) {
  const node = document.querySelector("#sync-status");
  if (node) node.textContent = text;
}

function isLocalHost() {
  return ["localhost", "127.0.0.1"].includes(location.hostname);
}

function isPublishedWeb() {
  return !state.localApi && !isLocalHost();
}

async function loadSunoRemoteConfig() {
  if (!isPublishedWeb()) return { pin_required: false, dispatch_configured: true };
  try {
    const response = await fetch("/api/suno-config");
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.ok === false) {
      return { pin_required: false, dispatch_configured: false };
    }
    return {
      pin_required: Boolean(body.pin_required),
      dispatch_configured: Boolean(body.dispatch_configured),
    };
  } catch {
    return { pin_required: false, dispatch_configured: true };
  }
}

async function configureSessionDialog() {
  const remote = isPublishedWeb();
  const helpRemote = document.querySelector("#session-help-remote");
  const helpLocal = document.querySelector("#session-help-local");
  const submitBtn = document.querySelector("#session-submit-btn");
  const autoBtn = document.querySelector("#session-auto-btn");
  const saveLocalBtn = document.querySelector("#session-save-local-btn");
  const pinEl = document.querySelector("#upload-pin");
  if (helpRemote) helpRemote.hidden = !remote;
  if (helpLocal) helpLocal.hidden = remote;
  if (submitBtn) {
    submitBtn.hidden = !remote;
    submitBtn.textContent = remote ? "Subir sesión y sincronizar" : submitBtn.textContent;
  }
  if (autoBtn) autoBtn.hidden = remote;
  if (saveLocalBtn) saveLocalBtn.hidden = remote;
  if (remote) {
    const config = await loadSunoRemoteConfig();
    if (pinEl) pinEl.hidden = !config.pin_required;
    if (!config.dispatch_configured) {
      setSyncStatus(
        "Falta GITHUB_SYNC_DISPATCH_TOKEN en Vercel (PAT con actions:write y secrets:write).",
      );
    }
  } else if (pinEl) {
    pinEl.hidden = true;
  }
}

async function uploadCookieToGithub(cookieRaw) {
  const pinEl = document.querySelector("#upload-pin");
  const pin = pinEl && !pinEl.hidden ? pinEl.value.trim() : "";
  const headers = { "Content-Type": "application/json" };
  if (pin) headers["X-Suno-Upload-Pin"] = pin;
  const response = await fetch("/api/suno-cookie", {
    method: "POST",
    headers,
    body: JSON.stringify({ cookie: cookieRaw }),
  });
  const body = await response.json().catch(() => ({}));
  return { response, body };
}

function countNuevosTracks() {
  return state.tracks.filter((track) => trackIsNuevo(track)).length;
}

function updateNuevosBadge() {
  const count = countNuevosTracks();
  document.querySelectorAll("[data-nuevos-badge]").forEach((node) => {
    node.textContent = String(count);
    node.hidden = count === 0;
  });
}

function applyPublishedCatalogMeta(payload) {
  updateNuevosBadge();
  if (state.localApi) return;
  const total = payload.total ?? state.tracks.length;
  const nuevosCount = countNuevosTracks();
  const cuando = formatSyncTime(payload.ultima_sync);
  let text = `Catálogo publicado: ${total} tema(s)`;
  if (cuando) text += ` · actualizado ${cuando}`;
  if (nuevosCount) text += ` · ${nuevosCount} nuevo(s) — mirá la vista Nuevos`;
  setSyncStatus(text);
}

async function probeLocalApi() {
  const candidates = ["localhost", "127.0.0.1"].includes(location.hostname)
    ? [""]
    : ["http://127.0.0.1:8765", ""];
  for (const base of candidates) {
    try {
      const response = await fetch(`${base}/api/ping`);
      if (!response.ok) continue;
      const ping = await response.json();
      state.localApi = base;
      state.tieneSesion = Boolean(ping.tiene_sesion);
      document.body.classList.add("is-local");
      setSyncControls();
      const extra = ping.nuevos ? ` · ${ping.nuevos} nuevos` : "";
      const cuando = ping.ultima_sync ? ` · Última sync ${formatSyncTime(ping.ultima_sync)}` : "";
      setSyncStatus(
        ping.tiene_sesion
          ? `Biblioteca Suno conectada${extra}${cuando}`
          : "Conectá Suno para traer tu biblioteca, o usá Actualizar cuando ya esté la cookie.",
      );
      return ping;
    } catch {
      continue;
    }
  }
  document.body.classList.remove("is-local");
  state.localApi = "";
  state.tieneSesion = false;
  setSyncControls();
  setSyncStatus(
    "En la web: «Actualizar biblioteca» sincroniza vía GitHub si está configurado, o muestra el catálogo publicado. Local: puerto 8765.",
  );
  return null;
}

function formatSyncTime(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("es-AR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function waitMs(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchPublishedCatalogMeta() {
  try {
    const response = await fetch(`temas.json?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) return { ultima_sync: "", total: 0 };
    const payload = await response.json();
    return {
      ultima_sync: payload.ultima_sync || "",
      total: Number(payload.total) || (payload.temas?.length ?? 0),
    };
  } catch {
    return { ultima_sync: "", total: 0 };
  }
}

async function waitForPublishedCatalogRefresh(beforeMeta) {
  setSyncStatus("Sync lista. Esperando que se publique el sitio…");
  const deployDeadline = Date.now() + 18 * 60 * 1000;
  while (Date.now() < deployDeadline) {
    await waitMs(12_000);
    const nowMeta = await fetchPublishedCatalogMeta();
    const ultimaChanged =
      beforeMeta.ultima_sync && nowMeta.ultima_sync && nowMeta.ultima_sync !== beforeMeta.ultima_sync;
    const totalGrew = nowMeta.total > beforeMeta.total;
    if (ultimaChanged || totalGrew) {
      await reloadCatalogFromPublished();
      const nuevos = countNuevosTracks();
      const cuando = formatSyncTime(nowMeta.ultima_sync);
      let text = "Biblioteca actualizada desde Suno.";
      if (cuando) text += ` · ${cuando}`;
      if (nuevos) text += ` · ${nuevos} nuevo(s)`;
      setSyncStatus(text);
      return true;
    }
  }
  await reloadCatalogFromPublished();
  setSyncStatus("Sync en GitHub terminó. Si no ves novedades, esperá el deploy o refrescá en un minuto.");
  return false;
}

async function triggerRemoteSyncAndWait() {
  const beforeMeta = await fetchPublishedCatalogMeta();
  setSyncStatus("Pedido de sincronización con Suno…");

  let since = new Date().toISOString();
  try {
    const response = await fetch("/api/sync-trigger", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nuevos_dias: nuevosDiasVentana() }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.ok === false) {
      if (body.error === "sync_not_configured") {
        setSyncStatus("Sin token de sync en Vercel. Mostrando el catálogo ya publicado…");
        await reloadCatalogFromPublished();
        return;
      }
      if (body.error === "sync_in_progress") {
        setSyncStatus("Ya hay una sync en GitHub. Esperá y volvé a tocar Actualizar.");
        return;
      }
      setSyncStatus(body.detail || "No se pudo disparar la sincronización.");
      return;
    }
    since = body.since || since;
  } catch {
    setSyncStatus("No hay API de sync en este host. Recargando catálogo publicado…");
    await reloadCatalogFromPublished();
    return;
  }

  setSyncStatus("Sincronizando en GitHub… puede tardar varios minutos.");
  const deadline = Date.now() + 25 * 60 * 1000;
  let sawRun = false;

  while (Date.now() < deadline) {
    await waitMs(15_000);
    try {
      const statusRes = await fetch(`/api/sync-status?since=${encodeURIComponent(since)}`);
      const status = await statusRes.json().catch(() => ({}));
      if (status.found) sawRun = true;

      if (status.status === "queued" || status.status === "in_progress" || status.status === "waiting") {
        setSyncStatus(`Sincronizando en GitHub (${status.status})…`);
        continue;
      }

      if (status.status === "completed") {
        if (status.conclusion === "success") {
          await waitForPublishedCatalogRefresh(beforeMeta);
          return;
        }
        setSyncStatus(
          status.user_message || "La sync falló en GitHub. Revisá la pestaña Actions del repo.",
        );
        return;
      }

      if (!sawRun) {
        const nowMeta = await fetchPublishedCatalogMeta();
        if (
          (beforeMeta.ultima_sync && nowMeta.ultima_sync && nowMeta.ultima_sync !== beforeMeta.ultima_sync) ||
          nowMeta.total > beforeMeta.total
        ) {
          await reloadCatalogFromPublished();
          return;
        }
      }
    } catch {
      continue;
    }
  }

  setSyncStatus("Sigue en GitHub. Volvé a tocar Actualizar en unos minutos.");
}

async function reloadCatalogFromPublished() {
  const catalogUrl = `temas.json?t=${Date.now()}`;
  const response = await fetch(catalogUrl, { cache: "no-store" });
  const payload = await response.json();
  if (payload.ok === false) {
    state.tracks = [];
    state.tags = [];
    state.nuevos = [];
    renderTags();
    render();
    paintPlayer();
    setSyncStatus(payload.error || "No se pudo cargar el catálogo.");
    return;
  }
  state.tracks = payload.temas || [];
  state.tags = payload.etiquetas || [];
  state.nuevos = payload.nuevos || [];
  if (loadNuevosDiasFromStorage() === null && payload.nuevos_dias) {
    state.nuevosDias = Number(payload.nuevos_dias) || NUEVOS_DIAS;
  }
  await loadKaraokeTimings();
  seedLikesFromCatalog();
  renderTags();
  render();
  paintPlayer();
  applyPublishedCatalogMeta(payload);
  const cuando = formatSyncTime(payload.ultima_sync);
  if (state.localApi) {
    setSyncStatus(`Lista actualizada: ${payload.total || state.tracks.length} temas${cuando ? ` · ${cuando}` : ""}.`);
  }
}

async function syncSunoLibrary() {
  if (isPublishedWeb()) {
    await triggerRemoteSyncAndWait();
    return;
  }
  if (!state.localApi) {
    const linked = await probeLocalApi();
    if (!linked) {
      window.open("http://127.0.0.1:8765/", "_blank", "noopener");
      setSyncStatus("Abrí el reproductor local, conectá Suno y tocá Actualizar biblioteca.");
      return;
    }
  }
  if (!state.tieneSesion) {
    setSyncStatus("Primero conectá tu cuenta Suno.");
    void configureSessionDialog().then(() => {
      document.querySelector("#session-dialog")?.showModal();
    });
    return;
  }
  const syncBtn = document.querySelector("#sync-btn");
  if (state.syncing) return;
  state.syncing = true;
  if (syncBtn) syncBtn.disabled = true;
  setSyncStatus("Trayendo tu biblioteca de Suno… puede tardar un poco.");
  try {
    const response = await fetch(`${state.localApi}/api/sincronizar`, { method: "POST" });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = String(payload.detail || payload.error || "");
      if (detail.includes("SUNO_COOKIE") || detail.includes("cookie")) {
        setSyncStatus("Falta conectar Suno: pegá la cookie y volvé a Actualizar.");
        void configureSessionDialog().then(() => {
          document.querySelector("#session-dialog")?.showModal();
        });
      } else {
        setSyncStatus(detail || "Falló la sincronización");
      }
      return;
    }
    await reloadCatalog();
    const names = (payload.titulos_nuevos || []).slice(0, 3).join(", ");
    setSyncStatus(
      payload.nuevos
        ? `Biblioteca actualizada · ${payload.nuevos} tema(s) nuevo(s)${names ? `: ${names}` : ""}`
        : `Biblioteca al día · ${payload.total || state.tracks.length} temas en Suno`,
    );
    if (payload.nuevos) navigateTo("nuevos");
  } catch {
    setSyncStatus("No se pudo sincronizar. ¿Está corriendo el servidor en el puerto 8765?");
  } finally {
    state.syncing = false;
    if (syncBtn) syncBtn.disabled = false;
  }
}

async function loadKaraokeTimings() {
  state.karaokeMeta.clear();
  try {
    const response = await fetch("karaoke_timings.json", { cache: "force-cache" });
    if (!response.ok) return;
    const payload = await response.json();
    for (const [trackId, meta] of Object.entries(payload)) {
      if (!meta?.starts?.length) continue;
      state.karaokeMeta.set(trackId, meta);
    }
  } catch {
    /* sin archivo en local antiguo */
  }
  warmKaraokeCacheBatch(state.recent.slice(0, 16));
}

async function reloadCatalog() {
  const catalogUrl = state.localApi
    ? `${state.localApi}/temas.json?t=${Date.now()}`
    : `temas.json?t=${Date.now()}`;
  const response = await fetch(catalogUrl, { cache: "no-store" });
  const payload = await response.json();
  if (payload.ok === false) {
    state.tracks = [];
    state.tags = [];
    state.nuevos = [];
    renderTags();
    render();
    paintPlayer();
    setSyncStatus(payload.error || "No se pudo cargar el catálogo.");
    return;
  }
  state.tracks = payload.temas || [];
  state.tags = payload.etiquetas || [];
  state.nuevos = payload.nuevos || [];
  if (loadNuevosDiasFromStorage() === null && payload.nuevos_dias) {
    state.nuevosDias = Number(payload.nuevos_dias) || NUEVOS_DIAS;
  }
  await loadKaraokeTimings();
  seedLikesFromCatalog();
  renderTags();
  render();
  paintPlayer();
  applyPublishedCatalogMeta(payload);
}

document.querySelector("#ficha-suno-link")?.addEventListener("click", async () => {
  const track = currentTrack();
  const url = track?.url_suno;
  if (!url) return;
  try {
    await navigator.clipboard.writeText(url);
    setSyncStatus("Enlace de Suno copiado al portapapeles.");
  } catch {
    window.open(url, "_blank", "noopener");
    setSyncStatus("No se pudo copiar; se abrió Suno en una pestaña nueva.");
  }
});

document.querySelector("#session-btn")?.addEventListener("click", async () => {
  await configureSessionDialog();
  document.querySelector("#session-dialog")?.showModal();
});
document.querySelector("#cancel-session")?.addEventListener("click", () => {
  document.querySelector("#session-dialog")?.close();
});

async function saveLocalSunoSession(cookie) {
  setSyncStatus("Guardando sesión…");
  const response = await fetch(`${state.localApi}/api/sesion`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ cookie }),
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: "Cookie inválida" }));
    setSyncStatus(detail.detail || "No se pudo conectar Suno");
    return false;
  }
  document.querySelector("#session-dialog")?.close();
  state.tieneSesion = true;
  setSyncControls();
  setSyncStatus("Sesión guardada. Sincronizando tu biblioteca…");
  await syncSunoLibrary();
  return true;
}

async function saveRemoteSunoSession(cookie) {
  setSyncStatus("Validando sesión y subiendo a GitHub…");
  const { response, body } = await uploadCookieToGithub(cookie);
  if (!response.ok) {
    if (response.status === 404) {
      setSyncStatus("Falta desplegar /api/suno-cookie. Usá push_suno_cookie_to_github.ps1 desde tu PC.");
      return false;
    }
    if (body.error === "upload_not_configured" || body.error === "sync_not_configured") {
      setSyncStatus(
        "En Vercel → Environment Variables: agregá GITHUB_SYNC_DISPATCH_TOKEN (PAT con actions:write y secrets:write).",
      );
      return false;
    }
    if (body.error === "github_forbidden") {
      setSyncStatus(
        "El PAT en GITHUB_SYNC_DISPATCH_TOKEN no puede escribir secrets. Editá el token en GitHub y actualizá la variable en Vercel.",
      );
      return false;
    }
    if (body.error === "upload_pin_required") {
      const pinEl = document.querySelector("#upload-pin");
      if (pinEl) {
        pinEl.hidden = false;
        pinEl.focus();
      }
      setSyncStatus("Ingresá la clave de subida (SUNO_COOKIE_UPLOAD_PIN en Vercel).");
      return false;
    }
    setSyncStatus(body.detail || body.error || "No se pudo subir la sesión.");
    return false;
  }
  document.querySelector("#session-dialog")?.close();
  setSyncStatus("Sesión subida. Sincronizando biblioteca en GitHub…");
  await triggerRemoteSyncAndWait();
  return true;
}

document.querySelector("#session-auto-btn")?.addEventListener("click", async () => {
  if (isPublishedWeb()) {
    setSyncStatus("En la web usá «Subir sesión» con __client de auth.suno.com.");
    return;
  }
  if (!state.localApi && !isLocalHost()) {
    setSyncStatus("Abrí http://127.0.0.1:8765 o pegá la cookie acá en producción.");
    return;
  }
  const autoBtn = document.querySelector("#session-auto-btn");
  if (autoBtn) autoBtn.disabled = true;
  setSyncStatus("Abrí Chrome en suno.com si hace falta; iniciá sesión con Gmail…");
  try {
    const response = await fetch(`${state.localApi}/api/sesion/auto`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subir_github: true }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      setSyncStatus(body.detail || "No se pudo capturar la cookie");
      return;
    }
    document.querySelector("#session-dialog")?.close();
    state.tieneSesion = true;
    setSyncControls();
    setSyncStatus("Sesión conectada. Sincronizando tu biblioteca…");
    await syncSunoLibrary();
  } finally {
    if (autoBtn) autoBtn.disabled = false;
  }
});

document.querySelector("#session-save-local-btn")?.addEventListener("click", async () => {
  const cookie = document.querySelector("#cookie-input")?.value.trim() || "";
  if (!cookie) {
    setSyncStatus("Pegá la cookie __client o usá conexión automática.");
    return;
  }
  await saveLocalSunoSession(cookie);
});

document.querySelector("#session-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const cookie = document.querySelector("#cookie-input")?.value.trim() || "";
  if (!cookie) {
    setSyncStatus("Pegá __client de auth.suno.com (eyJ…).");
    return;
  }
  if (isPublishedWeb()) {
    const submitBtn = document.querySelector("#session-submit-btn");
    if (submitBtn) submitBtn.disabled = true;
    try {
      await saveRemoteSunoSession(cookie);
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
    return;
  }
  if (!state.localApi && !isLocalHost()) {
    setSyncStatus("Abrí http://127.0.0.1:8765 en tu PC.");
    return;
  }
  const submitBtn = document.querySelector("#session-submit-btn");
  if (submitBtn) submitBtn.disabled = true;
  try {
    await saveLocalSunoSession(cookie);
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
});

document.querySelector("#sync-btn")?.addEventListener("click", async () => {
  if (state.syncing) return;
  state.syncing = true;
  const syncBtn = document.querySelector("#sync-btn");
  if (syncBtn) syncBtn.disabled = true;
  try {
    await syncSunoLibrary();
  } catch {
    setSyncStatus("No se pudo actualizar. Probá Ctrl+F5.");
  } finally {
    state.syncing = false;
    if (syncBtn) syncBtn.disabled = false;
  }
});

async function boot() {
  await configureSessionDialog();
  paintKaraokeOffset();
  const savedVolume = Number(localStorage.getItem("suno-volume"));
  if (Number.isFinite(savedVolume)) {
    audio.volume = savedVolume;
    document.querySelector("#volume").value = String(savedVolume);
  } else {
    audio.volume = 0.85;
  }
  await probeLocalApi();
  await reloadCatalog();
}

boot();

