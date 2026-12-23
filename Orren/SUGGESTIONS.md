# Orren — Proactive Suggestions & Trajectory Log

> Maintained using `Global Tools/core/0-strategy/proactive-advisor.md`. Active proposals are capped at 3.

Last reviewed: 2026-12-22

## 1. Active Proposals (Max 3, Ranked)

| # | Proposal | Lens | Impact | Effort | Cost | Why Now | Proof of Done |
| :- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Interactive Workout Calendar & Multi-Race A/B/C Cycle View in Web UI** | User Activation + Differentiation | High | M | $0 | Garmin Web/SSO persistence and 1-click workout pushing are now live. A minimalist list-type cycle calendar showing A/B/C races, active training blocks, and direct push-to-Garmin buttons turns Orren from a chat window into a full coaching product that justifies future paid tiers. | Web UI displays multiple A/B/C race cycles with block-by-block focus lists and lets users trigger workout preview/push for any planned session. |
| 2 | **Post-Run Automated Readiness & Execution Debrief Card** | User Friction + Core Insight | High | S | $0 | Runners want immediate factual interpretation right after syncing a workout (planned vs. actual pace/HR + sleep/stress/HRV factors) without typing a prompt. Surfacing a compact auto-debrief card above chat on latest activity sync delivers Runna/Coros-grade polish. | Loading Web UI after a new synced run renders a 1-glance execution summary (delta vs. target + recovery context + 1-line next-step call) in <150 words. |
| 3 | **Alpha Tester Invite & Usage Telemetry Dashboard for Monetization Validation** | Product + Reliability | Med-High | S | $0 | `public.feature_signals` is live in Supabase; adding a lightweight owner-only view (`GET /api/admin/signals` UI tab or report script) showing weekly top topics, workout pushes, and active Alpha testers turns real usage into prioritized build decisions before launching paid tiers. | Owner can view 7-day ranked feature asks, active tester count, and workout-push counts with zero PII or raw prompts exposed. |

## 2. Founder Questions (Input Needed to Shape Next Cycle)
1. **Calendar layout priority:** For the A/B/C race list calendar, do you want it directly inside a collapsed drawer on the main landing page or as a dedicated tab next to Account & Setup?
2. **Post-run debrief trigger:** Should the auto-debrief card trigger only on *structured* workouts pushed via Orren, or on *every* synced run?
3. **Monetization signal:** Which feature do you think Alpha friends would actually pay $5–10/mo for first: automated Garmin workout pushing, adaptive A/B/C cycle planning, or deep sleep/HRV recovery debriefs?

## 3. Skill & Structure Add-Ons
- [x] Added `Global Tools/core/0-strategy/proactive-advisor.md` + `Global Tools/templates/SUGGESTIONS-template.md` + registered in `Global Tools/MASTER-INDEX.md`.
- [x] Added `Global Tools/hooks/session-guard.py` (0-token `PreInvocation` hook), `core/2-principles/session-handoff.md`, and `core/2-principles/hooks-playbook.md` (with **Hook Nudge** detection + `proactive-advisor.md` integration).
- [ ] **Hook Nudge:** Want a 0-token `PreToolUse` **Secret-Leak Blocker** hook in `.agents/hooks.json` so API keys/tokens can never be accidentally written into committed files or git commands?
- [x] Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"` to sync `Global Tools` and register the global `session-guard` hook in `~/.gemini/config/hooks.json`.

## 4. Decision Log
| Date | Proposal | Status | Reason / Notes |
| :--- | :--- | :--- | :--- |
| 2026-12-22 | Keepalive + 60s Onboarding Checklist | Accepted | Founder focus: Web UI primary product (future monetization). Shipped `.github/workflows/keepalive.yml` + auto-hiding 3-step onboarding card. |
| 2026-12-22 | Anonymized Feature-Signal Logger | Accepted | Shipped `public.feature_signals` (RLS, zero PII/raw prompts) + `GET /api/feature-signals`. |
| 2026-12-22 | Persisted Encrypted Garmin Web/SSO Tokens | Accepted | Core differentiator: bidirectional workout pushing to Garmin vs. read-only Garmin/Strava MCPs. |
| 2026-12-22 | MCP Code Mode (`search_garmin_tools` + `execute_garmin_batch`) | Accepted | Shipped in commit `73d1f0c`, verified live on Render (`mcp_code_mode: true`). |
| 2026-12-20 | Multi-user production MCP (Auth0-gated `/authorize` + Supabase OAuth KV) | Accepted | Shipped in commit `7034038`, verified live on Render. |
