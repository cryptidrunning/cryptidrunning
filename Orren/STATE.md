# Orren — Live State & Horizon

## Current Focus
- **Goal:** Diagnose and fix the Garmin Personal API `HTTP 429` ~24-hour rate-limit lockout blocking live Alpha users, then run the 5-Friend Alpha Validation Panel before building more `/planner` features.
- **Done:** Migrated `Global Tools` to standalone v3 native plugin (`C:\Users\Chris\Documents\Global Tools`, `3127c0d`); collapsed Orren governance to `AGENTS.md` + `Orren/STATE.md`; shipped Training HQ Phase A (`4c05c53`) & Phase B (`aed8c0b`) to `origin/main`.
- **Active Files:** `src/garmin_gemini_mcp/personal_api.py`, `src/garmin_gemini_mcp/connector.py`, `src/garmin_gemini_mcp/web_app.py`, `Orren/STATE.md`.
- **Next 1–3 Steps:**
  1. Investigate `HTTP 429` root cause in `personal_api.py`, `connector.py`, and Render logs (why cooldown lasts ~24h instead of ~10m, which endpoints trip it, and whether Garmin Web/SSO + persisted DB activity cache can serve users cleanly during `429`).
  2. Implement & verify `429` resilience (`tmp_path` tests + `verify-all.ps1` + live Render check).
  3. Run the **5-Friend Alpha Validation Panel** (2-step link: Sample Mode → Connect Garmin; track Day-3 unprompted return via `GET /api/admin/signals`).
- **Open Decisions:** Preferred fallback during a Garmin `429` (cached DB activity snapshot + Garmin Web/SSO read fallback + clear UI banner).

## Horizon Queue (Max 3 Ranked Proposals)
| # | Proposal | Impact/Effort | Reality Gate (First User · Proof · Kill/Pivot) |
| :- | :--- | :-: | :--- |
| 1 | **Fix Garmin API `HTTP 429` ~24h Lockout & Cache/SSO Fallback** | High / M | Owner + 2 Alpha testers next 48h · 0 service lockouts on `/api/runner-profile` & `/api/coach` · Pivot primary read layer to Web/SSO + DB snapshot cache if Personal API daily cap is hard-enforced. |
| 2 | **5-Friend Alpha Validation Panel (0-Code First)** | High / S | 5 friends invited within 24h post-`429` fix · Win: ≥3/5 log a Day-3 return in `feature_signals` · Pivot: <2/5 finish onboarding → fix onboarding before new features. |
| 3 | **Live Render Smoke Mode (`verify-live.ps1 -PublicUrl`)** | Med / S | Owner post-push · `<15s` PASS on `cryptidrunning.onrender.com` `/api/health`, OAuth metadata, `/` & `/planner`. |

## Decision & Validation Ledger (Last 10)
| Date | Decision | Status | Validated? |
| :--- | :--- | :-: | :-: |
| 2026-12-23 | Global Tools v3 standalone plugin + 2-file project model (`AGENTS.md` + `STATE.md`) | Accepted | Verified |
| 2026-12-23 | Google OAuth Read-Only Calendar Connect | Rejected | N/A |
| 2026-12-23 | Orren Training HQ Phase A (`4c05c53`) & Phase B (`aed8c0b`) | Accepted | **Pending** (blocked by `429` + Alpha panel) |
| 2026-12-23 | 1-Click Sample Runner Data Mode (`0896406`) | Accepted | **Pending** (Alpha panel) |
| 2026-12-23 | Persist Garmin Personal API JWT + TTL cache (`683c7bf`) | Accepted | **Partial** (`429` ~24h lockout still hitting live) |
| 2026-12-22 | Auth0 1-Click Google Beta Gate + `orren_uid` migration (`23669f6`) | Accepted | Verified (2 friend logins) |
| 2026-12-22 | Cycles calendar, Post-Run Debrief, Owner Telemetry (`1ba29fc`) | Accepted | **Pending** (Alpha panel) |
| 2026-12-22 | Persisted Garmin Web/SSO Tokens + Keepalive + `feature_signals` (`fbd67f8`) | Accepted | Verified |
| 2026-12-22 | MCP Code Mode (`search_garmin_tools` + `execute_garmin_batch`, `73d1f0c`) | Accepted | Verified |
| 2026-12-20 | Multi-user Production MCP + Supabase OAuth KV (`7034038`) | Accepted | Verified |
