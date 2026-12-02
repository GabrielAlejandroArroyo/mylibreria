"""Unit tests for Suno cookie capture helpers (no browser in CI)."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def _load_cdp():
    spec = importlib.util.spec_from_file_location("cdp_browser", SCRIPTS / "cdp_browser.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _load_capturar():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("capturar_cookie_suno", SCRIPTS / "capturar_cookie_suno.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_extract_client_cookie_filters_domain():
    cdp = _load_cdp()
    cookies = [
        {"name": "__client", "domain": "evil.com", "value": "x"},
        {"name": "__client", "domain": ".suno.com", "value": "eyJtest"},
        {"name": "other", "domain": ".suno.com", "value": "nope"},
    ]
    assert cdp.extract_client_cookie(cookies) == "__client=eyJtest"


def test_extract_client_cookie_auth_suno():
    cdp = _load_cdp()
    cookies = [{"name": "__client", "domain": "auth.suno.com", "value": "tok"}]
    assert cdp.extract_client_cookie(cookies) == "__client=tok"


def test_should_open_signin_respects_google_oauth():
    cdp = _load_cdp()
    assert cdp._should_open_signin("https://accounts.google.com/o/oauth2/...") is False
    assert cdp._should_open_signin("about:blank") is True
    assert cdp._should_open_signin("https://suno.com/create") is False


def test_extract_client_cookie_prefers_auth_and_joins_session():
    cdp = _load_cdp()
    cookies = [
        {"name": "__client", "domain": ".suno.com", "value": "short"},
        {"name": "__client", "domain": "auth.suno.com", "value": "eyJlonger"},
        {"name": "__session", "domain": ".suno.com", "value": "sess"},
    ]
    assert cdp.extract_client_cookie(cookies) == "__client=eyJlonger; __session=sess"


def test_capture_disabled_in_ci(monkeypatch):
    capturar = _load_capturar()
    monkeypatch.setenv("CI", "true")
    result = capturar.capture_and_save(headless=True, timeout=1.0, subir_github=False)
    assert result["ok"] is False
    assert "CI" in result.get("error", "")


def test_auto_cookie_default_off_in_github_actions(monkeypatch):
    import sincronizar as sync_mod

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert sync_mod._auto_cookie_default() is False
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("CI", raising=False)
    assert sync_mod._auto_cookie_default() in (True, False)