"""Comprobar que Supabase responde y expone las tablas del esquema inicial."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv_simple() -> None:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def main() -> int:
    load_dotenv_simple()
    url = (os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
    key = (
        os.environ.get("SUPABASE_PUBLISHABLE_KEY")
        or os.environ.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
        or os.environ.get("SUPABASE_ANON_KEY")
        or ""
    )
    if not url or not key:
        print(
            '{"ok": false, "error": "Faltan SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY en .env"}',
            file=sys.stderr,
        )
        return 1

    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    tables = ("tracks", "sync_meta", "karaoke_timings")
    for table in tables:
        response = httpx.get(
            f"{url}/rest/v1/{table}",
            params={"select": "count", "limit": 1},
            headers={**headers, "Prefer": "count=exact"},
            timeout=30.0,
        )
        if response.status_code not in {200, 206}:
            print(
                f'{{"ok": false, "table": "{table}", "status": {response.status_code}}}',
                file=sys.stderr,
            )
            return 1

    print('{"ok": true, "tables": ["tracks", "sync_meta", "karaoke_timings"]}')
    return 0


if __name__ == "__main__":
    sys.exit(main())