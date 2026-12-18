# Skill 05 — Token Efficiency (Claude & Gemini)

**Goal:** Maximize output speed and quality while minimizing token burn and context rot.

## Operating Rules
1. **Treat context as exhaust:** Every chat turn re-sends full history. Start fresh chats between discrete features (or run `/compact`) and load `BRAIN.md` + `PLAYBOOK.md` fresh.
2. **Progressive disclosure:** Read `MASTER-INDEX.md` and `toolbox/INDEX.md` first; open only the 1–2 files needed for the current task. Never dump entire folders into context.
3. **Code Mode over chat prose:** Put deterministic checks, API pulls, and build steps in reusable scripts (`toolbox/verify-live.ps1`) instead of multi-turn manual tool calls.
4. **Model tiering:** Use fast/light models (Gemini Flash / Claude Haiku) for routine edits, formatting, and lookups; reserve heavy reasoning models (Neon High / Pro / Opus) for architecture and complex debugging.
5. **Static prefix stability:** Place unchanging instructions (`BRAIN.md`, `PLAYBOOK.md`) before dynamic payloads to benefit from prompt caching.
6. **Lean memory files:** Cap `BRAIN.md` at ~120 lines; every extra line is multiplied across every turn.
