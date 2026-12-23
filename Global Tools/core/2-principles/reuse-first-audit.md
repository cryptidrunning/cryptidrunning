# Core Principle — Reuse-First & $0 Free-Tier Audit

> **Goal:** Never reinvent solved problems and default to $0 free/open tools unless the user explicitly approves a paid tier. Applies to **any** project (software, data, research, hardware, writing, or business ops).

## Checklist Before Building Anything New
1. **Check local & global assets first:** Read `[Project]/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md` (plus any active Domain Packs).
2. **Search existing open/free solutions:** Look for actively maintained open-source tools, public datasets, templates, or standards before building from scratch.
3. **Check installed plugins & MCP tools:** Audit already-connected tools/plugins in the current agent session before improvising a custom workaround.
4. **Enforce $0 Free-Tier Default:** If a proposed service, API, or tool requires a paid subscription, reject it by default and propose a $0 alternative (or flag the trade-off explicitly for user approval).
5. **Report transparently:** State what existing solution was reused (or why a lean custom implementation beat adding a heavy dependency).
