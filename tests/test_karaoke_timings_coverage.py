"""Karaoke timings must cover singable catalog tracks (issue #52)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _tracks_with_singable_lines() -> list[str]:
    from karaoke_ia import parse_lyric_items

    raw = json.loads((ROOT / "catalogo.json").read_text(encoding="utf-8"))
    rows = raw if isinstance(raw, list) else raw.get("temas", [])
    ids: list[str] = []
    for row in rows:
        if row.get("estado") in {"error"}:
            continue
        lyrics = str(row.get("letra") or "").strip()
        if not lyrics:
            continue
        line_count = sum(1 for item in parse_lyric_items(lyrics) if item.kind == "line")
        if line_count:
            ids.append(row["id"])
    return ids


def test_root_karaoke_timings_cover_catalog() -> None:
    timings = json.loads((ROOT / "karaoke_timings.json").read_text(encoding="utf-8"))
    ids = _tracks_with_singable_lines()
    missing = [track_id for track_id in ids if not timings.get(track_id, {}).get("starts")]
    assert not missing, f"missing karaoke starts for {len(missing)} tracks, e.g. {missing[:3]}"


def test_docs_karaoke_timings_matches_root() -> None:
    root = ROOT / "karaoke_timings.json"
    docs = ROOT / "docs" / "karaoke_timings.json"
    assert docs.is_file(), "run generar_sitio.py after updating karaoke_timings.json"
    assert root.read_bytes() == docs.read_bytes()