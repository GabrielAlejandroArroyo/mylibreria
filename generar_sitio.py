"""Genera el sitio estático para GitHub Pages."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from catalog_nuevos import dias_nuevos, es_tema_reciente
from catalog_tags import extract_tags

ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "catalogo.json"
WEB_DIR = ROOT / "web"
DOCS_DIR = ROOT / "docs"
DOCS_AUDIO = DOCS_DIR / "audio"
STATE_PATH = ROOT / "sync_estado.json"


def build_tracks() -> dict:
    raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8")) if CATALOG_PATH.is_file() else []
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else {}
    nuevos = set(state.get("nuevos") or [])
    ventana = dias_nuevos()
    tracks: list[dict] = []
    for item in raw:
        if item.get("estado") in {"error"}:
            continue
        style = str(item.get("estilo") or "").strip()
        clip_id = item["id"]
        web_audio = ""
        candidate = DOCS_AUDIO / f"{clip_id}.m4a"
        if candidate.is_file() and candidate.stat().st_size > 1000:
            web_audio = f"audio/{clip_id}.m4a"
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
                "letra": item.get("letra") or "",
                "audio_web": web_audio,
                "nuevo": clip_id in nuevos
                or es_tema_reciente(item.get("creado") or "", dias=ventana),
            }
        )
    tracks.sort(key=lambda track: track["creado"], reverse=True)
    nuevos_ids = [track["id"] for track in tracks if track["nuevo"]]
    labels: list[str] = []
    for track in tracks:
        for label in track["etiquetas"]:
            if label not in labels:
                labels.append(label)
    return {
        "total": len(tracks),
        "etiquetas": labels,
        "temas": tracks,
        "ultima_sync": state.get("ultima_sync") or datetime.now(timezone.utc).isoformat(),
        "nuevos": nuevos_ids,
        "nuevos_dias": ventana,
    }


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_tracks()
    catalog = json.dumps(payload, ensure_ascii=False)
    (DOCS_DIR / "temas.json").write_text(catalog, encoding="utf-8")
    (WEB_DIR / "temas.json").write_text(catalog, encoding="utf-8")
    for name in ("index.html", "estilos.css", "app.js", "public-config.js"):
        src = WEB_DIR / name
        if src.is_file():
            shutil.copy2(src, DOCS_DIR / name)
    karaoke_src = ROOT / "karaoke_timings.json"
    if karaoke_src.is_file():
        shutil.copy2(karaoke_src, DOCS_DIR / "karaoke_timings.json")
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"sitio listo: {payload['total']} temas en {DOCS_DIR}")


if __name__ == "__main__":
    main()
