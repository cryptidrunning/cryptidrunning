# Skill 02 — Toolbox Builder (Reusable Assets)

**Goal:** Stop regenerating templates, scripts, and checklists every session.

## Rules
1. Any template, script, or checklist needed more than once goes in `[Project]/toolbox/` with a plain lowercase name (`verify-live.ps1`, `feature-brief-template.md`).
2. Replace one-off specifics with `[placeholders]` and store **one filled-in gold-standard example** next to it (`feature-brief-example.md`).
3. Update `[Project]/PLAYBOOK.md` so the step points explicitly to the file (`Step 8: Run toolbox/verify-live.ps1`).
4. Add one line to `[Project]/toolbox/INDEX.md`:
   `file - what it's for - when not to use it`

## Never Save
- Unapproved drafts or one-off outputs
- Passwords, API keys, tokens, or personal health/PII payloads

## Operating Rule
Before creating anything new, read `[Project]/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md`. If something close exists, reuse it and state what you reused.
