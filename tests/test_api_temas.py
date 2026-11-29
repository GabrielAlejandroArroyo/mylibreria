"""API behaviour for catalog listing."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

import servidor


def test_listar_temas_sin_archivo_catalogo(monkeypatch, tmp_path: Path) -> None:
    missing = tmp_path / "no-catalog.json"
    monkeypatch.setattr(servidor, "CATALOG_PATH", missing)
    monkeypatch.setattr(servidor, "STATE_PATH", tmp_path / "no-state.json")
    servidor.invalidate_cache()

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "total": 0, "etiquetas": [], "temas": []}


def test_listar_temas_catalogo_vacio(monkeypatch, tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(servidor, "CATALOG_PATH", catalog)
    monkeypatch.setattr(servidor, "STATE_PATH", tmp_path / "sync_estado.json")
    servidor.invalidate_cache()

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["temas"] == []
    assert body["etiquetas"] == []


def test_listar_temas_skips_error_rows(monkeypatch, tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text(
        json.dumps(
            [
                {"id": "a", "estilo": "cumbia", "estado": "error"},
                {
                    "id": "b",
                    "titulo": "Demo",
                    "estilo": "Reggaeton fiesta",
                    "duracion_seg": 120,
                    "creado": "2025-01-01",
                },
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(servidor, "CATALOG_PATH", catalog)
    monkeypatch.setattr(servidor, "STATE_PATH", tmp_path / "sync_estado.json")
    servidor.invalidate_cache()

    client = TestClient(servidor.app)
    response = client.get("/api/temas")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["temas"][0]["id"] == "b"
    assert body["etiquetas"] == ["Reggaeton"]