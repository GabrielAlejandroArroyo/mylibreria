"""One-shot idempotent migration: catalogo.json -> Supabase tracks."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = ROOT / "catalogo.json"
DEFAULT_BATCH = 20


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


def _text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return bool(value)


def _number(value: Any, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    return float(value)


def _int(value: Any, default: int = 0) -> int:
    if value is None or value == "":
        return default
    return int(value)


def catalog_track_to_row(item: dict[str, Any]) -> dict[str, Any]:
    track_id = _text(item.get("id")).strip()
    if not track_id:
        raise ValueError("catalog track missing id")

    audio_storage_path = f"audio/{track_id}.m4a"

    me_gusta = item.get("me_gusta_catalogo", item.get("me_gusta"))

    return {
        "id": track_id,
        "titulo": _text(item.get("titulo"), "Sin título"),
        "estilo": _text(item.get("estilo")),
        "letra": _text(item.get("letra")),
        "descripcion": _text(item.get("descripcion")),
        "duracion_seg": _number(item.get("duracion_seg")),
        "creado": item.get("creado"),
        "actualizado": item.get("actualizado"),
        "modelo": _text(item.get("modelo")),
        "version_modelo": _text(item.get("version_modelo")),
        "autor": _text(item.get("autor")),
        "usuario": _text(item.get("usuario")),
        "url_suno": _text(item.get("url_suno")),
        "portada": _text(item.get("portada")),
        "estado": _text(item.get("estado")),
        "error": _text(item.get("error")),
        "instrumental": _bool(item.get("instrumental")),
        "me_gusta_catalogo": _bool(me_gusta),
        "reproducciones": _int(item.get("reproducciones")),
        "publica": _bool(item.get("publica")),
        "audio_storage_path": audio_storage_path,
    }


def load_catalog(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("catalogo.json must be a JSON array")
    return raw


def count_expected_tracks(items: list[dict[str, Any]]) -> int:
    return sum(1 for item in items if _text(item.get("estado")) != "error")


def count_error_tracks(items: list[dict[str, Any]]) -> int:
    return sum(1 for item in items if _text(item.get("estado")) == "error")


def rows_from_catalog(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [catalog_track_to_row(item) for item in items]


def chunk_rows(rows: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    if size < 1:
        raise ValueError("batch size must be >= 1")
    return [rows[i : i + size] for i in range(0, len(rows), size)]


def upsert_tracks(
    *,
    base_url: str,
    service_key: str,
    rows: list[dict[str, Any]],
    batch_size: int = DEFAULT_BATCH,
    client: httpx.Client | None = None,
) -> int:
    url = base_url.rstrip("/")
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    owns_client = client is None
    http = client or httpx.Client(timeout=120.0)
    written = 0
    try:
        for batch in chunk_rows(rows, batch_size):
            response = http.post(f"{url}/rest/v1/tracks", headers=headers, json=batch)
            response.raise_for_status()
            written += len(batch)
    finally:
        if owns_client:
            http.close()
    return written


def count_tracks_in_supabase(
    *,
    base_url: str,
    key: str,
    client: httpx.Client | None = None,
) -> int:
    url = base_url.rstrip("/")
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Prefer": "count=exact",
    }
    owns_client = client is None
    http = client or httpx.Client(timeout=60.0)
    try:
        response = http.get(
            f"{url}/rest/v1/tracks",
            params={"select": "id", "estado": "neq.error"},
            headers=headers,
        )
        response.raise_for_status()
        content_range = response.headers.get("content-range", "")
        # format: 0-24/616 or */0
        if "/" not in content_range:
            return 0
        total = content_range.rsplit("/", 1)[-1]
        if total == "*":
            return 0
        return int(total)
    finally:
        if owns_client:
            http.close()


def resolve_supabase_config() -> tuple[str, str, str]:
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
    if not base_url or not service_key:
        raise RuntimeError(
            "Faltan SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY en .env (lectura requiere publishable)"
        )
    if not publishable:
        publishable = service_key
    return base_url, publishable, service_key


def run_migration(
    *,
    catalog_path: Path,
    dry_run: bool = False,
    batch_size: int = DEFAULT_BATCH,
) -> dict[str, Any]:
    items = load_catalog(catalog_path)
    rows = rows_from_catalog(items)
    expected = count_expected_tracks(items)
    errors = count_error_tracks(items)

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "catalog_total": len(items),
            "expected_non_error": expected,
            "error_rows": errors,
            "rows_prepared": len(rows),
        }

    base_url, publishable, service_key = resolve_supabase_config()
    written = upsert_tracks(
        base_url=base_url,
        service_key=service_key,
        rows=rows,
        batch_size=batch_size,
    )
    remote_count = count_tracks_in_supabase(base_url=base_url, key=publishable)
    ok = remote_count == expected
    return {
        "ok": ok,
        "dry_run": False,
        "catalog_total": len(items),
        "expected_non_error": expected,
        "error_rows": errors,
        "upserted": written,
        "remote_non_error": remote_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog",
        type=Path,
        default=DEFAULT_CATALOG,
        help="Path to catalogo.json",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only validate mapping and counts, no HTTP writes",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH,
        help="Tracks per upsert request",
    )
    args = parser.parse_args(argv)
    try:
        result = run_migration(
            catalog_path=args.catalog,
            dry_run=args.dry_run,
            batch_size=args.batch_size,
        )
    except (httpx.HTTPError, RuntimeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())