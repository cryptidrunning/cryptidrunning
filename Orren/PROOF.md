# Orren Proof — Verification Checklist & Circuit Breaker

Every check requires verifiable outside evidence (command exit code, HTTP status, exact count, file path, or response excerpt). Zero vague words.

## Checks
1. `[ ]` **Toolbox Reuse:** Checked `Orren/toolbox/INDEX.md` and `Global Tools/INDEX.md` before creating any new script/template (cite reused files or explain why none matched).
2. `[ ]` **GitHub OSS Check:** Documented whether an existing open-source GitHub tool/library fits before writing custom logic (for non-trivial features).
3. `[ ]` **KISS Placement:** Every new setting sits in **Account & Setup**, and every non-chat section sits inside a collapsed `<details>` card or quick-skill chip—zero new top-level tabs on the landing page.
4. `[ ]` **Unit Tests Pass:** `.\.venv\Scripts\pytest.exe -v` exits with code `0` using `tmp_path` isolation (never reading `data/users.db`). Evidence: exact `X passed` output.
5. `[ ]` **Live Health Check:** `GET /api/health` returns HTTP `200` with `status: "ok"`, `garmin_api_ok: true`, and `gemini_api_ok: true`.
6. `[ ]` **Live Chat & Garmin Data Check:** `POST /api/coach` responds in `<15s` with HTTP `200`, citing specific Garmin numbers/context (plus daily factors like sleep/stress when available) and giving a succinct, factual recommendation—not a generic Garmin summary or stuck `"Thinking..."`.
7. `[ ]` **Public HTTPS Reachability:** Current `trycloudflare.com` (or Render) URL returns HTTP `200` on `/.well-known/oauth-authorization-server` and was not accidentally broken by a tunnel restart.
8. `[ ]` **Zero Secrets Leaked:** No API keys, passwords, tokens, or raw Garmin health payloads appear in `Orren/`, `Global Tools/`, tracked source files, or test fixtures.

## Operating Protocol (Mandatory Before Showing Work)
1. Run every check (using `Orren/toolbox/verify-live.ps1` for checks 4–7).
2. Fix whatever fails.
3. Re-run the checks.
4. Report **one line per check**: `PASS` or `FAIL` + concrete evidence.
5. List anything you could not verify, and why.

## Circuit Breaker
**If more than 2 checks fail on the first pass, STOP immediately.**
Do not patch the output in chat. Tell the user which step in `Orren/PLAYBOOK.md` caused the failures so we fix the process first.
