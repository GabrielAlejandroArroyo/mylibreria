"""Estilo → etiquetas para el catálogo (sin depender de FastAPI)."""

from __future__ import annotations

STYLE_TAGS: tuple[tuple[str, str], ...] = (
    ("cumbia", "Cumbia"),
    ("reggaeton", "Reggaeton"),
    ("turreo", "Turreo"),
    ("rkt", "RKT"),
    ("trap", "Trap"),
    ("hip-hop", "Hip hop"),
    ("hip hop", "Hip hop"),
    ("rap", "Rap"),
    ("rock", "Rock"),
    ("punk", "Punk"),
    ("metal", "Metal"),
    ("pop", "Pop"),
    ("indie", "Indie"),
    ("jazz", "Jazz"),
    ("blues", "Blues"),
    ("folk", "Folk"),
    ("country", "Country"),
    ("electronic", "Electrónica"),
    ("edm", "EDM"),
    ("house", "House"),
    ("techno", "Techno"),
    ("disco", "Disco"),
    ("funk", "Funk"),
    ("soul", "Soul"),
    ("r&b", "R&B"),
    ("ballad", "Balada"),
    ("tango", "Tango"),
    ("salsa", "Salsa"),
    ("bachata", "Bachata"),
    ("lo-fi", "Lo-fi"),
    ("lofi", "Lo-fi"),
    ("ambient", "Ambient"),
)


def extract_tags(style: str) -> list[str]:
    lowered = (style or "").lower()
    found: list[str] = []
    for needle, label in STYLE_TAGS:
        if needle in lowered and label not in found:
            found.append(label)
        if len(found) == 3:
            break
    return found