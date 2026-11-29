"""Validate sync_estado.json after a successful Suno sync (CI or local)."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "sync_estado.json"


def validate_sync_state(payload: dict) -> tuple[bool, str]:
    if not isinstance(payload, dict):
        return False, "sync_estado debe ser un objeto JSON"
    ultima = payload.get("ultima_sync")
    if not ultima or not isinstance(ultima, str):
        return False, "Falta ultima_sync"
    try:
        normalized = ultima.replace("Z", "+00:00")
        datetime.fromisoformat(normalized)
    except ValueError:
        return False, "ultima_sync no es ISO válido"
    conocidos = payload.get("conocidos")
    if conocidos is not None and not isinstance(conocidos, list):
        return False, "conocidos debe ser array"
    nuevos = payload.get("nuevos")
    if nuevos is not None and not isinstance(nuevos, list):
        return False, "nuevos debe ser array"
    return True, "ok"


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    if not path.is_file():
        print(json.dumps({"ok": False, "error": f"No existe {path}"}))
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    ok, message = validate_sync_state(payload)
    print(json.dumps({"ok": ok, "message": message, "ultima_sync": payload.get("ultima_sync")}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())