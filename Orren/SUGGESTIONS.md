# Orren — Proactive Suggestions & Trajectory Log

> Maintained using `Global Tools/core/0-strategy/proactive-advisor.md`. Active proposals are capped at 3.

Last reviewed: 2026-12-23

## 1. Active Proposals (Max 3, Ranked)

| # | Proposal | Lens | Impact | Effort | Cost | Why Now | Proof of Done |
| :- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Opt-In Full Google OAuth Read-Only Calendar Connect** | User Friction & OSS | Med | L | $0 | Founder explicitly prefers full Google OAuth read-only connect over `.ics` URL paste; Auth0 login and `/planner` are live, so 7-day busy windows can feed straight into `adaptive_reschedule`, `/planner`, and `/api/coach`. | Opt-in OAuth connect/disconnect in Account & Setup injects 7-day busy windows into `adaptive_reschedule` / `/api/coach` with zero calendar writes and `pytest` token-isolation coverage. |
| 2 | **Global Tools v2 Phase 2 (`PostToolUse` Auto-Lint Hook, `SessionStart` Loader & AI Eval Gate)** | Process & Reliability | Med | M | $0 | Phase 1 (`proof-guard.py` + `verify-all.ps1`) gates `git push`, but `hooks-playbook.md` still has two unbuilt 0-token hooks (`PostToolUse` fast lint nudge and `SessionStart` `BRAIN.md` reminder) and `eval_orren.py` is not yet wired into `verify-all.ps1`. | 0-token `PostToolUse` + `SessionStart` hooks added to `Global Tools/hooks/` with unit tests, `eval_orren.py` wired into `verify-all.ps1`, and `doctor.ps1` + `install-global.ps1` pass cleanly. |
| 3 | **Live Render Smoke Mode in `verify-live.ps1`** | Architecture, Cost & Reliability | Med | S | $0 | `verify-all.ps1` smoke-tests localhost SQLite only, while Render Free (`cryptidrunning.onrender.com`) runs Auth0 + Supabase Postgres + cold starts; adding a live-URL check for `/api/health`, OAuth metadata, and `/` + `/planner` HTML/JS integrity catches production regressions in one command post-push. | `Orren/toolbox/verify-live.ps1 -PublicUrl https://cryptidrunning.onrender.com` verifies live health, OAuth metadata, and `/` + `/planner` HTTP 200 + zero inline-JS syntax errors in `<15s` with `PASS`/`FAIL` output. |

## 2. Founder Questions (Input Needed to Shape Next Cycle)
1. **Next Cycle Priority:** Which track do you want to tackle next — **#1 Opt-In Google OAuth Read-Only Calendar** (user-facing coaching feature), **#2 Global Tools v2 Phase 2** (0-token `PostToolUse`/`SessionStart` hooks + AI eval gate), or **#3 Live Render Smoke Mode**?
2. **Google Calendar Scope:** If we build `#1`, should 7-day busy windows feed only into Orren's coach/rescheduler replies first, or also appear as read-only busy chips inside `/planner`'s weekly schedule?
3. **Alpha Tester Signal:** Have any Alpha friends tried live `1-click Sample Mode` or `/planner` yet, or should we prioritize a UX polish pass from first tester impressions before adding new features?

## 3. Skill & Structure Add-Ons
- [x] Added `Global Tools/core/0-strategy/proactive-advisor.md` + `Global Tools/templates/SUGGESTIONS-template.md` + registered in `Global Tools/MASTER-INDEX.md`.
- [x] Added `Global Tools/hooks/session-guard.py` (0-token `PreInvocation` hook), `core/2-principles/session-handoff.md`, and `core/2-principles/hooks-playbook.md` (with **Hook Nudge** detection + `proactive-advisor.md` integration).
- [x] **Hook Nudge:** Built 0-token `PreToolUse` **Secret-Leak Blocker** hook (`Global Tools/hooks/secret-guard.py`) wired into `.agents/hooks.json`, `Global Tools/hooks/hooks.json`, and `install-global.ps1`.
- [x] Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"` to sync `Global Tools` and register the global `session-guard` hook in `~/.gemini/config/hooks.json`.
- [x] Shipped Global Tools v2 Phase 1 (`proof-guard.py`, `verify-all.ps1`, `ast_lint.py`, and `Orren/FEATURE-MAP.md` in commit `12a885a`).
- [ ] **Hook Nudge:** Add a 0-token `PostToolUse` fast lint hook (`edit_file|write_file` → `Orren/toolbox/ast_lint.py`) in `hooks.json` so syntax, `jwt_loader`/`jwt_saver`, and inline-JS regex bugs are caught right after every edit (pending approval in Phase 2).

## 4. Decision Log
| Date | Proposal | Status | Reason / Notes |
| :--- | :--- | :--- | :--- |
| 2026-12-23 | 1-Click "Try Sample Runner Data" Sandbox Mode | Accepted | Shipped in commit `0896406` (`POST /api/sample-mode`, `sample_data.py`, `test_sample_mode.py`). |
| 2026-12-23 | 6-Window Planning Dashboard (`/planner`) | Accepted | Shipped in commit `0896406` (`planner_ui.py`, `planning_dashboard.py`), polished with raw-string regex fix and `390x844` mobile layout in `12a885a`. |
| 2026-12-23 | Global Tools v2 Phase 1 (Proof Gate + AST/JS/Smoke Lint + Feature Map) | Accepted | Shipped in commit `12a885a` (`proof-guard.py`, `verify-all.ps1`, `ast_lint.py`, `Orren/FEATURE-MAP.md`, stateful `session-handoff.md`). |
| 2026-12-22 | Beta Auth0 Universal Login + 1-Click Google Login Sequence | Accepted | Shipped Beta auth gate (`401` on unauthenticated `/api/*`), direct `connection=google-oauth2` button, anti-spoofing (`X-User-Id` blocked when Auth0+Alpha active), `orren_uid` → Auth0 migration on `/callback`, and Copy ID button on `/profile`. |
| 2026-12-22 | Google Calendar `.ics` Secret URL Shortcut | Rejected | Founder prefers full Google OAuth read-only connect instead of `.ics` URL paste; parked behind login sequence. |
| 2026-12-22 | PreToolUse Secret-Leak Blocker Hook | Accepted | Shipped `Global Tools/hooks/secret-guard.py` (0-token `PreToolUse`, pure stdlib, fail-open, redacted deny reasons) + unit tests + global installer wiring. |
| 2026-12-22 | Interactive Workout Calendar & Multi-Race A/B/C Cycle View | Accepted | Shipped A/B/C cycle pills, countdowns, delete/add-session routes, and inline Preview/Push-to-Garmin buttons inside the collapsed `Race Cycles & Workout Calendar (A/B/C)` card. |
| 2026-12-22 | Post-Run Automated Readiness & Execution Debrief Card | Accepted | Shipped `build_post_run_debrief`, `GET /api/debrief/latest`, and compact `<150`-word debrief card above chat with GREEN/YELLOW readiness badge and recovery context. |
| 2026-12-22 | Alpha Tester Telemetry Dashboard (`GET /api/admin/signals`) | Accepted | Shipped owner-gated telemetry endpoint (`ADMIN_TOKEN` / `ADMIN_USER_IDS`) + Account & Setup panel showing 7-day active testers, workout pushes, and ranked zero-PII topics. |
| 2026-12-22 | Keepalive + 60s Onboarding Checklist | Accepted | Founder focus: Web UI primary product (future monetization). Shipped `.github/workflows/keepalive.yml` + auto-hiding 3-step onboarding card. |
| 2026-12-22 | Anonymized Feature-Signal Logger | Accepted | Shipped `public.feature_signals` (RLS, zero PII/raw prompts) + `GET /api/feature-signals`. |
| 2026-12-22 | Persisted Encrypted Garmin Web/SSO Tokens | Accepted | Core differentiator: bidirectional workout pushing to Garmin vs. read-only Garmin/Strava MCPs. |
| 2026-12-22 | MCP Code Mode (`search_garmin_tools` + `execute_garmin_batch`) | Accepted | Shipped in commit `73d1f0c`, verified live on Render (`mcp_code_mode: true`). |
| 2026-12-20 | Multi-user production MCP (Auth0-gated `/authorize` + Supabase OAuth KV) | Accepted | Shipped in commit `7034038`, verified live on Render. |
