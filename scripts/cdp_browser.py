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
from pathlib import Path
from typing import Any

DEFAULT_DEBUG_PORT = 9222
SUNO_URL = "https://suno.com/"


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
    url: str = SUNO_URL,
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


def extract_client_cookie(cookies: list[dict]) -> str:
    for item in cookies:
        name = str(item.get("name") or "")
        if name != "__client":
            continue
        domain = str(item.get("domain") or "")
        if "suno.com" not in domain and "clerk" not in domain:
            continue
        value = str(item.get("value") or "").strip()
        if value:
            return f"__client={value}"
    return ""


def read_client_cookie_from_browser(
    *,
    port: int = DEFAULT_DEBUG_PORT,
    headless: bool,
    timeout: float = 120.0,
) -> str:
    browser = find_browser_executable()
    if not browser:
        raise RuntimeError("No encontré Chrome ni Edge en esta PC")
    proc: subprocess.Popen[Any] | None = None
    if not debug_port_ready(port, timeout=2.0):
        proc = launch_browser(browser, default_profile_dir(), port=port, headless=headless)
        if not debug_port_ready(port, timeout=30.0):
            if proc:
                proc.terminate()
            raise RuntimeError("El navegador no abrió el puerto de depuración")
    client: CdpClient | None = None
    try:
        deadline = time.time() + timeout
        while time.time() < deadline:
            ws_url = fetch_target_ws_url(port)
            try:
                client = CdpClient(ws_url)
                client.call("Page.navigate", {"url": SUNO_URL})
                time.sleep(3.0 if headless else 1.5)
                cookie = extract_client_cookie(client.get_all_cookies())
            except (ConnectionError, OSError, RuntimeError):
                cookie = ""
            finally:
                if client:
                    client.close()
                    client = None
            if cookie:
                return cookie
            if headless:
                time.sleep(1.0)
                continue
            time.sleep(2.0)
        return ""
    finally:
        if client:
            client.close()
        if proc and headless:
            proc.terminate()