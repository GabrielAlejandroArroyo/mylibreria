"""Regression checks for karaoke sync audit (#50)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_JS = ROOT / "web" / "app.js"
DOCS_TEMAS = ROOT / "docs" / "temas.json"
DOCS_TIMINGS = ROOT / "docs" / "karaoke_timings.json"


def _catalog_temas() -> list[dict]:
    payload = json.loads(DOCS_TEMAS.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return payload
    return list(payload.get("temas") or [])


def test_karaoke_timings_shipped_with_site() -> None:
    assert DOCS_TIMINGS.is_file(), "docs/karaoke_timings.json must exist for published karaoke"
    payload = json.loads(DOCS_TIMINGS.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    assert payload, "karaoke_timings.json should not be empty"


def test_timing_coverage_reported() -> None:
    temas = _catalog_temas()
    timings = json.loads(DOCS_TIMINGS.read_text(encoding="utf-8"))
    with_starts = sum(
        1
        for track in temas
        if timings.get(track["id"], {}).get("starts")
    )
    assert len(temas) >= 1
    assert with_starts >= len(temas) * 0.9, (
        f"expected most tracks to have karaoke starts; got {with_starts}/{len(temas)}"
    )


def test_playback_uses_dual_elapsed_paths() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    assert "state.usingEmbed" in source
    assert "audio.currentTime" in source
    assert "SUNO_AUTOPLAY_LEAD" in source
    assert "buildLineTimelineFromStarts" in source
    assert "buildLineTimeline(" in source


def test_embed_lead_constant_documented() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    match = re.search(r"const\s+SUNO_AUTOPLAY_LEAD\s*=\s*([\d.]+)", source)
    assert match, "SUNO_AUTOPLAY_LEAD must be defined"
    assert float(match.group(1)) > 0


def test_published_catalog_audio_web_field_exists() -> None:
    """Documents production path: without audio_web, static site uses Suno embed."""
    temas = _catalog_temas()
    with_audio = sum(1 for track in temas if track.get("audio_web"))
    assert with_audio >= 0
    assert "audio_web" in (temas[0].keys() if temas else {"audio_web"})