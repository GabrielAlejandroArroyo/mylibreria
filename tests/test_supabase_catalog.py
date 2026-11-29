from __future__ import annotations

import httpx
import pytest

from supabase_catalog import (
    CatalogUnavailableError,
    fetch_tracks_and_sync_meta,
    push_catalog_items_to_supabase,
    supabase_row_to_catalog_item,
)


def test_supabase_row_to_catalog_item_maps_me_gusta() -> None:
    item = supabase_row_to_catalog_item(
        {"id": "abc", "titulo": "T", "me_gusta_catalogo": True, "estilo": "Pop"}
    )
    assert item["me_gusta"] is True
    assert item["id"] == "abc"


def test_fetch_tracks_raises_when_unconfigured() -> None:
    with pytest.raises(CatalogUnavailableError, match="no configurado"):
        fetch_tracks_and_sync_meta(base_url="", publishable_key="")


def test_fetch_tracks_reads_meta_and_tracks() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/tracks"):
            return httpx.Response(200, json=[{"id": "1", "titulo": "A", "estilo": "Rock"}])
        return httpx.Response(200, json=[{"id": "default", "nuevos": ["1"], "ultima_sync": "2026-01-01"}])

    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://127.0.0.1:55321",
    )
    rows, meta = fetch_tracks_and_sync_meta(
        base_url="http://127.0.0.1:55321",
        publishable_key="anon",
        client=client,
    )
    assert len(rows) == 1
    assert meta["nuevos"] == ["1"]


def test_push_catalog_requires_service_key(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:55321")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "")
    pushed = push_catalog_items_to_supabase(
        [{"id": "x", "estado": "bajado", "titulo": "X"}],
        {"ultima_sync": "2026-01-01", "nuevos": [], "conocidos": []},
    )
    assert pushed is False