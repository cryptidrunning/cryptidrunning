# Orren — Proactive Suggestions & Trajectory Log

> Maintained using `Global Tools/core/0-strategy/proactive-advisor.md`. Active proposals are capped at 3.

Last reviewed: 2026-12-22

## 1. Active Proposals (Max 3, Ranked)

*(All 3 proposals from 2026-12-22 have been shipped! Ready for next trajectory review.)*

## 2. Founder Questions (Input Needed to Shape Next Cycle)
1. **Calendar layout priority:** For the A/B/C race list calendar, do you want it directly inside a collapsed drawer on the main landing page or as a dedicated tab next to Account & Setup?
2. **Post-run debrief trigger:** Should the auto-debrief card trigger only on *structured* workouts pushed via Orren, or on *every* synced run?
3. **Monetization signal:** Which feature do you think Alpha friends would actually pay $5–10/mo for first: automated Garmin workout pushing, adaptive A/B/C cycle planning, or deep sleep/HRV recovery debriefs?

## 3. Skill & Structure Add-Ons
- [x] Added `Global Tools/core/0-strategy/proactive-advisor.md` + `Global Tools/templates/SUGGESTIONS-template.md` + registered in `Global Tools/MASTER-INDEX.md`.
- [x] Added `Global Tools/hooks/session-guard.py` (0-token `PreInvocation` hook), `core/2-principles/session-handoff.md`, and `core/2-principles/hooks-playbook.md` (with **Hook Nudge** detection + `proactive-advisor.md` integration).
- [x] **Hook Nudge:** Built 0-token `PreToolUse` **Secret-Leak Blocker** hook (`Global Tools/hooks/secret-guard.py`) wired into `.agents/hooks.json`, `Global Tools/hooks/hooks.json`, and `install-global.ps1`.
- [x] Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"` to sync `Global Tools` and register the global `session-guard` hook in `~/.gemini/config/hooks.json`.

## 4. Decision Log
| Date | Proposal | Status | Reason / Notes |
| :--- | :--- | :--- | :--- |
| 2026-12-22 | PreToolUse Secret-Leak Blocker Hook | Accepted | Shipped `Global Tools/hooks/secret-guard.py` (0-token `PreToolUse`, pure stdlib, fail-open, redacted deny reasons) + unit tests + global installer wiring. |
| 2026-12-22 | Interactive Workout Calendar & Multi-Race A/B/C Cycle View | Accepted | Shipped A/B/C cycle pills, countdowns, delete/add-session routes, and inline Preview/Push-to-Garmin buttons inside the collapsed `Race Cycles & Workout Calendar (A/B/C)` card. |
| 2026-12-22 | Post-Run Automated Readiness & Execution Debrief Card | Accepted | Shipped `build_post_run_debrief`, `GET /api/debrief/latest`, and compact `<150`-word debrief card above chat with GREEN/YELLOW readiness badge and recovery context. |
| 2026-12-22 | Alpha Tester Telemetry Dashboard (`GET /api/admin/signals`) | Accepted | Shipped owner-gated telemetry endpoint (`ADMIN_TOKEN` / `ADMIN_USER_IDS`) + Account & Setup panel showing 7-day active testers, workout pushes, and ranked zero-PII topics. |
| 2026-12-22 | Keepalive + 60s Onboarding Checklist | Accepted | Founder focus: Web UI primary product (future monetization). Shipped `.github/workflows/keepalive.yml` + auto-hiding 3-step onboarding card. |
| 2026-12-22 | Anonymized Feature-Signal Logger | Accepted | Shipped `public.feature_signals` (RLS, zero PII/raw prompts) + `GET /api/feature-signals`. |
| 2026-12-22 | Persisted Encrypted Garmin Web/SSO Tokens | Accepted | Core differentiator: bidirectional workout pushing to Garmin vs. read-only Garmin/Strava MCPs. |
| 2026-12-22 | MCP Code Mode (`search_garmin_tools` + `execute_garmin_batch`) | Accepted | Shipped in commit `73d1f0c`, verified live on Render (`mcp_code_mode: true`). |
| 2026-12-20 | Multi-user production MCP (Auth0-gated `/authorize` + Supabase OAuth KV) | Accepted | Shipped in commit `7034038`, verified live on Render. |
