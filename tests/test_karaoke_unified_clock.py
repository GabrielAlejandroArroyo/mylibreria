"""Issue #51: karaoke clock follows HTML5 audio on static site."""

from __future__ import annotations

import re
from pathlib import Path

APP_JS = Path(__file__).resolve().parent.parent / "web" / "app.js"


def test_audio_url_preferred_before_embed() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    assert "function audioUrl(track)" in source
    assert "CLOUDFRONT_CLIP(track.id)" in source
    assert "state.localApi ? audioUrl" not in source, "playTrack must not gate audio on localApi only"


def test_play_track_uses_html5_when_source_exists() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    match = re.search(
        r"const source = audioUrl\(track\);[\s\S]{0,400}state\.usingEmbed = false",
        source,
    )
    assert match, "playTrack should clear embed mode when using audio element"


def test_embed_pool_disabled_on_static_site() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    assert re.search(
        r"function shouldUseEmbedPool\(\)\s*\{[\s\S]*?return false",
        source,
    ), "static site should not warm hidden Suno iframes (double audio)"


def test_timeupdate_uses_playback_elapsed() -> None:
    source = APP_JS.read_text(encoding="utf-8")
    assert "function syncHtml5UiFromAudio" in source
    assert "updateKaraokeHighlight(elapsed)" in source
    assert "updateKaraokeHighlight(audio.currentTime)" not in source