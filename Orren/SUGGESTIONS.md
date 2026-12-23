# Orren — Proactive Suggestions & Trajectory Log

> Maintained using `Global Tools/core/0-strategy/proactive-advisor.md`. Active proposals are capped at 3.

Last reviewed: 2026-12-22

## 1. Active Proposals (Max 3, Ranked)

| # | Proposal | Lens | Impact | Effort | Cost | Why Now | Proof of Done |
| :- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Opt-In Full Google OAuth Read-Only Calendar Connect** | User Friction & OSS | Med | L | $0 | Founder prefers full Google OAuth read-only connect over pasting `.ics` URLs, parked behind the Beta login sequence. | OAuth connect/disconnect in Account & Setup injects 7-day busy windows into `adaptive_reschedule` / `/api/coach` with zero calendar writes. |
| 2 | **1-Click "Try Sample Runner Data" Sandbox Mode** | User Friction & Activation | Med | S | $0 | New signed-in visitors still see empty `In Focus` / Debrief cards until they fetch a Garmin Personal API Key or enter SSO credentials. A synthetic 14-day run/sleep/HRV sample toggle lets Alpha friends test Orren in `<10s` before linking Garmin. | Signed-in visitor activates Sample Mode, Debrief Card + `/api/coach` respond with sample physiology in `<10s`, and saving real Garmin credentials exits Sample Mode cleanly. |

## 2. Founder Questions (Input Needed to Shape Next Cycle)
1. **Auth0 vs. Frictionless Link:** Should Alpha testers be *required* to sign in with Auth0 Universal Login (`#1`), or keep anonymous cookie mode as fallback with optional Auth0 sign-in to sync across devices?
2. **Google Calendar Integration Path:** Is pasting a read-only Google Calendar Secret `.ics` URL in Account & Setup acceptable for Alpha (`#2`), or do you want full Google OAuth read-only calendar connect?
3. **First-Impression Priority:** Between `#2` (`.ics` schedule-aware rescheduling) and `#3` (1-click Sample Mode for curious friends), which removes the bigger blocker for the friends you're inviting this week?

## 3. Skill & Structure Add-Ons
- [x] Added `Global Tools/core/0-strategy/proactive-advisor.md` + `Global Tools/templates/SUGGESTIONS-template.md` + registered in `Global Tools/MASTER-INDEX.md`.
- [x] Added `Global Tools/hooks/session-guard.py` (0-token `PreInvocation` hook), `core/2-principles/session-handoff.md`, and `core/2-principles/hooks-playbook.md` (with **Hook Nudge** detection + `proactive-advisor.md` integration).
- [x] **Hook Nudge:** Built 0-token `PreToolUse` **Secret-Leak Blocker** hook (`Global Tools/hooks/secret-guard.py`) wired into `.agents/hooks.json`, `Global Tools/hooks/hooks.json`, and `install-global.ps1`.
- [x] Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"` to sync `Global Tools` and register the global `session-guard` hook in `~/.gemini/config/hooks.json`.

## 4. Decision Log
| Date | Proposal | Status | Reason / Notes |
| :--- | :--- | :--- | :--- |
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
