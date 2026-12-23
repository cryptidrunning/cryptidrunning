# Orren Feature Map

> Ground-truth index of user-facing surfaces, API routes, MCP tools, core modules, and verification gates. Keep updated when routes or tools change.

## 1. Web UI & Auth Surfaces (`src/garmin_gemini_mcp/web_app.py`, `planner_ui.py`)
| Surface | Route | Purpose |
| :--- | :--- | :--- |
| **Today Console** | `GET /` | Minimalist 1-line Debrief strip + Orren Coach chat (3 chips + `+ Skills` popover) + In Focus + 3 `<details name="orren-tools">` cards + Account & Setup modal |
| **6-Window Planner** | `GET /planner` | Reorderable 6-window coaching dashboard (`schedule`, `daily_log`, `hr_zones`, `strength`, `fueling`, `checklist`), click-to-chat line items, `plan_patch` Apply/Discard preview |
| **Auth0 Universal Login** | `GET /login`, `/callback`, `/logout`, `/profile` | Multi-user Auth0 session auth (`google-oauth2` quick login), `orren_uid` migration, user profile & ID copy (`auth0_web.py`) |
| **Static Assets** | `GET /static/orren-logo.png`, `/favicon.ico` | Valtay worm pixel logo |

## 2. Core JSON API Endpoints (`src/garmin_gemini_mcp/web_app.py`)
| Domain | Endpoints | Backing Module(s) |
| :--- | :--- | :--- |
| **Health & Identity** | `GET /api/health`, `GET /api/me`, `GET /api/skills` | `web_app.py`, `skills.py` |
| **Coaching & Debrief** | `POST /api/coach`, `GET /api/debrief/latest`, `GET /api/runner-profile` | `web_app.py`, `analytics.py`, `sample_data.py` |
| **1-Click Sample Mode** | `POST /api/sample-mode` | `sample_data.py`, `user_store.py` |
| **Planning Dashboard** | `GET /api/planner`, `POST /api/planner`, `POST /api/planner/reset` | `planning_dashboard.py`, `user_store.py` |
| **Cycles & Workouts** | `GET/POST /api/cycles`, `DELETE /api/cycles/{id}`, `POST /api/cycles/{id}/sessions`, `GET /api/race-lookup`, `GET/POST /api/workout-library`, `DELETE /api/workout-library/{id}`, `POST /api/workouts/push` | `workout_builder.py`, `workout_library.py`, `connector.py` |
| **Credentials & Garmin SSO** | `GET/POST /api/profile`, `GET/POST /api/credentials`, `POST /api/auth/login`, `POST /api/auth/mfa` | `user_store.py`, `personal_api.py`, `web_client.py` |
| **Telemetry & Watch** | `GET /api/analytics`, `GET /api/year-in-sport`, `GET /api/rpg-stats`, `GET /api/watch/briefing`, `POST /api/watch/rpe`, `POST /api/watch/checkin`, `GET /api/feature-signals`, `GET /api/admin/signals` | `analytics.py`, `user_store.py` |

## 3. MCP Server & Cloud Composition (`cloud_app.py`, `server.py`, `codemode.py`)
- **HTTP Transport:** `/mcp` (`stateless_http=True`, mounted alongside Starlette web UI in `cloud_app.py`).
- **OAuth Metadata & Auth:** `oauth.py` (`LocalOAuthProvider`, `Auth0TokenVerifier`, `/.well-known/oauth-authorization-server`).
- **Code Mode (`MCP_CODE_MODE=true`):** `search_garmin_tools` + `execute_garmin_batch` (batches up to 15 Garmin calls/round-trip).
- **Watch/Briefing Tool:** `get_morning_report_block` + `morning_report` skill.

## 4. Data & Persistence (`user_store.py`, `supabase/migrations/`)
- **Encrypted Store:** SQLite (`data/users.db` locally) or Postgres/Supabase (`DATABASE_URL`), Fernet-encrypted via `ENCRYPTION_KEY`.
- **Migrations:** `001_user_credentials.sql`, `002_oauth_kv.sql` (persisted Garmin JWTs, sample mode flag, planner state, OAuth KV), `003_feature_signals.sql` (zero-PII topic counters).
- **Rate-Limit Protection:** `GarminPersonalAPIClient` (`personal_api.py`) caches 24h JWTs in memory + `oauth_kv` (`jwt_loader`/`jwt_saver`) and enforces a `429` cooldown.

## 5. Verification Gates & Toolbox (`Orren/toolbox/`, `Global Tools/`)
- **Inner-Loop Gate:** `Orren/toolbox/verify-all.ps1` (`ast_lint.py` Python/AST/JS/secret checks + `pytest -q` + `doctor.ps1` + headless Edge mobile/desktop smoke screenshots -> `.proof-receipt.json`).
- **Push Gate Hook:** `Global Tools/hooks/proof-guard.py` (`PreToolUse` on `run_command`: blocks `git push` without a fresh matching `.proof-receipt.json`).
- **Live Probe & AI Eval:** `Orren/toolbox/verify-live.ps1` (live `/api/health`, `/api/coach`, HTTPS tunnel check) and `Orren/toolbox/eval_orren.py`.
