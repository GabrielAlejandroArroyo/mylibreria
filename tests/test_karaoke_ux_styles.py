"""Issue #53: karaoke UX styles and scroll helper in app.js."""

from __future__ import annotations

from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "web" / "estilos.css"
APP = Path(__file__).resolve().parent.parent / "web" / "app.js"


def test_karaoke_active_line_contrast_styles() -> None:
    text = CSS.read_text(encoding="utf-8")
    assert ".karaoke-line.is-active" in text
    assert ".karaoke-fill" in text
    assert "scroll-margin-block" in text


def test_mobile_karaoke_lyrics_viewport() -> None:
    text = CSS.read_text(encoding="utf-8")
    assert "max-width: 980px" in text
    assert "safe-area-inset-bottom" in text
    assert "-webkit-overflow-scrolling: touch" in text


def test_scroll_karaoke_helper_in_app() -> None:
    source = APP.read_text(encoding="utf-8")
    assert "function scrollKaraokeLyrics" in source
    assert "scrollIntoView" in source