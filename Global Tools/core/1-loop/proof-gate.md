# Skill 03 — Proof Gate & Circuit Breaker

**Goal:** Replace vague "looks good" claims with verifiable outside evidence before showing finished work.

## Writing `[Project]/PROOF.md`
Define **5–10 checks**. Every check must cite concrete outside evidence (exit code, HTTP status, exact test count, file path, timing, or live response excerpt). Never use vague words like "good", "clean", or "high quality".

## Mandatory Pre-Handoff Loop
1. Run every check in `[Project]/PROOF.md` (prefer a single script in `toolbox/`).
2. Fix whatever fails.
3. Re-run the checks.
4. Report **one line per check:** `PASS` or `FAIL` + exact evidence.
5. List anything you could **not** verify, and why.

## Circuit Breaker
**If more than 2 checks fail on the first pass, STOP immediately.**
Do not patch outputs in chat. Tell the user which step in `PLAYBOOK.md` broke so the process itself is fixed.

## AI Output Evals (Outside Judge)
Never let a model grade its own prose. For any AI-generated feature (chatbots, structured extractors, prompt pipelines), maintain a lightweight deterministic eval script in `[Project]/toolbox/` (starter: `Global Tools/templates/eval-runner-template.py`) that checks word budgets, required/forbidden patterns, valid JSON schemas, and data grounding automatically.
