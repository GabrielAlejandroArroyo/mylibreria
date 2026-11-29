from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.generar_config_publica import public_env, render_js


def test_render_js_includes_public_env() -> None:
    js = render_js({"supabaseUrl": "https://x.supabase.co", "supabasePublishableKey": "key"})
    assert "window.ML_PUBLIC" in js
    assert "x.supabase.co" in js


def test_public_env_reads_next_public(monkeypatch) -> None:
    monkeypatch.setenv("NEXT_PUBLIC_SUPABASE_URL", "https://a.supabase.co")
    monkeypatch.setenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", "pub")
    env = public_env()
    assert env["supabaseUrl"] == "https://a.supabase.co"
    assert env["supabasePublishableKey"] == "pub"


def test_preparar_build_vercel_produces_docs() -> None:
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "preparar_build_vercel.py")],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (root / "docs" / "index.html").is_file()
    assert (root / "docs" / "temas.json").is_file()
    assert (root / "docs" / "public-config.js").is_file()
    src = (root / "generar_sitio.py").read_text(encoding="utf-8")
    assert "servidor" not in src
    assert "fastapi" not in src.lower()