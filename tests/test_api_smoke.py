"""Smoke tests for core API endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

import servidor


def test_ping_responds_200(monkeypatch, tmp_path: Path) -> None:
    state = tmp_path / "sync_estado.json"
    state.write_text('{"ultima_sync": "2025-01-01", "nuevos": ["x"]}', encoding="utf-8")
    monkeypatch.setattr(servidor, "STATE_PATH", state)
    monkeypatch.setenv("SUNO_COOKIE", "")

    client = TestClient(servidor.app)
    response = client.get("/api/ping")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["ultima_sync"] == "2025-01-01"
    assert body["nuevos"] == 1


def test_temas_responds_200_with_fixture_catalog(monkeypatch, tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text(
        json.dumps(
            [
                {
                    "id": "t1",
                    "titulo": "Ping Temas",
                    "estilo": "Rock alternativo",
                    "creado": "2025-06-01",
                    "duracion_seg": 100,
                }
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(servidor, "CATALOG_PATH", catalog)
    monkeypatch.setattr(servidor, "STATE_PATH", tmp_path / "sync.json")
    servidor.invalidate_cache()

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["temas"][0]["titulo"] == "Ping Temas"
    assert "Rock" in body["etiquetas"][0] or body["etiquetas"] == ["Rock"]