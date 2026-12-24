# Cryptid Running's Coach: Orren — Project Entry Point (`AGENTS.md`)

## Mission & Guardrails
- **Product:** Cryptid Running's Coach: Orren (*"Everyone can be their own legend."*) — minimalist, science-based, $0-hosted Garmin Connect ↔ Gemini running coach & MCP server (`src/garmin_gemini_mcp/`, `supabase/migrations/`).
- **Philosophy:** KISS and *"a place for everything and everything in its place."* Concise (~100–150w), factual, deeper physiological insights (runs + sleep/stress/HRV); flavor (Valtay worm logo, Death Clock, 0–11 Tone Dial) never dilutes rigor.
- **Stack & Cost ($0 Only):** Auth0 Free (`--auth-mode auth0`) + Render Free + Supabase Free + `DAILY_CHAT_LIMIT=0` (Alpha). Reject paid services unless explicitly approved.
- **Active Domain Skill:** `web-app` (KISS mobile-first UI + $0 multi-user Alpha security hygiene).
- **UI & Scope Invariants:** Landing page (`/`) = 1-line Debrief strip + Chat (3 core chips + `+ Skills` popover) + In Focus + 3 exclusive `<details name="orren-tools">` cards + Account & Setup modal. Google Calendar connect is out of scope.
- **Privacy:** Never commit or log secrets, `.env` values, passwords, tokens, or raw user health payloads.
- **Live State & Horizon:** See `Orren/STATE.md` (auto-injected at `SessionStart` by Global Tools v3).

## Commands
- **Verify (Inner-Loop Gate + Proof Receipt):** `powershell -ExecutionPolicy Bypass -File ".\Orren\toolbox\verify-all.ps1"`
- **Unit Tests (Quiet, `tmp_path` Isolated):** `.\.venv\Scripts\python.exe -m pytest -q -W ignore::DeprecationWarning`
- **Live Route & Tool Map (Generated):** `.\.venv\Scripts\python.exe Orren\toolbox\ast_lint.py --routes`
- **Live Health/Coach Probe:** `powershell -ExecutionPolicy Bypass -File ".\Orren\toolbox\verify-live.ps1"`
- **Local Server:** `.\.venv\Scripts\python.exe -c "from garmin_gemini_mcp.cli import main_cloud; main_cloud()"`

## Active Lessons (Max 8 — Non-Automatable Gotchas)
- Windows App Control blocks `.venv\Scripts\garmin-cloud.exe` — always launch via `.venv\Scripts\python.exe -c ...`.
- Keep `cloudflared` alive across edits; only restart Python on port `8081` so the `trycloudflare.com` URL doesn't reset.
- Keep `stateless_http=True`, `validate_token_resource=False` (local OAuth), and `middleware=list(mcp_app.user_middleware)` in `cloud_app.py` for Gemini MCP.
- Use `gemini-3.5-flash-lite` as verified fast fallback and live-test `/api/coach` (`gemini-4-hydrogen` hung >60s; `gemini-2.5-flash` 404s).
- Isolate all `web_app` tests with `tmp_path` SQLite URLs so `pytest` never touches `data/users.db`.
- Keep `PLANNER_HTML = r"""..."""` raw string literal in `planner_ui.py` so inline JS regexes pass `node --check`.
- Before adding major features to `web_app.py` (4,450 LOC) or `planner_ui.py` (2,346 LOC), extract focused modules/templates first.
