# Core Principle — Hooks Playbook & Nudge Guide

> **Goal:** Stop relying on human memory or AI willpower for repeatable rules. Move high-frequency guardrails and nudges into 0-token deterministic lifecycle hooks (`hooks.json`).

## 1. Rules vs. Skills vs. Hooks (Plain English)
| Tool | What It Is | Token Cost | Best For |
| :--- | :--- | :--- | :--- |
| **Rules** (`AGENTS.md`, `.agents/rules/`) | Always-on notes taped to the AI's monitor | Small cost every turn | Style preferences, tone, architecture guardrails |
| **Skills** (`SKILL.md`, `core/*.md`) | Step-by-step recipe cards opened only when needed | 0 until triggered | Multi-step workflows, interviews, handoffs, audits |
| **Hooks** (`hooks.json` + local script) | **Automatic 0-token bouncers & nudges** that run *before/after* the AI | **0 tokens** | Blocking expensive mistakes, secret leaks, nudging checks, auto-reminding |

## 2. Catalog of 5 High-ROI Hooks
| Hook | Lifecycle Event | What It Does at 0 Tokens |
| :--- | :--- | :--- |
| **Session Guard** (`hooks/session-guard.py`) | `PreInvocation` | Stops `/compact + extra text`, stops heavy models in bloated chats, nudges `handoff`, and detects recurring friction for new hooks |
| **Secret-Leak Blocker** (`hooks/secret-guard.py`) | `PreToolUse` (`edit_file\|write_file\|run_command`) | Scans args for key/token regexes and blocks writes or commits before secrets leave your machine |
| **Proof-Receipt Push Gate** (`hooks/proof-guard.py`) | `PreToolUse` (`run_command`) | Blocks `git push` unless a fresh passing `.proof-receipt.json` matches current repo files |
| **Auto-Lint / Test Nudge** | `PostToolUse` (`edit_file\|write_file`) | Reminds the agent (or runs a fast linter) after code changes so proof checks are never skipped |
| **Recurring-Rule Hook Nudge** | `PreInvocation` | Built into `session-guard.py`: catches phrases like *"always remember"* or *"every time"* and suggests turning them into a hook |
| **SessionStart `BRAIN.md` Loader** | `SessionStart` | Automatically injects a 1-line reminder to read `BRAIN.md` and `MASTER-INDEX.md` on Turn 1 of every fresh chat |

## 3. When to Recommend a New Hook (The Nudge Rule)
Recommend a new hook whenever ANY of these happens:
1. The user repeats the same reminder **twice** across turns or sessions.
2. The user says *"always remember"*, *"don't forget"*, *"every time"*, *"stop doing"*, *"remind me"*, or *"need a nudge"*.
3. A preventable mistake wastes quota, breaks a build, or leaks data.

### How to Format a Hook Nudge (1 Line, Zero Fluff)
> **Hook Nudge:** This keeps coming up—want me to turn it into a 0-token `<Event>` hook (`<trigger>` → `<action>`) in `hooks.json`?

### Guardrails
- Always **propose first** and wait for approval before adding a new hook to `hooks.json`.
- Keep hook scripts pure stdlib, fast (<1 second), and **fail-open** (catch exceptions and print `{}`) so a buggy hook never locks the user out of their chat.
- Output strict Antigravity protojson schemas (no extra top-level keys) and debounce `PreInvocation` nudges using `invocationNum == 0` and a scratch state file.
