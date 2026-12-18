# The AI Delegation Loop — Reusable Master Prompt Pack
**Cycle:** `PLAYBOOK` (Process) → `TOOLBOX` (Reusable Assets) → `PROOF` (Objective Checks) → `BRAIN` (Memory & Correction Loop)

Replace `[PROJECT]` with your project folder name (e.g., `Orren`, `ClientReports`, `RacePrep`).

---

## Stage 1: PLAYBOOK (Interview & Extract the Real Process)

```text
I want to build a repeatable Playbook so you can run this job nearly without my input.

RULES:
- Do NOT write PLAYBOOK.md or any project files until you have asked at least 8 questions AND I say "that's everything".
- Ask 2–4 sharp questions at a time so we move quickly without wall-of-text fatigue.
- Cover all 8 of these areas before writing:
  1. What starts the job and how often it happens
  2. Every input, link, and login, and where it lives (never ask me to paste secrets—record env var names or file paths only)
  3. The steps in the real order I do them
  4. Each judgement call and the rule I use for it
  5. What I check before I call it finished
  6. Edge cases that went wrong before
  7. The tone and standard I expect
  8. What a bad version looks like

OUTPUT (only after >= 8 questions AND I say "that's everything"):
Write `[PROJECT]/PLAYBOOK.md` with these exact sections:
1. Purpose
2. When to use it
3. Inputs
4. Steps (numbered, one action per line)
5. Decisions (if X, then Y)
6. Done means
7. Edge cases

Use my words. Where you're unsure, write `[ASK ME]`.
Then show me the whole file and ask: "What did I get wrong, and what did you forget?"
```

---

## Stage 2: TOOLBOX (Turn Repeat Work into Reusable Assets)

```text
Look at every template, script, checklist, or doc we just made or used for `[PROJECT]`.
If this job will need it again:
1. Save it in `[PROJECT]/toolbox/` with a plain, lowercase name (e.g., `report-template.md`, `pull-metrics.py`, `deploy-check.ps1`).
2. Swap one-off specifics for `[placeholders]` and keep ONE filled-in gold-standard example next to it (e.g., `report-example.md`).
3. Update `[PROJECT]/PLAYBOOK.md` so the step that needs it points directly at the file as a rule:
   Example: `Step 4: Use toolbox/report-template.md`
4. Add one line to `[PROJECT]/toolbox/INDEX.md` using this exact format:
   `file - what it's for - when NOT to use it`

NEVER SAVE:
- One-off outputs or drafts I didn't approve
- Passwords, API keys, tokens, or anything secret

OPERATING RULE FOR ALL FUTURE RUNS:
- Before you build anything new, read `[PROJECT]/toolbox/INDEX.md` (and `Global Tools/INDEX.md`).
- If something close exists, reuse it and tell me.

Now run the job again from scratch using only `PLAYBOOK.md` and `toolbox/`, and report:
1. Which files you reused
2. What you had to rebuild
3. What you think we should save to `toolbox/` next
```

---

## Stage 3: PROOF (Objective Verification & Circuit Breaker)

```text
Write `[PROJECT]/PROOF.md` with 5–10 checks that prove the work is finished.
Every check MUST require outside, verifiable evidence (file path, command output, URL status, exact count, diff)—NO vague words like "good", "clean", or "high quality".

Examples:
- [ ] Matches `toolbox/[template]` section by section
- [ ] Every number traced to its source file or live API response
- [ ] Every link/endpoint returns HTTP 200 (or expected status)
- [ ] Automated test suite (`pytest` / linter) exits with code 0
- [ ] Tone matches the approved examples in `toolbox/`
- [ ] Zero `[ASK ME]` placeholders left unanswered
- [ ] Zero secrets/keys committed or logged

OPERATING RULE BEFORE YOU EVER SHOW ME FINISHED WORK:
1. Run every check in `PROOF.md`.
2. Fix whatever fails.
3. Run the checks again.
4. Report ONE line per check: `PASS` or `FAIL`, plus the concrete evidence.
5. List anything you could not verify, and why.

CIRCUIT BREAKER:
If MORE THAN TWO checks fail on the first pass, STOP immediately.
Do NOT patch the output in chat. Tell me which step in `PLAYBOOK.md` caused the failures so we fix the process instead.
```

---

## Stage 4: BRAIN (Persistent Context, Memory & Self-Improving Loop)

```text
Create `[PROJECT]/BRAIN.md` as the lean front door (<150 lines) any AI session reads first when starting work on `[PROJECT]`.

Include these exact sections in `[PROJECT]/BRAIN.md`:
1. **Mission & Identity:** 2–3 lines on what `[PROJECT]` is, who it's for, and its non-negotiable voice/standards.
2. **File Map (Progressive Disclosure):** Pointers to `PLAYBOOK.md`, `toolbox/INDEX.md`, `PROOF.md`, and key source files—so the agent loads only what the current task needs.
3. **Hard Constraints & Guardrails:** Things the AI must NEVER do (e.g., never overwrite user data, never ship without pytest, never bloat the landing page).
4. **Model & Token Discipline:** Which tasks belong on fast/light models vs. deep reasoning models, and when to start a fresh session or compact context.
5. **Lessons Learned (The Correction Log):** Dated, 1-line permanent rules added whenever a run hits an error or correction (`YYYY-MM-DD — [Rule] — [Why]`). Cap at the 15 most active lessons; graduate recurring ones directly into `PLAYBOOK.md` or `PROOF.md` and prune stale entries.

CORRECTION LOOP PROMPT (use whenever the AI makes a mistake):
"You missed [specific error]. Do NOT just patch this one output in chat.
1. Diagnose whether the gap belongs in `PLAYBOOK.md` (missing step/decision), `toolbox/` (missing template/script), `PROOF.md` (missing check), or `BRAIN.md` (context/lesson).
2. Propose the exact 1–2 line update to the system file so this error cannot recur.
3. After I approve, update the file and re-run from the affected step."
```

---

## Stage 5: Running a Job in a Fresh Chat (Zero Token Bloat)

```text
Read `[PROJECT]/BRAIN.md`, `[PROJECT]/PLAYBOOK.md`, and `[PROJECT]/toolbox/INDEX.md` first.
Run the job for: [describe today's specific trigger/input].
Before showing me the result, run every check in `[PROJECT]/PROOF.md` and report PASS/FAIL + evidence.
If >2 checks fail on pass 1, stop and tell me which step in `PLAYBOOK.md` broke.
```

---

## Bonus Lifecycle Prompts

### Turn a Good Chat into a Playbook
```text
This chat went well and I want to repeat it. Read back through everything we did and write it up as `[PROJECT]/PLAYBOOK.md` with the headings: Purpose, When to use it, Inputs, Steps, Decisions, Done means, Edge cases, and Changelog. List anything we made that should go in `toolbox/`, and write `PROOF.md` checks based on what I approved or corrected along the way.
```

### Review & Prune a Playbook
```text
Review `[PROJECT]/PLAYBOOK.md`. Read its Changelog and the last few tasks we ran on it.
Tell me:
1. Which rules never get used
2. Which steps keep needing fixes
3. Which Proof checks never fail (and may be too easy)
4. What is missing from `toolbox/`
Suggest edits, smallest first. Don't change anything until I approve.
```
