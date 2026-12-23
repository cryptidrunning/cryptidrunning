# Skill 09 — Prompt & Skill Audit (`/doctor prompt-audit`)

**Goal:** Treat prompts, `AGENTS.md`, `BRAIN.md`, and skills like production code—audit them periodically for token bloat, vague triggers, and weak guardrails.

## 4-Point Audit Checklist
1. **Scope & Trigger Clarity:** Does each skill/playbook have a narrow, exact trigger? Flag vague rules ("make it better", "handle everything").
2. **Boundaries (The Triad):** Are constraints explicitly grouped into **Always**, **Ask First**, and **Never** (especially secrets, deployments, and cost)?
3. **Token Footprint vs. Value:** Is any heavy detail living in always-loaded `AGENTS.md` / `BRAIN.md` that should move to an on-demand `skills/*.md` or `rules/*.md` file?
4. **Deterministic Verification:** Is every critical check backed by an automated script (`toolbox/verify-live.ps1`, `pytest`) rather than prose-only reminders?

## Output
List the **top 3 smallest edits** that reduce tokens or prevent repeat mistakes. Do not modify files until approved.
