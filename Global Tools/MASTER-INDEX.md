# Global Tools — Master Index

> **Routing Rule:** Read this index first. Load **only** the 1–2 files needed for your current phase from `core/`, plus skills from `packs/` **only** if listed in the project's `Active Packs` in `BRAIN.md`.

---

## Architecture: Universal Core + Opt-In Domain Packs
- **`core/`** — 100% universal across *any* project (software, data/research, hardware, writing, or business ops). Zero stack or project lock-in.
- **`packs/`** — Opt-in domain packs loaded only when a project declares `Active Packs: [...]` in `BRAIN.md`.

**Lifecycle Flow:** `Phase 0: Strategy` → `Phase 1: Core Loop` → `Phase 2: Universal Principles` (+ Active Packs) → `Phase 3: Maintain`

---

## Core — Phase 0: Strategy & Pre-Flight (`core/0-strategy/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [core/0-strategy/ambition-rewriter.md](./core/0-strategy/ambition-rewriter.md) | Pre-execution prompt re-engineering (Altitude/Depth/Range/Outside Judge) + One Clear Recommendation + User Coaching Note | Skip on urgent bug fixes or 1-line edits |
| [core/0-strategy/proactive-advisor.md](./core/0-strategy/proactive-advisor.md) | Macro trajectory review between cycles: max 3 ranked proposals + Founder Questions (`SUGGESTIONS.md`) | Skip during scoped execution or urgent fixes |

## Core — Phase 1: Execution Loop (`core/1-loop/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [core/1-loop/playbook-interview.md](./core/1-loop/playbook-interview.md) | Run the ≥8-question interview to extract `[Project]/PLAYBOOK.md` | Skip once `PLAYBOOK.md` is already approved |
| [core/1-loop/toolbox-builder.md](./core/1-loop/toolbox-builder.md) | Extract reusable scripts/templates + gold examples into `toolbox/` | Skip for one-off drafts that won't repeat |
| [core/1-loop/proof-gate.md](./core/1-loop/proof-gate.md) | Build `[Project]/PROOF.md` + run pre-handoff evidence checks & >2 circuit breaker | Skip for pure brainstorming questions |
| [core/1-loop/brain-memory.md](./core/1-loop/brain-memory.md) | Create lean (<120-line) `[Project]/BRAIN.md` + post-error Correction Loop | Skip during throwaway prototypes |

## Core — Phase 2: Universal Principles (`core/2-principles/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [core/2-principles/token-efficiency.md](./core/2-principles/token-efficiency.md) | Cut AI token burn (fresh sessions, Code Mode, progressive disclosure, model tiering) | Skip if already following `BRAIN.md` token rules |
| [core/2-principles/multi-model-relay.md](./core/2-principles/multi-model-relay.md) | Role-split across Claude/GPT/Gemini buckets + free web chat relay loop for basic/low tiers | Skip on single-turn trivial edits |
| [core/2-principles/session-handoff.md](./core/2-principles/session-handoff.md) | 1-word `handoff` procedure: writes `<30`-line `HANDOFF.md` and spawns a fresh `flash` chat automatically | Skip in short chats (<30 steps) |
| [core/2-principles/hooks-playbook.md](./core/2-principles/hooks-playbook.md) | Rules vs. Skills vs. Hooks guide, catalog of 5 high-ROI 0-token hooks, and the Hook Nudge rule | Skip when editing unrelated app logic |
| [core/2-principles/reuse-first-audit.md](./core/2-principles/reuse-first-audit.md) | Audit existing toolbox, open solutions & plugins + enforce $0 free-tier default before building | Skip for 1-line copy/style edits |

## Core — Phase 3: Maintenance (`core/3-maintain/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [core/3-maintain/prompt-audit.md](./core/3-maintain/prompt-audit.md) | `/doctor prompt-audit` checklist for pruning bloat, vague triggers & weak guardrails | Skip during urgent bug fixes |
| [core/3-maintain/industry-benchmark.md](./core/3-maintain/industry-benchmark.md) | Quarterly 5-point AI framework audit against industry standards | Skip during routine feature delivery |

---

## Opt-In Domain Packs (`packs/`)
*(Load ONLY when declared in `[Project]/BRAIN.md` → `Active Packs`)*

### Pack: `web-app` (`packs/web-app/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [packs/web-app/kiss-ui-design.md](./packs/web-app/kiss-ui-design.md) | Minimalist, high-contrast, mobile-first UI placement rules (KISS) | Skip for non-UI projects |
| [packs/web-app/free-alpha-deploy.md](./packs/web-app/free-alpha-deploy.md) | Safe multi-user Alpha cloud checklist (isolation, encryption, RLS, secrets, free cloud stack) | Skip for local-only or non-web projects |

---

## Starter Templates (`templates/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [templates/AMBITION-BRIEF-template.md](./templates/AMBITION-BRIEF-template.md) | 1-page pre-flight Ambition Brief (Altitude/Depth/Range + Re-Engineered Prompt + Coaching Note) | Skip for minor bug fixes |
| [templates/SUGGESTIONS-template.md](./templates/SUGGESTIONS-template.md) | Blank `[Project]/SUGGESTIONS.md` starter for ranked proposals & decision log | Skip if project already has `SUGGESTIONS.md` |
| [templates/BRAIN-template.md](./templates/BRAIN-template.md) | Blank `[Project]/BRAIN.md` starter (includes `Active Packs`) | Skip if project already has `BRAIN.md` |
| [templates/PLAYBOOK-template.md](./templates/PLAYBOOK-template.md) | Blank `[Project]/PLAYBOOK.md` starter | Skip before finishing Playbook Interview |
| [templates/PROOF-template.md](./templates/PROOF-template.md) | Blank `[Project]/PROOF.md` starter | Skip if project already has `PROOF.md` |
| [templates/TOOLBOX-INDEX-template.md](./templates/TOOLBOX-INDEX-template.md) | Blank `[Project]/toolbox/INDEX.md` starter | Skip if `toolbox/INDEX.md` exists |
| [templates/AGENTS-template.md](./templates/AGENTS-template.md) | Auto-loaded root `AGENTS.md` (<40 lines) pointing to `BRAIN.md`/`PLAYBOOK.md`/`PROOF.md` | Skip if project already has `AGENTS.md` |
| [templates/rules/code-style.md](./templates/rules/code-style.md) | Modular KISS code-style rule (`.agents/rules/`) | Skip for non-code docs |
| [templates/rules/testing.md](./templates/rules/testing.md) | Modular testing & `tmp_path` isolation rule (`.agents/rules/`) | Skip for non-code docs |
| [templates/hooks-example.json](./templates/hooks-example.json) | Example `hooks.json` for post-edit verification reminders | Only needed when setting up automated hooks |
| [templates/eval-runner-template.py](./templates/eval-runner-template.py) | Reusable zero-dependency Outside-Judge AI eval harness starter | Skip for non-AI projects |
| [templates/SKILL-global-bootstrap.md](./templates/SKILL-global-bootstrap.md) | Antigravity global skill (`~/.gemini/config/skills/global-tools/SKILL.md`) | Only needed when installing/updating global discovery |

## CLI Tools, Prompts & Setup Scripts
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [hooks/session-guard.py](./hooks/session-guard.py) | 0-token `PreInvocation` hook: blocks `/compact + text` and heavy-model bloat, nudges `handoff` and new hooks | Invoked automatically by `hooks.json` |
| [hooks/secret-guard.py](./hooks/secret-guard.py) | 0-token `PreToolUse` hook: blocks hardcoded API keys, tokens, private keys, and DB passwords before write/exec | Invoked automatically by `hooks.json` |
| [hooks/proof-guard.py](./hooks/proof-guard.py) | 0-token `PreToolUse` gate: blocks `git push` without a fresh passing `.proof-receipt.json` matching current repo files | Invoked automatically by `hooks.json` |
| [hooks/WHY-STOPPED.md](./hooks/WHY-STOPPED.md) | Friendly plain-English guide explaining why Session Guard pauses a turn at 0 tokens & how to proceed | Only read if Session Guard stopped your turn |
| [hooks/hooks.json](./hooks/hooks.json) | Antigravity lifecycle hook config wiring `session-guard.py`, `secret-guard.py`, and `proof-guard.py` | Installed globally by `install-global.ps1` |
| [new-project.ps1](./new-project.ps1) | 1-command scaffolder (`-Name`, `-Packs`) for any new software or non-software project | Only when bootstrapping a new project |
| [pack-context.ps1](./pack-context.ps1) | Bundles a secret-scrubbed `<2,500`-token Relay Packet to clipboard for free web chats or fresh IDE sessions | Skip when continuing an active short chat |
| [doctor.ps1](./doctor.ps1) | Outside Judge linter: checks links, core purity, registry completeness & `BRAIN.md` budget | Run after editing `Global Tools` or `BRAIN.md` |
| [install-global.ps1](./install-global.ps1) | Copies `Global Tools` to `C:\Users\Chris\Documents\Global Tools` & registers Antigravity global skill | Run once (or after editing `Global Tools`) |
| [AI-DELEGATION-LOOP-PROMPT.md](./AI-DELEGATION-LOOP-PROMPT.md) | Copy-paste prompts for web chats (Claude.ai / gemini.google.com) | Skip inside Antigravity once `global-tools` skill is installed |
| [README.md](./README.md) | Setup instructions & how to start any new chat with this structure | Read once when onboarding |
