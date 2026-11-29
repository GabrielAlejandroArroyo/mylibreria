"""Fill karaoke_timings.json for catalog tracks missing `starts` (structure-based)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from karaoke_ia import parse_lyric_items, sync_track  # noqa: E402

CATALOG = ROOT / "catalogo.json"
OUTPUT = ROOT / "karaoke_timings.json"


def load_catalog() -> list[dict]:
    raw = json.loads(CATALOG.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        return list(raw.get("temas") or [])
    return list(raw)


def main() -> None:
    catalog = [row for row in load_catalog() if row.get("estado") not in {"error"}]
    existing = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.is_file() else {}
    def has_singable_lines(row: dict) -> bool:
        lyrics = str(row.get("letra") or "").strip()
        if not lyrics:
            return False
        return any(item.kind == "line" for item in parse_lyric_items(lyrics))

    pending = [
        row
        for row in catalog
        if has_singable_lines(row)
        and not (existing.get(row["id"]) or {}).get("starts")
    ]
    if not pending:
        print('{"ok": true, "filled": 0, "total": %d}' % len(existing))
        return
    filled = 0
    for row in pending:
        payload = sync_track(
            clip_id=row["id"],
            lyrics=str(row.get("letra") or ""),
            duration_sec=float(row.get("duracion_seg") or 0),
            api_key="",
            use_whisper=False,
            use_llm=False,
            modelo=str(row.get("version_modelo") or row.get("modelo") or ""),
            title=str(row.get("titulo") or ""),
            estilo=str(row.get("estilo") or ""),
        )
        existing[row["id"]] = {
            "lead": payload["lead"],
            "method": payload["method"],
            "starts": payload["starts"],
            "ends": payload.get("ends") or [],
            "modelo": payload.get("modelo") or "",
        }
        filled += 1
    OUTPUT.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({"ok": True, "filled": filled, "total": len(existing)}))


if __name__ == "__main__":
    main()