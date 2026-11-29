#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT/scripts/nivel.sh"
msg=""
[ -f "$SCRIPT" ] && msg="$(bash "$SCRIPT" 2>/dev/null | tr -d '\r' | head -c 800 | sed 's/"/\\"/g')"
[ -z "$msg" ] && msg="SWF: nivel del usuario = aprendiz (sin archivo de nivel)."
printf '{"injectSteps":[{"systemMessage":{"systemMessage":"%s"}}]}\n' "$msg"
exit 0
