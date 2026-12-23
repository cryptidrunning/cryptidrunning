# Orren — Proactive Suggestions & Trajectory Log

> Maintained using `Global Tools/skills/0-strategy/proactive-advisor.md`. Active proposals are capped at 3.

Last reviewed: 2026-12-22

## 1. Active Proposals (Max 3, Ranked)

| # | Proposal | Lens | Impact | Effort | Cost | Why Now | Proof of Done |
| :- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Zero-Cold-Start Keepalive + 60-Second Onboarding Checklist** | Reliability + User Friction | High | S | $0 | Render Free sleeps after 15 min (~40s cold start), which can time out Gemini's first `/mcp` call and look broken to Alpha friends. A free Cloudflare Worker cron (or GitHub Actions ping) hitting `/api/health` every 14 min + a clean 3-step empty-state checklist (Sign In → Paste Garmin Key → First Chat) removes both hurdles. | Cold-start latency <2s during waking hours; new visitor sees clear 3-step onboarding card until Garmin key is saved. |
| 2 | **Anonymized User Question & Feature-Signal Logger** | Product + Trajectory | High | S | $0 | `Orren/PLAYBOOK.md` and `weekly-features-template.md` rely on real user questions to drive the roadmap, and Supabase is now live—wiring an anonymized topic-only logger (`public.feature_signals`, zero PII/health data) lets us score recurring asks and auto-draft your weekly top-features checklist. | Chat logs anonymized topic tags to Supabase (with opt-out toggle) and `/api/admin/signals` or CLI script outputs the weekly ranked feature checklist. |
| 3 | **Persisted Encrypted Garmin Web/SSO Tokens in Supabase** | Product Capability | Med-High | M | $0 | `get_training_readiness`, `get_training_status`, `get_calendar_month`, and `create_workout` require Garmin Web/SSO; `UserCredentials.garmin_sso_tokens_json` already exists in `user_store.py` but isn't populated on Web/SSO login yet. Persisting encrypted session tokens (never passwords) unlocks bidirectional workout pushing + Readiness/Calendar across restarts in both Web UI and Gemini MCP. | After Web/SSO + MFA login, tokens persist encrypted in Supabase and `get_calendar_month` / `create_workout(dry_run=False)` succeed after a container restart. |

## 2. Founder Questions (Input Needed to Shape Next Cycle)
1. **Alpha testers & launch timing:** Who are the first 2–3 friends testing Orren, and will they mostly use the **Web UI** (`cryptidrunning.onrender.com`) or **Gemini Connected Apps (`/mcp`)**? *(Decides whether we prioritize Web UI onboarding polish vs. Gemini MCP + Web/SSO workout pushing first.)*
2. **Keepalive hours:** If we add a $0 Cloudflare Worker cron ping so Render never cold-starts during the day, what waking window should it keep warm (e.g., 5:00 AM–11:00 PM EST)? *(Render Free gives 750 free hours/month, which covers 24/7 for one service anyway!)*
3. **Workout pushing priority:** How important is pushing structured workouts to Garmin Calendar for your Alpha friends right now vs. read-only analysis + coaching chat?

## 3. Skill & Structure Add-Ons
- [x] Added `Global Tools/skills/10-proactive-advisor.md` + `Global Tools/templates/SUGGESTIONS-template.md` + registered in `Global Tools/MASTER-INDEX.md`.
- [ ] Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"` next time you're at your PC so Skill 10 is synced to `C:\Users\Chris\Documents\Global Tools`.

## 4. Decision Log
| Date | Proposal | Status | Reason / Notes |
| :--- | :--- | :--- | :--- |
| 2026-12-22 | Keepalive + 60s Onboarding Checklist | Accepted | Founder focus: Web UI primary product (future monetization). Shipped `.github/workflows/keepalive.yml` + auto-hiding 3-step onboarding card. |
| 2026-12-22 | Anonymized Feature-Signal Logger | Accepted | Shipped `public.feature_signals` (RLS, zero PII/raw prompts) + `GET /api/feature-signals`. |
| 2026-12-22 | Persisted Encrypted Garmin Web/SSO Tokens | Accepted | Core differentiator: bidirectional workout pushing to Garmin vs. read-only Garmin/Strava MCPs. |
| 2026-12-22 | MCP Code Mode (`search_garmin_tools` + `execute_garmin_batch`) | Accepted | Shipped in commit `73d1f0c`, verified live on Render (`mcp_code_mode: true`). |
| 2026-12-20 | Multi-user production MCP (Auth0-gated `/authorize` + Supabase OAuth KV) | Accepted | Shipped in commit `7034038`, verified live on Render. |
