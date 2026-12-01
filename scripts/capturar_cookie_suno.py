"""Captura __client desde Chrome/Edge (perfil dedicado) y guarda .env / GitHub secret."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "scripts"))
from cdp_browser import read_client_cookie_from_browser  # noqa: E402
from suno_cliente import SunoSesion, load_env, normalize_cookie, save_cookie  # noqa: E402

REPO = "GabrielAlejandroArroyo/mylibreria"


def is_ci() -> bool:
    return os.environ.get("CI", "").lower() in {"1", "true", "yes"} or bool(os.environ.get("GITHUB_ACTIONS"))


def cookie_is_valid(raw: str) -> bool:
    normalized = normalize_cookie(raw)
    if not normalized.startswith("__client=") or len(normalized) < 40:
        return False
    try:
        SunoSesion(normalized).conectar()
        return True
    except Exception:
        return False


def push_github_secret(normalized: str) -> None:
    subprocess.run(
        ["gh", "secret", "set", "SUNO_COOKIE", "--repo", REPO],
        input=normalized.encode("utf-8"),
        check=True,
    )


def capture_and_save(
    *,
    headless: bool,
    timeout: float,
    subir_github: bool,
) -> dict:
    if is_ci():
        return {"ok": False, "error": "captura automática deshabilitada en CI"}

    existing = load_env().get("SUNO_COOKIE", "")
    if existing and cookie_is_valid(existing):
        normalized = normalize_cookie(existing)
        payload = {"ok": True, "source": "env", "renewed": False}
        if subir_github:
            push_github_secret(normalized)
            payload["github"] = True
        return payload

    cookie = read_client_cookie_from_browser(headless=headless, timeout=timeout)
    if not cookie and headless:
        cookie = read_client_cookie_from_browser(headless=False, timeout=max(timeout, 300.0))

    if not cookie:
        return {
            "ok": False,
            "error": "No se obtuvo __client. Iniciá sesión en la ventana de suno.com (Gmail) y repetí.",
        }

    normalized = normalize_cookie(cookie)
    if not cookie_is_valid(normalized):
        return {"ok": False, "error": "La cookie capturada no abre sesión en Clerk. Reintentá con login en suno.com."}

    save_cookie(normalized)
    payload = {"ok": True, "source": "browser", "renewed": True}
    if subir_github:
        push_github_secret(normalized)
        payload["github"] = True
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Captura cookie Suno vía Chrome/Edge")
    parser.add_argument("--headless", action="store_true", help="Intentar primero sin ventana visible")
    parser.add_argument("--subir-github", action="store_true", help="Subir SUNO_COOKIE a GitHub Actions")
    parser.add_argument("--timeout", type=float, default=120.0, help="Segundos máximos de espera")
    args = parser.parse_args()

    try:
        result = capture_and_save(
            headless=args.headless,
            timeout=args.timeout,
            subir_github=args.subir_github,
        )
    except Exception as exc:
        result = {"ok": False, "error": str(exc)}

    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())