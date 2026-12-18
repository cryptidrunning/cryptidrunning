# [PROJECT_NAME] Proof — Verification Checklist & Circuit Breaker

Every check requires verifiable outside evidence (exit code, HTTP status, exact count, file path, or response excerpt).

## Checks
1. `[ ]` **Toolbox Reuse:** Checked `[PROJECT]/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md` before creating anything new.
2. `[ ]` **GitHub OSS Check:** Documented whether an open-source tool fits before custom implementation.
3. `[ ]` **Automated Tests Pass:** Test command exits `0` using isolated temp storage (exact pass count cited).
4. `[ ]` **Live Smoke Test:** Key endpoint/output verified live with concrete evidence.
5. `[ ]` **Zero Secrets Leaked:** No API keys, passwords, tokens, or PII in tracked files or `toolbox/`.
6. `[ ]` **Zero Unanswered `[ASK ME]`:** All required placeholders resolved (or explicitly flagged).

## Protocol Before Showing Work
1. Run every check.
2. Fix whatever fails.
3. Re-run the checks.
4. Report **one line per check:** `PASS` or `FAIL` + concrete evidence.
5. List anything you could not verify, and why.

## Circuit Breaker
**If more than 2 checks fail on the first pass, STOP.** Do not patch in chat—report which step in `PLAYBOOK.md` caused the failures.
