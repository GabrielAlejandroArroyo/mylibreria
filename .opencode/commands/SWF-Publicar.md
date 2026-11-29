---
description: "Publicar tu app en internet, siempre desde la versión principal — la primera vez te guío, después se publica sola"
---

# SWF:Publicar

When the user invokes `SWF:Publicar` or `/SWF-Publicar`, follow these instructions exactly.

Load `${SWF_ROOT}/skills/orchestrator/SKILL.md` and follow its **Publish** section,
starting with Step 0 (context).

- Extra detail from the user, if any: $ARGUMENTS
- Never deploy from a branch other than the default one, and never with uncommitted work.

- **OpenCode:** Also follow `${SWF_ROOT}/skills/orchestrator/references/opencode-runtime.md`. Never call tool `search`; use `grep` and `glob` for the codebase. On `subagent`, omit `sessionID` when launching a new phase (never `""`).
