"""Business rules for style tag extraction."""

from __future__ import annotations

from catalog_tags import extract_tags


def test_extract_tags_empty_style() -> None:
    assert extract_tags("") == []


def test_extract_tags_single_genre() -> None:
    assert extract_tags("Lo-fi chill beat") == ["Lo-fi"]


def test_extract_tags_known_combo_order() -> None:
    """Order follows STYLE_TAGS table (cumbia before reggaeton)."""
    assert extract_tags("fiesta reggaeton cumbia") == ["Cumbia", "Reggaeton"]


def test_extract_tags_caps_at_three() -> None:
    style = "cumbia reggaeton trap rock pop jazz"
    assert extract_tags(style) == ["Cumbia", "Reggaeton", "Trap"]


def test_extract_tags_no_duplicate_labels() -> None:
    assert extract_tags("hip hop hip-hop freestyle") == ["Hip hop"]