# Skill 01 — Playbook Interview (Process Extraction)

**Goal:** Turn a human workflow into a repeatable `[Project]/PLAYBOOK.md` so an AI can run it nearly autonomously.

## Rules
1. **Do NOT write `PLAYBOOK.md` or project files** until you have asked **at least 8 questions** AND the user explicitly says `"that's everything"`.
2. Ask **2–4 sharp questions per turn** (use concrete examples from the workspace so the user can confirm/edit fast).
3. Cover all 8 required areas before writing:
   - What starts the job & how often it happens
   - Every input, link, repo, and login—and where it lives (env var names/paths only, never secrets)
   - Steps in the real order performed
   - Judgement calls & `if X, then Y` rules
   - What is checked before calling it finished
   - Edge cases that went wrong before
   - Tone & quality standard expected
   - What a bad version looks like

## Output Format (`[Project]/PLAYBOOK.md`)
Write these exact 7 sections using the user's words (write `[ASK ME]` wherever unsure):
1. Purpose  2. When to use it  3. Inputs  4. Steps (numbered, 1 action/line)  5. Decisions (`if X, then Y`)  6. Done means  7. Edge cases

Show the entire file and ask: **"What did I get wrong, and what did you forget?"**
