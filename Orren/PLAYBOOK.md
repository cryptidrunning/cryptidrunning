# Orren Playbook — Iterating & Shipping Features to a Tested Live Link

## 1. Purpose
Iterate and ship new features for **Cryptid Running's Coach: Orren** (*"Everyone can be their own legend."*) from idea—or recurring user questions—to a tested live link, using **$0 free tools**. Build a powerful, fun, interesting, and marketable running-coach tool that follows **KISS (Keep It Simple, Stupid)** and *"a place for everything and everything in its place"*: an intuitive, science-based, elegant, minimalist interface that delivers deeper Garmin insights (combining runs with daily factors like sleep and stress) and quick, succinct, meaningful recommendations rather than generic Garmin summaries.

## 2. When to use it
- **Ad-hoc:** Whenever a new Orren feature idea, UI refinement, coaching skill, or bug fix needs to go from idea to a tested live link.
- **Daily (notification trigger):** Score opt-in/anonymized user questions and feedback against a threshold (`[ASK ME: score formula, threshold value, and daily notification channel/time]`) and notify when high-value feature patterns cross the threshold.
- **Weekly (planning cadence):** Compile the top-scoring user-driven items into a **Weekly Top Features to Implement** checklist using `toolbox/weekly-features-template.md`, then run this playbook for each approved item.

## 3. Inputs
- **Workspace / Codebase:** `c:\Users\Chris\Documents\Garmin Data Project` (`src/garmin_gemini_mcp/`, `tests/`, `supabase/migrations/`, `Global Tools/`).
- **Local Config & Secrets (never committed, never printed):** `.env` holding `GARMIN_PERSONAL_API_KEY`, `GARMIN_PERSONAL_API_KEY_EXPIRES_AT`, `GARMIN_EMAIL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `MCP_AUTH_MODE`, and (for Alpha) `AUTH0_DOMAIN`, `AUTH0_AUDIENCE`, `DATABASE_URL`, `ENCRYPTION_KEY`, `ALPHA_MODE`, `DAILY_CHAT_LIMIT` (`0` = unlimited for Alpha; users may also bring their own Gemini key or use `/mcp` on `gemini.google.com`).
- **Local Runtime & Tunnel (dev/mobile testing):** `.venv\Scripts\python.exe` + `C:\Program Files (x86)\cloudflared\cloudflared.exe` pointing at local port `8081`.
- **Cloud Hosting & Free-Tier Stack (Alpha):** GitHub repository (`[ASK ME: GitHub repo URL once created]`), Render Free Web Service (`Dockerfile`, `render.yaml`), Supabase Free Postgres (`supabase/migrations/001_user_credentials.sql`), Auth0 Free Tier.
- **Open-Source Reference Input:** GitHub search for existing open-source tools/libraries before writing custom code from scratch.
- **User Question / Feedback Log (future/Alpha):** Opt-in or anonymized question + topic/score log only—never raw Garmin health data, emails, passwords, or API keys (`[ASK ME: where this log lives once implemented]`).
- **Optional Schedule Context:** Google Calendar read-only reference (opt-in) so Orren can see busy events and move/adapt workouts around real life—do not auto-push training plans to Google Calendar by default.

## 4. Steps
1. Read the feature idea, bug report, or top-ranked item from `toolbox/weekly-features-template.md` and scope it with `toolbox/feature-brief-template.md` (for anything larger than a 1-line fix).
2. Check `Orren/toolbox/INDEX.md` and `Global Tools/INDEX.md` to see if an existing template, script, or module already covers part of the work.
3. Search GitHub for existing open-source tools or libraries that solve the need cleanly before building from scratch.
4. Decide where the feature belongs using the placement rules (landing page vs. Account & Setup drawer vs. collapsed HTML5 `<details>` card vs. quick-skill chip).
5. Implement the minimal code change in `src/garmin_gemini_mcp/` while preserving existing routes, tests, and single-page minimalism.
6. Add or update unit tests in `tests/` using isolated `tmp_path` databases (never touching real `data/users.db`).
7. Restart the local `garmin-cloud` server via `.venv\Scripts\python.exe` while keeping the existing `cloudflared` tunnel running so the public URL does not change.
8. Run `Orren/toolbox/verify-live.ps1` to verify `pytest`, live `/api/health`, a live `/api/coach` prompt check against real Garmin data (checking depth, sleep/stress context when relevant, and speed), and the public HTTPS URL.
9. Run all checks in `Orren/PROOF.md` (fix & rerun if 1–2 fail; stop and diagnose `PLAYBOOK.md` if >2 fail).
10. Verify the mobile layout stays minimal, legible, and uncluttered, and confirm header sync badges (`Garmin API`, `Gemini API`, `<User> • Synced <time>`) are active.
11. Hand over the tested live link (or push to GitHub / Render for Alpha) with the 1-line-per-check Proof report.

## 5. Decisions (if X, then Y)
- **If** a setting or input is not needed on every single visit, **then** place it inside the **Account & Setup** drawer, never on the landing page.
- **If** a feature, reference guide, or visualization adds visual noise to the messenger landing page, **then** place it inside a collapsed HTML5 `<details>` card or a quick-skill chip—more is not better if it gets busier and less intuitive.
- **If** a tool, plugin, or hosting option requires a paid plan, **then** reject it and propose a $0 free-tier alternative.
- **If** an existing open-source tool on GitHub solves the requirement cleanly and is free/permissive, **then** reuse or integrate it instead of rebuilding from scratch (and tell the user what was reused).
- **If** a chat feature or prompt is changed, **then** run a live prompt check against real Garmin data before showing the link—overly generic Garmin-style summaries or slow/wordy essays fail the bar.
- **If** flavor text or humor is added (like Orren's Valtay worm theme, Death Clock, or the 0–11 Tone Dial), **then** use it to set the mood without sacrificing succinct, factual, deeper physiological insights.
- **If** a change touches multi-user data isolation, user question logging, or sharing with friends, **then** stop and confirm security/privacy boundaries first (no raw health data, passwords, or keys ever logged or leaked across users).
- **If** a user asks to reference their Google Calendar to move or adapt workouts around busy events, **then** treat read-only calendar-aware rescheduling as in-scope (opt-in); do not build default push-sync to Google Calendar.
- **If** more than two Proof checks fail on the first pass (once `PROOF.md` is active), **then** stop patching in chat and identify which step in `PLAYBOOK.md` broke.

## 6. Done means
- `.\.venv\Scripts\pytest.exe -v` exits with code `0` and zero skipped/broken existing tests.
- Live `/api/health` returns `200 OK` with `garmin_api_ok: true` and `gemini_api_ok: true` (and user sync timestamp when connected).
- For any chat/coaching change: a live `/api/coach` prompt check against real Garmin data succeeds quickly (no stuck `"Thinking..."`), delivers deeper factual insights (incorporating daily factors like sleep/stress where available) and a succinct, meaningful recommendation, and matches the active tone standard.
- The landing page stays minimalist, intuitive, high-contrast, and mobile-friendly (no horizontal scroll, no unnecessary tabs or visual clutter).
- The live HTTPS tunnel URL (or Render deployment URL) is reachable and unchanged unless a tunnel restart was unavoidable and explicitly communicated.
- Zero secrets, API keys, or personal passwords are written into tracked files, logs, or `toolbox/`.

## 7. Edge cases
- **Windows App Control blocks `.venv\Scripts\garmin-cloud.exe`:** Always launch the local server via `.\.venv\Scripts\python.exe -c "from garmin_gemini_mcp.cli import main_cloud; main_cloud()"`.
- **Port `8080` already in use:** Use port `8081` (or verify port availability before launching) so startup doesn't fail with `WinError 10048`.
- **Restarting `cloudflared` resets the `*.trycloudflare.com` URL:** Only restart the Python server process during code iterations; keep the `cloudflared` daemon alive so mobile bookmarks and Gemini Connected Apps don't break with HTTP 530.
- **Gemini Connected Apps rejects HTTP or stateful MCP sessions:** Always serve `/mcp` over HTTPS with `stateless_http=True` and `validate_token_resource=False` in local OAuth mode, and preserve `mcp_app.user_middleware` on the combined Starlette app.
- **Deprecated or hanging Gemini model (`503 UNAVAILABLE` / `404 NOT_FOUND`):** Always keep a verified fast fallback model (`gemini-3.5-flash-lite`) and test `/api/coach` live before declaring done.
- **Tests accidentally reading real `data/users.db`:** Always pass `tmp_path` SQLite URLs in unit tests so local personal data never contaminates tests or vice versa.
- **Sharing with friends before Alpha isolation is built:** Local dev defaults to `user_id="default"`; do **not** share the live link for independent friend testing until **Auth0 Free Tier** multi-user auth (`--auth-mode auth0`) + `ALPHA_MODE=true` (zero fallback to owner `.env` Garmin key) are live. Chat limit stays configurable via `DAILY_CHAT_LIMIT` (`0` = unlimited for Alpha).
- **Garmin Personal API Key revoked or expired:** Check `/api/health` warning and Garmin Personal API status (`404 NotFoundException` means key was deleted/rotated).
- **Redefining "good" over time:** What makes Orren "good" will evolve from real user questions; treat user-feedback scoring as an ongoing input that updates this playbook rather than a one-time spec.

## 8. Changelog
- `2026-12-18` — Added `get_morning_report_block` MCP tool, `morning_report` skill, `POST /api/watch/checkin`, `ALPHA_MODE` multi-user isolation, and `watch-app/OrrenWatchApp.mc` starter.
- `2026-12-18` — Initialized `PLAYBOOK.md`, `toolbox/verify-live.ps1`, `PROOF.md`, and `BRAIN.md` (locked Auth0 Free + `DAILY_CHAT_LIMIT=0` + opt-in Google Calendar read-only rule).
