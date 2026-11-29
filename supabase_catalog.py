"""Supabase REST helpers for tracks and sync_meta."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent

DEFAULT_BATCH = 20


class CatalogUnavailableError(Exception):
    """Supabase unreachable or misconfigured."""


def load_dotenv_simple() -> None:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def catalog_source() -> str:
    load_dotenv_simple()
    raw = (os.environ.get("CATALOG_SOURCE") or "json").strip().lower()
    if raw not in {"json", "supabase"}:
        return "json"
    return raw


def resolve_urls_and_keys() -> tuple[str, str, str]:
    load_dotenv_simple()
    base_url = (
        os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL") or ""
    ).rstrip("/")
    publishable = (
        os.environ.get("SUPABASE_PUBLISHABLE_KEY")
        or os.environ.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
        or os.environ.get("SUPABASE_ANON_KEY")
        or ""
    )
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    return base_url, publishable, service_key


def _auth_headers(key: str) -> dict[str, str]:
    return {"apikey": key, "Authorization": f"Bearer {key}"}


def catalog_item_to_row(item: dict[str, Any]) -> dict[str, Any]:
    from scripts.migrar_catalogo_supabase import catalog_track_to_row

    return catalog_track_to_row(item)


def chunk_rows(rows: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    return [rows[i : i + size] for i in range(0, len(rows), size)]


def upsert_tracks(
    *,
    base_url: str,
    service_key: str,
    rows: list[dict[str, Any]],
    batch_size: int = DEFAULT_BATCH,
    client: httpx.Client | None = None,
) -> int:
    from scripts.migrar_catalogo_supabase import upsert_tracks as _upsert

    return _upsert(
        base_url=base_url,
        service_key=service_key,
        rows=rows,
        batch_size=batch_size,
        client=client,
    )


def upsert_sync_meta(
    *,
    base_url: str,
    service_key: str,
    payload: dict[str, Any],
    client: httpx.Client | None = None,
) -> None:
    url = base_url.rstrip("/")
    headers = {
        **_auth_headers(service_key),
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    row = {
        "id": payload.get("id") or "default",
        "ultima_sync": payload.get("ultima_sync"),
        "nuevos": payload.get("nuevos") or [],
        "conocidos": payload.get("conocidos") or [],
    }
    owns = client is None
    http = client or httpx.Client(timeout=60.0)
    try:
        response = http.post(f"{url}/rest/v1/sync_meta", headers=headers, json=[row])
        response.raise_for_status()
    finally:
        if owns:
            http.close()


def fetch_tracks_and_sync_meta(
    *,
    base_url: str,
    publishable_key: str,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not base_url or not publishable_key:
        raise CatalogUnavailableError(
            "Supabase no configurado: faltan SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY en .env"
        )

    owns = client is None
    http = client or httpx.Client(timeout=60.0)
    headers = _auth_headers(publishable_key)
    try:
        tracks_response = http.get(
            f"{base_url}/rest/v1/tracks",
            params={
                "select": "*",
                "estado": "neq.error",
                "order": "creado.desc.nullslast",
            },
            headers=headers,
        )
        if tracks_response.status_code >= 500:
            raise CatalogUnavailableError("Supabase no responde (error del servidor). Probá más tarde.")
        if tracks_response.status_code >= 400:
            raise CatalogUnavailableError(
                f"No se pudo leer el catálogo en Supabase (HTTP {tracks_response.status_code})."
            )
        track_rows = tracks_response.json()
        if not isinstance(track_rows, list):
            raise CatalogUnavailableError("Respuesta inesperada de Supabase al listar temas.")

        meta_response = http.get(
            f"{base_url}/rest/v1/sync_meta",
            params={"select": "*", "id": "eq.default"},
            headers=headers,
        )
        meta_payload: dict[str, Any] = {}
        if meta_response.status_code == 200:
            body = meta_response.json()
            if isinstance(body, list) and body:
                meta_payload = body[0]
        return track_rows, meta_payload
    except httpx.HTTPError as exc:
        raise CatalogUnavailableError(
            "No se pudo conectar a Supabase. ¿Está levantado el stack local (scripts/supabase-local.ps1)?"
        ) from exc
    finally:
        if owns:
            http.close()


def push_catalog_items_to_supabase(items: list[dict[str, Any]], sync_state: dict[str, Any]) -> bool:
    base_url, _, service_key = resolve_urls_and_keys()
    if not base_url or not service_key:
        return False
    rows = [catalog_item_to_row(item) for item in items if item.get("estado") != "error"]
    upsert_tracks(base_url=base_url, service_key=service_key, rows=rows)
    upsert_sync_meta(
        base_url=base_url,
        service_key=service_key,
        payload={
            "id": "default",
            "ultima_sync": sync_state.get("ultima_sync"),
            "nuevos": sync_state.get("nuevos") or [],
            "conocidos": sync_state.get("conocidos") or [],
        },
    )
    return True


def supabase_row_to_catalog_item(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "titulo": row.get("titulo") or "Sin título",
        "estilo": row.get("estilo") or "",
        "letra": row.get("letra") or "",
        "descripcion": row.get("descripcion") or "",
        "duracion_seg": row.get("duracion_seg") or 0,
        "creado": row.get("creado") or "",
        "actualizado": row.get("actualizado") or "",
        "modelo": row.get("modelo") or "",
        "version_modelo": row.get("version_modelo") or "",
        "instrumental": row.get("instrumental") or False,
        "me_gusta": row.get("me_gusta_catalogo") or False,
        "reproducciones": row.get("reproducciones") or 0,
        "autor": row.get("autor") or "Suno",
        "usuario": row.get("usuario") or "",
        "url_suno": row.get("url_suno") or "",
        "portada": row.get("portada") or "",
        "estado": row.get("estado") or "",
        "error": row.get("error") or "",
        "archivo": row.get("audio_storage_path") or "",
    }