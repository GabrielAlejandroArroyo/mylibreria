"""Reproductor local de la biblioteca Suno."""

from __future__ import annotations

import json
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "catalogo.json"
WEB_DIR = ROOT / "web"
PLAYABLE_DIR = ROOT / "playable"
DOCS_AUDIO = ROOT / "docs" / "audio"
STATE_PATH = ROOT / "sync_estado.json"

STYLE_TAGS: tuple[tuple[str, str], ...] = (
    ("cumbia", "Cumbia"),
    ("reggaeton", "Reggaeton"),
    ("turreo", "Turreo"),
    ("rkt", "RKT"),
    ("trap", "Trap"),
    ("hip-hop", "Hip hop"),
    ("hip hop", "Hip hop"),
    ("rap", "Rap"),
    ("rock", "Rock"),
    ("punk", "Punk"),
    ("metal", "Metal"),
    ("pop", "Pop"),
    ("indie", "Indie"),
    ("jazz", "Jazz"),
    ("blues", "Blues"),
    ("folk", "Folk"),
    ("country", "Country"),
    ("electronic", "Electrónica"),
    ("edm", "EDM"),
    ("house", "House"),
    ("techno", "Techno"),
    ("disco", "Disco"),
    ("funk", "Funk"),
    ("soul", "Soul"),
    ("r&b", "R&B"),
    ("ballad", "Balada"),
    ("tango", "Tango"),
    ("salsa", "Salsa"),
    ("bachata", "Bachata"),
    ("lo-fi", "Lo-fi"),
    ("lofi", "Lo-fi"),
    ("ambient", "Ambient"),
)

_cache: dict[str, object] = {"mtime": -1.0, "tracks": []}
_sync_lock = threading.Lock()


def extract_tags(style: str) -> list[str]:
    lowered = (style or "").lower()
    found: list[str] = []
    for needle, label in STYLE_TAGS:
        if needle in lowered and label not in found:
            found.append(label)
        if len(found) == 3:
            break
    return found


def tracks_from_raw_items(raw: list[dict], nuevos: set[str]) -> tuple[list[dict], dict[str, dict]]:
    tracks: list[dict] = []
    raw_by_id: dict[str, dict] = {}
    for item in raw:
        if item.get("estado") == "error":
            continue
        clip_id = item["id"]
        raw_by_id[clip_id] = item
        style = str(item.get("estilo") or "").strip()
        tracks.append(
            {
                "id": clip_id,
                "titulo": item.get("titulo") or "Sin título",
                "duracion_seg": float(item.get("duracion_seg") or 0),
                "creado": item.get("creado") or "",
                "estilo": style,
                "estilo_corto": style[:140],
                "etiquetas": extract_tags(style),
                "instrumental": bool(item.get("instrumental")),
                "me_gusta": bool(item.get("me_gusta")),
                "reproducciones": int(item.get("reproducciones") or 0),
                "autor": item.get("autor") or "Suno",
                "portada": item.get("portada") or "",
                "url_suno": item.get("url_suno") or "",
                "modelo": item.get("version_modelo") or item.get("modelo") or "",
                "nuevo": clip_id in nuevos,
            }
        )
    tracks.sort(key=lambda track: track["creado"], reverse=True)
    return tracks, raw_by_id


def _load_tracks_from_json() -> list[dict]:
    if not CATALOG_PATH.is_file():
        _cache["mtime"] = 0.0
        _cache["tracks"] = []
        _cache["by_id"] = {}
        _cache["raw_by_id"] = {}
        return []
    mtime = CATALOG_PATH.stat().st_mtime
    if mtime == _cache["mtime"]:
        return _cache["tracks"]  # type: ignore[return-value]
    raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else {}
    nuevos = set(state.get("nuevos") or [])
    tracks, raw_by_id = tracks_from_raw_items(raw, nuevos)
    _cache["mtime"] = mtime
    _cache["tracks"] = tracks
    _cache["by_id"] = {track["id"]: track for track in tracks}
    _cache["raw_by_id"] = raw_by_id
    _cache.pop("error", None)
    return tracks


def _load_tracks_from_supabase() -> list[dict]:
    from supabase_catalog import (
        CatalogUnavailableError,
        fetch_tracks_and_sync_meta,
        resolve_urls_and_keys,
        supabase_row_to_catalog_item,
    )

    token = _cache.get("supabase_token")
    if token == _cache.get("supabase_fingerprint") and _cache.get("tracks"):
        return _cache["tracks"]  # type: ignore[return-value]

    base_url, publishable, _ = resolve_urls_and_keys()
    track_rows, meta = fetch_tracks_and_sync_meta(base_url=base_url, publishable_key=publishable)
    nuevos = set(meta.get("nuevos") or [])
    raw = [supabase_row_to_catalog_item(row) for row in track_rows]
    tracks, raw_by_id = tracks_from_raw_items(raw, nuevos)
    _cache["supabase_fingerprint"] = f"{base_url}|{len(track_rows)}"
    _cache["mtime"] = -2.0
    _cache["tracks"] = tracks
    _cache["by_id"] = {track["id"]: track for track in tracks}
    _cache["raw_by_id"] = raw_by_id
    _cache["sync_meta"] = meta
    _cache.pop("error", None)
    return tracks


def load_tracks(*, raise_supabase_errors: bool = False) -> list[dict]:
    from supabase_catalog import CatalogUnavailableError, catalog_source

    if catalog_source() == "supabase":
        try:
            return _load_tracks_from_supabase()
        except CatalogUnavailableError as exc:
            _cache["error"] = str(exc)
            if raise_supabase_errors:
                raise
            return []
    return _load_tracks_from_json()


def catalog_error_message() -> str:
    err = _cache.get("error")
    return str(err) if err else ""


def invalidate_cache() -> None:
    _cache["mtime"] = -1.0
    _cache.pop("supabase_fingerprint", None)
    _cache.pop("error", None)
    _cache["tracks"] = []
    _cache["by_id"] = {}
    _cache["raw_by_id"] = {}
    _cache.pop("sync_meta", None)


def track_or_404(track_id: str) -> dict:
    load_tracks()
    track = _cache["by_id"].get(track_id)  # type: ignore[union-attr]
    if not track:
        raise HTTPException(status_code=404, detail="Tema no encontrado")
    return track


def resolve_playable(track_id: str) -> Path | None:
    candidates = [
        PLAYABLE_DIR / f"{track_id}.m4a",
        DOCS_AUDIO / f"{track_id}.m4a",
    ]
    for path in candidates:
        if path.is_file() and path.stat().st_size > 1000:
            return path
    return None


def prepare_playable(track_id: str) -> Path:
    ready = resolve_playable(track_id)
    if ready:
        return ready
    from sincronizar import by_clip_from_library, materializar_audio
    from suno_cliente import obtener_sesion

    clip = by_clip_from_library(track_id)
    if not clip:
        raise HTTPException(status_code=404, detail="No hay metadatos de este tema")
    try:
        sesion = obtener_sesion()
        ready = materializar_audio(sesion, clip)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if ready is None:
        raise HTTPException(status_code=409, detail="No se pudo dejar este audio listo para escuchar")
    return ready


def loop_sync() -> None:
    from sincronizar import sincronizar

    if not _sync_lock.acquire(blocking=False):
        return
    try:
        sincronizar(publicar_web=True)
        invalidate_cache()
    except Exception:
        pass
    finally:
        _sync_lock.release()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="Biblioteca Suno", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SesionIn(BaseModel):
    cookie: str = Field(min_length=20)


@app.get("/")
def inicio() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/estilos.css")
def estilos() -> FileResponse:
    return FileResponse(WEB_DIR / "estilos.css")


@app.get("/app.js")
def script() -> FileResponse:
    return FileResponse(WEB_DIR / "app.js")


def _catalog_payload_for_web() -> dict:
    from supabase_catalog import catalog_source

    tracks = load_tracks()
    labels: list[str] = []
    for track in tracks:
        for label in track["etiquetas"]:
            if label not in labels:
                labels.append(label)
    nuevos = [track["id"] for track in tracks if track.get("nuevo")]
    ultima = ""
    if catalog_source() == "supabase":
        meta = _cache.get("sync_meta")
        if isinstance(meta, dict):
            ultima = meta.get("ultima_sync") or ""
            nuevos = list(meta.get("nuevos") or nuevos)
    else:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else {}
        ultima = state.get("ultima_sync") or ""
        nuevos = list(state.get("nuevos") or nuevos)
    return {
        "ok": True,
        "total": len(tracks),
        "etiquetas": labels,
        "temas": tracks,
        "ultima_sync": ultima,
        "nuevos": nuevos,
        "catalog_source": catalog_source(),
    }


@app.get("/temas.json")
def catalogo_web():
    from supabase_catalog import catalog_source

    if catalog_source() == "supabase":
        err = catalog_error_message()
        tracks = load_tracks()
        if err and not tracks:
            return JSONResponse(
                status_code=503,
                content={
                    "ok": False,
                    "error": err,
                    "total": 0,
                    "etiquetas": [],
                    "temas": [],
                    "ultima_sync": "",
                    "nuevos": [],
                    "catalog_source": "supabase",
                },
            )
        return _catalog_payload_for_web()
    path = WEB_DIR / "temas.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Generá el sitio con generar_sitio.py")
    return FileResponse(path)


@app.get("/api/ping")
def ping() -> dict:
    from suno_cliente import load_env

    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else {}
    from supabase_catalog import catalog_source

    ultima = state.get("ultima_sync") or ""
    nuevos_count = len(state.get("nuevos") or [])
    if catalog_source() == "supabase":
        meta = _cache.get("sync_meta") or {}
        if isinstance(meta, dict) and meta.get("ultima_sync"):
            ultima = meta.get("ultima_sync") or ultima
            nuevos_count = len(meta.get("nuevos") or [])
    return {
        "ok": True,
        "tiene_sesion": bool(load_env().get("SUNO_COOKIE")),
        "ultima_sync": ultima,
        "nuevos": nuevos_count,
        "catalog_source": catalog_source(),
        "catalog_error": catalog_error_message() or None,
    }


@app.post("/api/sesion")
def guardar_sesion(payload: SesionIn) -> dict:
    from suno_cliente import SunoSesion, save_cookie

    sesion = SunoSesion(payload.cookie)
    info = sesion.conectar()
    save_cookie(payload.cookie)
    return {"ok": True, **info}


@app.post("/api/sincronizar")
def sincronizar_ahora() -> dict:
    from sincronizar import sincronizar

    if not _sync_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Ya hay una sincronización en curso")
    try:
        resultado = sincronizar(publicar_web=True)
        invalidate_cache()
        resultado["ok"] = True
        return resultado
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        _sync_lock.release()


@app.get("/api/recargar")
def recargar_catalogo() -> dict:
    from generar_sitio import build_tracks
    import generar_sitio as gs

    gs.main()
    invalidate_cache()
    payload = build_tracks()
    return {"ok": True, "total": payload["total"], "ultima_sync": payload.get("ultima_sync")}


@app.get("/api/temas")
def listar_temas() -> dict:
    from supabase_catalog import catalog_source

    tracks = load_tracks()
    catalog_err = catalog_error_message()
    if catalog_source() == "supabase" and catalog_err and not tracks:
        return {
            "ok": False,
            "error": catalog_err,
            "catalog_source": "supabase",
            "total": 0,
            "etiquetas": [],
            "temas": [],
        }
    labels: list[str] = []
    for track in tracks:
        for label in track["etiquetas"]:
            if label not in labels:
                labels.append(label)
    body = {"ok": True, "total": len(tracks), "etiquetas": labels, "temas": tracks}
    if catalog_source() == "supabase":
        body["catalog_source"] = "supabase"
    return body


@app.get("/api/temas/{track_id}")
def detalle_tema(track_id: str) -> dict:
    track = track_or_404(track_id)
    raw = _cache["raw_by_id"][track_id]  # type: ignore[index]
    return {**track, "letra": raw.get("letra") or "", "descripcion": raw.get("descripcion") or ""}


@app.get("/api/audio/{track_id}")
def audio_tema(track_id: str) -> FileResponse:
    track_or_404(track_id)
    audio_path = prepare_playable(track_id)
    return FileResponse(audio_path, media_type="audio/mp4", filename=audio_path.name)
