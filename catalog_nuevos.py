"""Qué cuenta como «tema nuevo» en la UI (por fecha de creación en Suno)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

NUEVOS_RECENT_DAYS = 15


def parse_creado_iso(creado: str) -> datetime | None:
    raw = (creado or "").strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        parsed = datetime.fromisoformat(raw)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None


def es_tema_reciente(creado: str, *, dias: int = NUEVOS_RECENT_DAYS) -> bool:
    when = parse_creado_iso(creado)
    if when is None:
        return False
    now = datetime.now(timezone.utc)
    if when > now + timedelta(minutes=5):
        return False
    return now - when <= timedelta(days=dias)