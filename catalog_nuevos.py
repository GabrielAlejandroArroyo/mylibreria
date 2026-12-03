"""Qué cuenta como «tema nuevo» en la UI (por fecha de creación en Suno)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

NUEVOS_RECENT_DAYS = 15
PREFERENCIAS_PATH = Path(__file__).resolve().parent / "preferencias.json"


def _clamp_dias(value: int) -> int:
    return max(1, min(365, value))


def dias_nuevos() -> int:
    """Ventana en días: env NUEVOS_DIAS, luego preferencias.json, si no el default."""
    raw_env = (os.environ.get("NUEVOS_DIAS") or "").strip()
    if raw_env.isdigit():
        return _clamp_dias(int(raw_env))
    if PREFERENCIAS_PATH.is_file():
        try:
            data = json.loads(PREFERENCIAS_PATH.read_text(encoding="utf-8"))
            n = int(data.get("nuevos_dias", 0))
            if n > 0:
                return _clamp_dias(n)
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            pass
    return NUEVOS_RECENT_DAYS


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