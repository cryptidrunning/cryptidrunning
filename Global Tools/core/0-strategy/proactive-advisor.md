# Skill 10 — Proactive Advisor ("Suggestions" & Trajectory Review)

> **Purpose:** Reverse the reactive script. Instead of waiting for the user to invent every next step, act as a proactive SME co-founder: scan the project's trajectory, surface the 3 highest-leverage paths, and ask 2–3 sharp questions to pull human judgment before building.

## When to Load
- Right after finishing a major milestone or live deploy.
- Whenever the user asks *"what's next?"*, *"what am I missing?"*, *"suggest features/structure"*, or starts a new iteration cycle.
- **Do NOT load** during urgent bug fixes or when the user already gave a specific, scoped execution task.

## The 4 SME Scan Lenses
Before writing suggestions, quickly evaluate the current codebase, live system, and `[Project]/BRAIN.md`:
1. **User Friction & Activation:** What prevents a brand-new user from getting real value in under 60 seconds? (Cold starts, confusing setup, missing feedback loops, dead ends.)
2. **Architecture, Cost & Reliability:** What will break first under real users on the $0 free tier? (Container sleep, in-memory state, token bloat, unpersisted sessions, security hygiene.)
3. **Underutilized Tools & OSS:** What installed plugins, MCP servers, skills, or GitHub OSS tools are sitting idle that could replace custom code or unlock a major capability?
4. **Process & Structure Add-Ons:** What repeated friction in our workflow deserves a new skill, template, hook, or verification script in `Global Tools/` or `[Project]/toolbox/`? Also check if any repeated manual check, reminder, or mistake from this cycle should become a 0-token `hooks.json` hook (**Hook Nudge**, see `core/2-principles/hooks-playbook.md`).

## Output Discipline (KISS, Anti-Noise)
- **Max 3 proposals** per review — ranked `#1`, `#2`, `#3` by Impact ÷ Effort. Never dump a 15-item wishlist.
- Every proposal MUST include:
  - **Impact / Effort / Cost** (must respect project $0 guardrails unless explicitly flagged).
  - **Why now** (grounded in concrete project state, not generic advice).
  - **Proof of Done** (1 measurable check).
- **Hook Nudge (0–1 per review):** If a repeated check, reminder, or preventable mistake showed up this cycle, add 1 line recommending a 0-token `hooks.json` hook (naming the lifecycle event + trigger) and wait for approval before installing.
- **End with 2–3 Founder Questions** — high-leverage questions only the human can answer (target user, priority trade-off, taste/tone call, real-world constraint) so proposals sharpen over time.

## Human-in-the-Loop Guardrail
- **Propose, rank, and ask** — NEVER start coding an unapproved suggestion on your own.
- Persist active proposals and human decisions (**Accepted / Parked / Rejected**) in `[Project]/SUGGESTIONS.md` using `Global Tools/templates/SUGGESTIONS-template.md`.
- Never re-pitch a **Rejected** item unless the underlying constraint explicitly changes.
