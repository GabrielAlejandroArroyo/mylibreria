from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from scripts.migrar_catalogo_supabase import (
    catalog_track_to_row,
    chunk_rows,
    count_expected_tracks,
    count_tracks_in_supabase,
    load_catalog,
    run_migration,
    upsert_tracks,
)


def test_catalog_track_to_row_maps_me_gusta_and_storage() -> None:
    row = catalog_track_to_row(
        {
            "id": "5de86a89-870b-497b-8257-8c75f879f1a8",
            "titulo": "For a Better Day",
            "archivo": "audio\\foo.m4a",
            "me_gusta": True,
            "estado": "bajado",
            "duracion_seg": 181.9,
            "reproducciones": 4,
        }
    )
    assert row["id"] == "5de86a89-870b-497b-8257-8c75f879f1a8"
    assert row["me_gusta_catalogo"] is True
    assert row["audio_storage_path"] == "audio/5de86a89-870b-497b-8257-8c75f879f1a8.m4a"


def test_count_expected_excludes_error_rows() -> None:
    items = [
        {"id": "a", "estado": "bajado"},
        {"id": "b", "estado": "error"},
        {"id": "c", "estado": "bajado"},
    ]
    assert count_expected_tracks(items) == 2


def test_chunk_rows_splits_batches() -> None:
    rows = [{"id": str(i)} for i in range(5)]
    assert len(chunk_rows(rows, 2)) == 3
    assert len(chunk_rows(rows, 10)) == 1


def test_upsert_tracks_posts_batches() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert "resolution=merge-duplicates" in request.headers.get("Prefer", "")
        payload = request.read()
        import json

        calls.append(len(json.loads(payload)))
        return httpx.Response(201)

    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    rows = [{"id": "1"}, {"id": "2"}, {"id": "3"}]
    written = upsert_tracks(
        base_url="http://127.0.0.1:55321",
        service_key="service-key",
        rows=rows,
        batch_size=2,
        client=client,
    )
    assert written == 3
    assert calls == [2, 1]


def test_count_tracks_in_supabase_reads_content_range() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-range": "0-24/616"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert (
        count_tracks_in_supabase(
            base_url="http://127.0.0.1:55321",
            key="anon",
            client=client,
        )
        == 616
    )


def test_run_migration_dry_run_counts_catalog(tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text(
        '[{"id": "x", "estado": "bajado"}, {"id": "y", "estado": "error"}]',
        encoding="utf-8",
    )
    result = run_migration(catalog_path=catalog, dry_run=True)
    assert result["ok"] is True
    assert result["catalog_total"] == 2
    assert result["expected_non_error"] == 1


def test_load_catalog_real_file_count() -> None:
    root = Path(__file__).resolve().parents[1]
    catalog = root / "catalogo.json"
    if not catalog.is_file():
        pytest.skip("catalogo.json not in workspace")
    items = load_catalog(catalog)
    assert len(items) >= 1
    assert count_expected_tracks(items) == len(items)