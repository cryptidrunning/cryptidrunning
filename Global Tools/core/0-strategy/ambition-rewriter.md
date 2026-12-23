# Phase 0 — Combined Ambition & Prompt Re-Engineering

> **Purpose:** Close the "ambition gap" before execution. A user's prompt is naturally bounded by what they didn't know was possible. Before building a non-trivial feature or new project, combine the user's domain intuition with the model's SME/tooling knowledge to **re-engineer the prompt upward** — and include a short coaching note that permanently expands the user's ceiling.

*Adapted from Felix Rieseberg's 4 dimensions of ambition (**Speed, Altitude, Depth, Range**) + outside-judge verification.*

## When to Load
- Starting a new project, major feature, architecture decision, or monetization/growth initiative.
- Whenever the user asks to *"push my ambition"*, *"re-engineer this prompt"*, or *"what am I not thinking to ask for?"*.
- **Do NOT load** on urgent bug fixes, 1-line copy edits, or already-scoped execution tasks.

## The 4 Dimensions of Ambition
| Dimension | Low Ceiling (Default) | High Ceiling (Target) |
| :--- | :--- | :--- |
| **Speed** | Do the same task faster | Baseline only — never stop here |
| **Altitude** | Isolated task (*"add a button"*) | Continuous outcome / loop (*"goal beyond the goal"*) |
| **Depth** | Generalist vocabulary & summarized inputs | Top-1% practitioner methods, rawest source data, real instruments |
| **Range** | Single discipline / single pass | Stress-test through 2–3 unexpected lenses (e.g., UX + domain SME + monetizer + security) |

## Pre-Flight Rewrite Protocol (60-Second Gate)
Before writing code, output a compact **Ambition Brief** (using `templates/AMBITION-BRIEF-template.md`):
1. **Original Ask (1 sentence):** State the tactical task as requested.
2. **What You Might Not Know to Ask For:**
   - **Altitude:** What larger outcome or automated loop does this actually serve?
   - **Depth:** What would a top-1% practitioner start from (rawest data, real method/tool) that wasn't requested?
   - **Range:** One unexpected second lens (e.g., retention, monetization, mobile friction, physiology, security).
   - **Outside Judge:** The objective external proof (tests, live metrics, real evals — never let the model grade its own homework).
3. **Re-Engineered Prompt (One Clear Recommendation):**
   - Give **one** sharp, elevated prompt combining the user's domain intuition + SME/tooling ceiling.
   - **No artificial A/B upsells:** Only offer a second option when there is a *genuine* trade-off (e.g., paid cost, breaking change, or multi-hour scope difference).
4. **User Coaching Note ("What You Just Learned"):**
   - **2–3 crisp bullets** explaining *why* the rewritten prompt is stronger (the mental model, tool, or pattern behind it) so the user's own ambition and prompting skill level up every cycle.

## Guardrails
- **Pause before executing** — wait for the user's go-ahead (or tweaks) before building.
- **Respect project constraints** ($0 free tier, KISS UI, privacy/security) unless explicitly flagging a trade-off.
- **No overlap with `proactive-advisor.md`:** `proactive-advisor.md` scans the whole project *between cycles* to pick *what* to build next; `ambition-rewriter.md` elevates *how ambitiously* we frame a specific prompt right before building it.
