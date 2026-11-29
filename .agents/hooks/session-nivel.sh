#!/usr/bin/env bash
# Antigravity SessionStart → inject SWF level context.
set -u
SCRIPT=".agents/swf-scripts/nivel.sh"
[ -f "$SCRIPT" ] || SCRIPT="${SWF_ROOT}/scripts/nivel.sh"
msg=""
if [ -f "$SCRIPT" ]; then
  msg="$(bash "$SCRIPT" 2>/dev/null | tr -d '\r' | head -c 800 | sed 's/"/\\"/g')"
fi
[ -z "$msg" ] && msg="SWF: nivel del usuario = aprendiz (sin archivo de nivel)."
printf '{"injectSteps":[{"systemMessage":{"systemMessage":"%s"}}]}\n' "$msg"
exit 0
