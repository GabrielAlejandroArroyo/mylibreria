from __future__ import annotations

from fastapi.testclient import TestClient

import servidor


def test_listar_temas_supabase_error_message(monkeypatch) -> None:
    monkeypatch.setattr("supabase_catalog.load_dotenv_simple", lambda: None)
    monkeypatch.setattr("supabase_catalog.catalog_source", lambda: "supabase")

    def boom(**_kwargs):
        from supabase_catalog import CatalogUnavailableError

        raise CatalogUnavailableError("Supabase no configurado en test")

    monkeypatch.setattr("supabase_catalog.fetch_tracks_and_sync_meta", boom)
    servidor.invalidate_cache()

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert body["total"] == 0
    assert "Supabase" in body["error"]


def test_listar_temas_supabase_matches_fixture(monkeypatch) -> None:
    monkeypatch.setattr("supabase_catalog.load_dotenv_simple", lambda: None)
    monkeypatch.setattr("supabase_catalog.catalog_source", lambda: "supabase")
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:55321")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "anon-key")
    servidor.invalidate_cache()

    def fake_fetch(**_kwargs):
        return (
            [
                {
                    "id": "9f9f9f9f-9f9f-9f9f-9f9f-9f9f9f9f9f9f",
                    "titulo": "Desde DB",
                    "estilo": "Cumbia villera",
                    "duracion_seg": 120,
                    "creado": "2026-01-01",
                    "me_gusta_catalogo": False,
                    "estado": "bajado",
                }
            ],
            {"id": "default", "nuevos": [], "ultima_sync": "2026-02-01"},
        )

    monkeypatch.setattr("supabase_catalog.fetch_tracks_and_sync_meta", fake_fetch)

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["total"] == 1
    assert body["temas"][0]["titulo"] == "Desde DB"