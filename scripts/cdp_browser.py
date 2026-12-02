"""Chrome/Edge launch and minimal CDP cookie read (local automation only)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

DEFAULT_DEBUG_PORT = 9222
SUNO_URL = "https://suno.com/"
SUNO_SIGNIN_URL = "https://accounts.suno.com/sign-in?redirect_url=https%3A%2F%2Fsuno.com%2F"


def find_browser_executable() -> Path | None:
    roots = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application",
    ]
    names = [
        ("Google/Chrome/Application/chrome.exe",),
        ("Microsoft/Edge/Application/msedge.exe",),
        ("chrome.exe",),
    ]
    for root in roots:
        if not root:
            continue
        for rel in names:
            candidate = root / Path(*rel)
            if candidate.is_file():
                return candidate
    return None


def default_profile_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / "mylibreria" / "suno-profile"


def debug_port_ready(port: int, timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.25)
    return False


def fetch_target_ws_url(port: int) -> str:
    url = f"http://127.0.0.1:{port}/json/list"
    with urllib.request.urlopen(url, timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    for target in targets:
        if target.get("type") == "page" and target.get("webSocketDebuggerUrl"):
            return str(target["webSocketDebuggerUrl"])
    if targets and targets[0].get("webSocketDebuggerUrl"):
        return str(targets[0]["webSocketDebuggerUrl"])
    raise RuntimeError("No hay pestaña CDP disponible")


def launch_browser(
    executable: Path,
    profile_dir: Path,
    *,
    port: int = DEFAULT_DEBUG_PORT,
    headless: bool,
    url: str = SUNO_SIGNIN_URL,
) -> subprocess.Popen[Any]:
    profile_dir.mkdir(parents=True, exist_ok=True)
    args = [
        str(executable),
        f"--user-data-dir={profile_dir}",
        f"--remote-debugging-port={port}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",
        "--disable-background-networking",
    ]
    if headless:
        args.extend(["--headless=new", "--disable-gpu"])
    args.append(url)
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=creationflags)


class CdpClient:
    def __init__(self, ws_url: str) -> None:
        try:
            import websocket  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError("Instalá websocket-client: pip install websocket-client") from exc
        self._ws = websocket.create_connection(ws_url, timeout=30)
        self._id = 0

    def close(self) -> None:
        try:
            self._ws.close()
        except Exception:
            pass

    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        msg = {"id": self._id, "method": method}
        if params:
            msg["params"] = params
        self._ws.send(json.dumps(msg))
        while True:
            raw = self._ws.recv()
            payload = json.loads(raw)
            if payload.get("id") != self._id:
                continue
            if payload.get("error"):
                raise RuntimeError(f"CDP {method}: {payload['error']}")
            return payload.get("result") or {}

    def get_all_cookies(self) -> list[dict]:
        self.call("Network.enable")
        result = self.call("Network.getAllCookies")
        return list(result.get("cookies") or [])


CLERK_COOKIE_PREFIXES = ("__client", "__session", "__refresh", "clerk_")


def _is_clerk_cookie(name: str) -> bool:
    if name.startswith(CLERK_COOKIE_PREFIXES):
        return True
    return name in {"__client_uat"}


def extract_client_cookie(cookies: list[dict]) -> str:
    client_candidates: list[tuple[int, int, str]] = []
    extra: dict[str, str] = {}
    for item in cookies:
        name = str(item.get("name") or "")
        domain = str(item.get("domain") or "")
        if "suno.com" not in domain and "clerk" not in domain:
            continue
        value = str(item.get("value") or "").strip()
        if not value:
            continue
        if name == "__client":
            priority = 0 if "auth.suno" in domain else 1
            client_candidates.append((priority, -len(value), value))
        elif _is_clerk_cookie(name):
            extra[name] = value
    if not client_candidates:
        return ""
    client_candidates.sort()
    client_value = client_candidates[0][2]
    pairs: list[str] = [f"__client={client_value}"]
    for key in ("__client_uat", "__session", "__refresh"):
        if key in extra:
            pairs.append(f"{key}={extra[key]}")
    for key in sorted(extra):
        if key not in {"__client_uat", "__session", "__refresh"}:
            pairs.append(f"{key}={extra[key]}")
    return "; ".join(pairs)


def _page_url(client: CdpClient) -> str:
    result = client.call(
        "Runtime.evaluate",
        {"expression": "typeof location !== 'undefined' ? location.href : ''", "returnByValue": True},
    )
    value = result.get("result") or {}
    return str(value.get("value") or "")


def _should_open_signin(url: str) -> bool:
    lowered = url.lower()
    if not lowered or lowered.startswith("about:"):
        return True
    if "accounts.suno.com" in lowered or "suno.com" in lowered:
        return False
    if "google.com" in lowered or "gstatic.com" in lowered:
        return False
    return True


def poll_suno_cookie_session(
    *,
    port: int = DEFAULT_DEBUG_PORT,
    headless: bool,
    timeout: float = 120.0,
    validate: Callable[[str], bool] | None = None,
    on_wait: Callable[[], None] | None = None,
) -> str:
    """Una sola ventana: en modo visible no recarga la página mientras hacés login."""
    browser = find_browser_executable()
    if not browser:
        raise RuntimeError("No encontré Chrome ni Edge en esta PC")
    proc: subprocess.Popen[Any] | None = None
    launched_here = False
    if not debug_port_ready(port, timeout=2.0):
        proc = launch_browser(browser, default_profile_dir(), port=port, headless=headless)
        launched_here = True
        if not debug_port_ready(port, timeout=30.0):
            if proc:
                proc.terminate()
            raise RuntimeError("El navegador no abrió el puerto de depuración")
    client: CdpClient | None = None
    try:
        deadline = time.time() + timeout
        opened_signin = False
        while time.time() < deadline:
            if on_wait:
                on_wait()
            ws_url = fetch_target_ws_url(port)
            cookie = ""
            try:
                client = CdpClient(ws_url)
                current = _page_url(client)
                if headless:
                    if not opened_signin:
                        client.call("Page.navigate", {"url": SUNO_URL})
                        opened_signin = True
                        time.sleep(3.0)
                elif _should_open_signin(current):
                    client.call("Page.navigate", {"url": SUNO_SIGNIN_URL})
                    opened_signin = True
                    time.sleep(2.0)
                else:
                    opened_signin = True
                candidate = extract_client_cookie(client.get_all_cookies())
                if candidate and (validate is None or validate(candidate)):
                    return candidate
                cookie = candidate
            except (ConnectionError, OSError, RuntimeError):
                cookie = ""
            finally:
                if client:
                    client.close()
                    client = None
            time.sleep(4.0 if not headless else 1.5)
        return cookie if cookie and (validate is None or validate(cookie)) else ""
    finally:
        if client:
            client.close()
        if proc and headless and launched_here:
            proc.terminate()


def read_client_cookie_from_browser(
    *,
    port: int = DEFAULT_DEBUG_PORT,
    headless: bool,
    timeout: float = 120.0,
) -> str:
    return poll_suno_cookie_session(port=port, headless=headless, timeout=timeout)