"""Production static build for Vercel (no FastAPI server)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    steps = [
        [sys.executable, str(ROOT / "scripts" / "generar_config_publica.py")],
        [sys.executable, str(ROOT / "generar_sitio.py")],
    ]
    for cmd in steps:
        result = subprocess.run(cmd, cwd=ROOT)
        if result.returncode != 0:
            return result.returncode
    docs_index = ROOT / "docs" / "index.html"
    if not docs_index.is_file():
        print('{"ok": false, "error": "docs/index.html missing after build"}', file=sys.stderr)
        return 1
    print('{"ok": true, "output": "docs"}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())