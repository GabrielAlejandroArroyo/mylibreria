"""Static site generation from catalog fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import generar_sitio


def _write_minimal_web(web_dir: Path) -> None:
    web_dir.mkdir(parents=True, exist_ok=True)
    (web_dir / "index.html").write_text("<!doctype html><title>test</title>", encoding="utf-8")
    (web_dir / "estilos.css").write_text("body{}", encoding="utf-8")
    (web_dir / "app.js").write_text("// test", encoding="utf-8")


def test_build_tracks_coherent_payload_and_skips_error(monkeypatch, tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text(
        json.dumps(
            [
                {"id": "bad", "estilo": "x", "estado": "error", "creado": "2025-02-01"},
                {
                    "id": "good",
                    "titulo": "Demo",
                    "estilo": "Reggaeton fiesta",
                    "duracion_seg": 90,
                    "creado": "2025-03-01",
                    "reproducciones": 1,
                },
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    state = tmp_path / "sync_estado.json"
    state.write_text('{"nuevos": ["good"], "ultima_sync": "2025-03-02T00:00:00Z"}', encoding="utf-8")

    monkeypatch.setattr(generar_sitio, "CATALOG_PATH", catalog)
    monkeypatch.setattr(generar_sitio, "STATE_PATH", state)
    monkeypatch.setattr(generar_sitio, "DOCS_AUDIO", tmp_path / "audio")

    payload = generar_sitio.build_tracks()

    assert payload["total"] == 1
    assert payload["temas"][0]["id"] == "good"
    assert payload["temas"][0]["titulo"] == "Demo"
    assert payload["temas"][0]["nuevo"] is True
    assert payload["etiquetas"] == ["Reggaeton"]
    assert payload["ultima_sync"] == "2025-03-02T00:00:00Z"


def test_main_writes_docs_and_web_temas_json(monkeypatch, tmp_path: Path) -> None:
    catalog = tmp_path / "catalogo.json"
    catalog.write_text(
        json.dumps(
            [
                {
                    "id": "abc",
                    "titulo": "Sitio",
                    "estilo": "Cumbia",
                    "creado": "2025-01-01",
                    "duracion_seg": 60,
                }
            ]
        ),
        encoding="utf-8",
    )
    web = tmp_path / "web"
    docs = tmp_path / "docs"
    _write_minimal_web(web)

    monkeypatch.setattr(generar_sitio, "CATALOG_PATH", catalog)
    monkeypatch.setattr(generar_sitio, "STATE_PATH", tmp_path / "missing-sync.json")
    monkeypatch.setattr(generar_sitio, "WEB_DIR", web)
    monkeypatch.setattr(generar_sitio, "DOCS_DIR", docs)
    monkeypatch.setattr(generar_sitio, "DOCS_AUDIO", tmp_path / "audio")
    monkeypatch.setattr(generar_sitio, "ROOT", tmp_path)

    generar_sitio.main()

    assert (docs / "index.html").is_file()
    assert (docs / "temas.json").is_file()
    assert (web / "temas.json").is_file()
    payload = json.loads((docs / "temas.json").read_text(encoding="utf-8"))
    assert payload["total"] == 1
    assert payload["temas"][0]["id"] == "abc"
    assert (docs / ".nojekyll").is_file()