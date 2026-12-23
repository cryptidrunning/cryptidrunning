# Core Principle — Multi-Model Relay & Ultra-Lean Token Survival

> **Goal:** Treat the **repository** (`BRAIN.md`, `SUGGESTIONS.md`, `PLAYBOOK.md`, `PROOF.md`) as the permanent brain — never the chat window — so any AI model (IDE agent, second quota bucket, or free web chat) can take a clean baton with zero re-explaining and zero duplicate work.

## 1. Role-Based Model Split (Enhancement, Not Competition)
Never run two models on the exact same task. Split by **strength** and **quota bucket**:

| Job | Best Model / Venue | Why |
| :--- | :--- | :--- |
| **Phase 0 Thinking** (Ambition Briefs, architecture specs, market research, UX copy, adversarial review) | **Secondary IDE bucket** (e.g., Claude/GPT) OR **free web chat** (`claude.ai`, `gemini.google.com`) | Zero IDE tool-execution overhead; cross-model review catches blind spots. |
| **Phase 1 Execution** (File edits, tests, linters, git commits, deploys) | **Primary fast IDE model** (Flash / Low / Medium tier) | Fast, cheap tool calls; only escalate to High/Pro for tricky debugging. |
| **Deterministic Verification** (Links, tests, evals, linting, CI) | **0-token local scripts & CI** (`doctor.ps1`, `pytest`, eval runner) | Runs forever at 0 tokens after any trial expires. |

## 2. The Free-Web → Fresh-IDE Relay Loop (70–85% Token Savings)
When conserving IDE tokens (e.g., on a basic/low tier):
1. Run `.\Global Tools\pack-context.ps1 -Project <Name>` to copy a `<2,500`-token, secret-scrubbed **Relay Packet** to your clipboard.
2. Paste into a **free web chat** (`claude.ai` or `gemini.google.com`) to brainstorm, refine requirements, and produce a **10-line Approved Plan**.
3. Open a **fresh, low-model IDE chat**, paste ONLY the 10-line Approved Plan + `"Read [Project]/BRAIN.md and execute"`, and let the IDE agent edit, test, and push.

## 3. Fresh-Chat & Context Hygiene
- **Start a fresh chat (or run `/compact`) after every 1–2 shipped features.** Turn #50 re-sends 50 turns of history and costs 10–20× more than Turn #1.
- **Always send `/compact` by itself** — combining `/compact & ...` skips compaction and wastes the turn.
- **Never switch to a heavy/different provider model mid-long-thread** — switching breaks prompt caching and can drain a 5-hour quota bucket in 1 turn; reply `handoff` (`core/2-principles/session-handoff.md`) to move to a fresh chat instead.
- **Batch related edits into 1 user message** instead of 5 back-and-forth micro-prompts.
- **Never paste huge logs or whole files** when the IDE agent can read exact line ranges itself.
- **Invest heavy-quota days in 0-token scripts:** Every verification script, scaffolder, or CI workflow built once permanently replaces dozens of future AI turns.
