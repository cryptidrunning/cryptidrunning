# Skill 08 — Free Cloud Alpha Deployment & Security Hygiene

**Goal:** Move a working local prototype to a safe, always-on multi-user Alpha for $0/month.

## Pre-Alpha Security Checklist
1. **Strict Multi-User Isolation (`ALPHA_MODE=true`):** New users must never inherit the developer's `.env` API keys, email, or local SQLite records.
2. **Encrypt User Secrets at Rest:** Store user API keys/tokens encrypted (e.g., Fernet with `ENCRYPTION_KEY`) in Postgres with Row-Level Security (`ENABLE ROW LEVEL SECURITY`) and `TIMESTAMPTZ` columns.
3. **Secrets Hygiene:** Never commit `.env`, local DBs, or tokens; verify `.gitignore` before `git push`. Never print or paste secrets into logs or `toolbox/`.
4. **Quota Protection:** Support configurable `DAILY_CHAT_LIMIT` (`0` = unlimited for trusted Alpha), optional BYOK, and clear UI countdown when a limit is active.
5. **Separate Human-Only vs. Automated Steps:** Document all account creation, OAuth setup, EULA clicks, and Render env-var entry clearly in `DEPLOY.md`.
6. **Isolated Tests:** All automated tests must use `tmp_path` or in-memory DBs—never live user databases.
