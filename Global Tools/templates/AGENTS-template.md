# [PROJECT_NAME] — Root Agent Entry Point (`AGENTS.md`)

Antigravity automatically loads this file at the start of every session in this workspace.
Keep it under ~40 lines — point to detail files instead of pasting everything here.

## Read First (On Demand)
- **Context & Guardrails:** `[PROJECT]/BRAIN.md`
- **Process:** `[PROJECT]/PLAYBOOK.md`
- **Reusable Assets:** `[PROJECT]/toolbox/INDEX.md` (and `Global Tools/MASTER-INDEX.md`)
- **Verification Gate:** `[PROJECT]/PROOF.md`

## Non-Negotiable Defaults
- Check `toolbox/INDEX.md` and search GitHub OSS before building anything new.
- Default to **$0 free-tier tools** unless explicitly approved otherwise.
- Never commit or log secrets, `.env` values, passwords, tokens, or PII.
- Before showing finished work, run the project's verification script and report `PASS`/`FAIL` + evidence.
