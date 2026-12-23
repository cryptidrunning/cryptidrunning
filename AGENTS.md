# Cryptid Running's Coach: Orren — Root Agent Entry Point (`AGENTS.md`)

Antigravity automatically loads this file at the start of every session in this workspace.
Keep it under 40 lines — point to detail files instead of pasting everything here.

## Read First (On Demand)
- **Context & Guardrails:** `Orren/BRAIN.md`
- **Active Handoff (if resuming):** `Orren/HANDOFF.md`
- **Process:** `Orren/PLAYBOOK.md`
- **Reusable Assets:** `Orren/toolbox/INDEX.md` and `C:\Users\Chris\Documents\Global Tools\MASTER-INDEX.md`
- **Verification Gate:** `Orren/PROOF.md`
- **Global Tools Skill:** Read `C:\Users\Chris\.gemini\config\skills\global-tools\SKILL.md` whenever starting a new feature cycle, running a handoff, or reviewing architecture/UI.

## Non-Negotiable Defaults
- On handoffs, always preserve `/global-tools` context: read `Orren/BRAIN.md`, `Orren/HANDOFF.md`, and `Global Tools/MASTER-INDEX.md` (load only the 1–2 files needed for the current phase).
- Check `Orren/toolbox/INDEX.md` and search GitHub OSS before building anything new.
- Default to **$0 free-tier tools** unless explicitly approved otherwise.
- Never commit or log secrets, `.env` values, passwords, tokens, or raw Garmin health payloads.
- Keep landing page minimalist: 1-line Debrief strip + Chat (3 core chips + `+ Skills` popover) + In Focus + 3 exclusive `<details name="orren-tools">` cards.
- Before showing finished work, run `Orren/toolbox/verify-live.ps1` (or `pytest` with `tmp_path` isolation) and report `PASS`/`FAIL` + concrete evidence.
