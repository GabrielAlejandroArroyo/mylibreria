"""Write web/public-config.js from Vercel/CI env (NEXT_PUBLIC_*)."""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB_OUT = ROOT / "web" / "public-config.js"
DOCS_OUT = ROOT / "docs" / "public-config.js"


def public_env() -> dict[str, str]:
    return {
        "supabaseUrl": (
            os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
            or os.environ.get("SUPABASE_URL")
            or ""
        ).strip(),
        "supabasePublishableKey": (
            os.environ.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
            or os.environ.get("SUPABASE_PUBLISHABLE_KEY")
            or ""
        ).strip(),
    }


def render_js(payload: dict[str, str]) -> str:
    body = json.dumps(payload, ensure_ascii=False)
    return f"window.ML_PUBLIC = Object.freeze({body});\n"


def main() -> None:
    payload = public_env()
    content = render_js(payload)
    WEB_OUT.write_text(content, encoding="utf-8")
    DOCS_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOCS_OUT.write_text(content, encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "has_supabase_url": bool(payload["supabaseUrl"]),
                "has_publishable_key": bool(payload["supabasePublishableKey"]),
            }
        )
    )


if __name__ == "__main__":
    main()