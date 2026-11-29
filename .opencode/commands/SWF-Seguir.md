---
description: "Retomar donde quedaste — leo GitHub y lo que quedó a medio hacer, y sigo por el paso que corresponde"
---

# SWF:Seguir

When the user invokes `SWF:Seguir` or `/SWF-Seguir`, follow these instructions exactly.

Load `${SWF_ROOT}/skills/orchestrator/SKILL.md` and follow its **Resume** section,
starting with Step 0 (context).

- Filter from the user, if any: $ARGUMENTS
- Greet with context in one sentence and ask one question before running anything.

- **OpenCode:** Also follow `${SWF_ROOT}/skills/orchestrator/references/opencode-runtime.md`. Never call tool `search`; use `grep` and `glob` for the codebase. On `subagent`, omit `sessionID` when launching a new phase (never `""`).
