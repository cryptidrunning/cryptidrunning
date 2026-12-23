# Orren Brain — Persistent Context, Guardrails & Correction Log

Read this file FIRST in every fresh session working on **Cryptid Running's Coach: Orren**. Keep under 120 lines to prevent token bloat and context rot.

## 1. Mission & Identity
- **Product:** Cryptid Running's Coach: Orren (*"Everyone can be their own legend."*) — a minimalist, science-based, $0-hosted Garmin Connect ↔ Gemini running coach & MCP server.
- **Philosophy:** KISS (*Keep It Simple, Stupid*) and *"a place for everything and everything in its place."* Deeper physiological insights (runs + sleep/stress/HRV) in quick, succinct replies. Flavor/humor (Valtay worm pixel logo, Death Clock, 0–11 Tone Dial) sets the mood without diluting factual rigor.
- **Auth & Sharing Target (Alpha):** Auth0 Free Tier (`--auth-mode auth0`) + Render Free + Supabase Free + configurable `DAILY_CHAT_LIMIT=0` (unlimited for Alpha friends, plus optional BYOK / Gemini Connected Apps `/mcp`).
- **Active Packs:** `web-app` (`Global Tools/packs/web-app/`)

## 2. File Map (Load Just-In-Time)
- Process: `Orren/PLAYBOOK.md`
- Reusable Assets: `Orren/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md`
- Verification Gate: `Orren/PROOF.md`
- Proactive Trajectory & Proposals: `Orren/SUGGESTIONS.md` (via `Global Tools/core/0-strategy/proactive-advisor.md`)
- Pre-Flight Ambition Rewriter: `Global Tools/core/0-strategy/ambition-rewriter.md`
- Core Code: `src/garmin_gemini_mcp/` (`web_app.py`, `skills.py`, `cloud_app.py`, `auth0_web.py`, `codemode.py`, `connector.py`, `personal_api.py`, `web_client.py`, `user_store.py`, `oauth.py`, `server.py`, `analytics.py`)
- DB Migrations: `supabase/migrations/` (`001_user_credentials.sql`, `002_oauth_kv.sql`, `003_feature_signals.sql`)

## 3. Hard Guardrails
- **Cost:** $0 free tools only—never introduce paid hosting/APIs without explicit approval.
- **Privacy:** Never commit or log secrets, passwords, API keys, or raw user health payloads. Never share single-user local dev (`user_id="default"`) as multi-user.
- **Google Calendar:** Opt-in read-only reference for adapting workouts around life events is in scope; never build auto-push/duplication to Google Calendar.
- **UI Discipline:** Landing page = mobile-messenger Orren chat + minimal In Focus card + collapsed `<details>` cards. All infrequent inputs belong in **Account & Setup**.

## 4. Token & Model Discipline
- Start fresh chats (or run `/compact`) between discrete feature cycles; load `BRAIN.md` + `PLAYBOOK.md` + `toolbox/INDEX.md` only.
- Run `Orren/toolbox/verify-live.ps1` instead of multi-turn manual curl/pytest probing.
- Use fast/light models for routine edits & checks; escalate to deep reasoning models only for architecture or tricky debugging.

## 5. Lessons Learned (Correction Log — Max 15 Active Entries)
- `2026-12-17` — Launch local server via `.\.venv\Scripts\python.exe -c "from garmin_gemini_mcp.cli import main_cloud; main_cloud()"` — Windows App Control blocks `.venv\Scripts\garmin-cloud.exe`.
- `2026-12-17` — Keep `cloudflared` running across code edits and only restart the Python server on port `8081` — restarting `cloudflared` changes the `trycloudflare.com` URL and breaks mobile/Gemini links.
- `2026-12-17` — Always pass `stateless_http=True`, `validate_token_resource=False` (local OAuth), and `middleware=list(mcp_app.user_middleware)` in `cloud_app.py` — otherwise Gemini MCP hits 401/404 session mismatches.
- `2026-12-17` — Use `gemini-3.5-flash-lite` as fast verified model/fallback and live-test `/api/coach` — `gemini-4-hydrogen` hung >60s and `gemini-2.5-flash` returned 404.
- `2026-12-17` — Isolate all `web_app` tests with `tmp_path` SQLite URLs — otherwise pytest hits real `data/users.db`.
- `2026-12-17` — Keep chat replies concise, technical, and factual (~100–150 words) unless Tone Dial or user explicitly requests otherwise — generic/wordy Garmin recaps fail user value.
- `2026-12-22` — Send `/compact` alone and never switch to a heavy/different provider model mid-long-thread — combining `/compact & ...` skips compaction and switching mid-thread breaks prompt caching (enforced by `Global Tools/hooks/session-guard.py`; reply `handoff` instead).
- `2026-12-23` — On every handoff, load root `AGENTS.md` + `Orren/BRAIN.md` + `Orren/HANDOFF.md` + `Global Tools/MASTER-INDEX.md` — `session-handoff.md`'s bare prompt previously omitted `/global-tools`.
- `2026-12-23` — `session-guard.py` must only gate fresh `USER_INPUT` transcript tails and dedup blocked step indices (+10s cooldown fallback) — otherwise reactive wakeups from background tasks hit `invocationNum==0` on heavy models and loop indefinitely (2,015 retries in session `ae11b572`).
