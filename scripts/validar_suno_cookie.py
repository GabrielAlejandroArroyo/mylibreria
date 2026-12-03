"""Comprueba que SUNO_COOKIE (env o .env) abre sesión en Clerk antes de sincronizar."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from suno_cliente import load_env, normalize_cookie, obtener_sesion


def main() -> int:
    raw = (load_env().get("SUNO_COOKIE") or "").strip()
    if not raw:
        print(json.dumps({"ok": False, "error": "Falta SUNO_COOKIE"}, ensure_ascii=False))
        return 1
    normalized = normalize_cookie(raw)
    if not normalized.startswith("__client=") or len(normalized) < 40:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "Formato inválido: copiá el Value de __client en suno.com",
                    "hint": "SUNO_COOKIE=__client=eyJ... en .env, luego push_suno_cookie_to_github.ps1",
                },
                ensure_ascii=False,
            )
        )
        return 1
    try:
        sesion = obtener_sesion()
        info = {"session_id": sesion.session_id, "user_id": sesion.user_id}
        print(
            json.dumps(
                {
                    "ok": True,
                    "session_id": info.get("session_id", "")[:12] + "…",
                    "user_id": info.get("user_id", "")[:12] + "…",
                },
                ensure_ascii=False,
            )
        )
        return 0
    except Exception as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc)},
                ensure_ascii=False,
            )
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())