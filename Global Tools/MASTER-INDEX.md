# Global Tools — Master Index

> **Routing Rule:** For any task, check this index first, pick the **1–2 skills** that fit your current lifecycle phase, and load only those. If none fits, tell the user and offer to interview them for a new one.

Read this index **first** in any new project or chat. Progressive disclosure keeps context lean and saves tokens.

---

## Lifecycle Flow
`Phase 0: Strategy (Proactive Advisor → Ambition Rewriter)` → `Phase 1: Core Loop (Playbook → Toolbox → Proof → Brain)` → `Phase 2: Standards (Tokens, OSS, KISS UI, Alpha Deploy)` → `Phase 3: Maintain (Prompt Audit)`

---

## Phase 0 — Strategy & Pre-Flight (`skills/0-strategy/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [skills/0-strategy/ambition-rewriter.md](./skills/0-strategy/ambition-rewriter.md) | Pre-execution prompt re-engineering (Altitude/Depth/Range/Outside Judge) + Tier A/B options + User Coaching Note | Skip on urgent bug fixes or 1-line edits |
| [skills/0-strategy/proactive-advisor.md](./skills/0-strategy/proactive-advisor.md) | Macro trajectory review between cycles: max 3 ranked proposals + Founder Questions (`SUGGESTIONS.md`) | Skip during scoped execution or urgent fixes |

## Phase 1 — Core Execution Loop (`skills/1-loop/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [skills/1-loop/playbook-interview.md](./skills/1-loop/playbook-interview.md) | Run the ≥8-question interview to extract `[Project]/PLAYBOOK.md` | Skip once `PLAYBOOK.md` is already approved |
| [skills/1-loop/toolbox-builder.md](./skills/1-loop/toolbox-builder.md) | Extract reusable scripts/templates + gold examples into `toolbox/` | Skip for one-off drafts that won't repeat |
| [skills/1-loop/proof-gate.md](./skills/1-loop/proof-gate.md) | Build `[Project]/PROOF.md` + run pre-handoff evidence checks & >2 circuit breaker | Skip for pure brainstorming questions |
| [skills/1-loop/brain-memory.md](./skills/1-loop/brain-memory.md) | Create lean (<120-line) `[Project]/BRAIN.md` + post-error Correction Loop | Skip during throwaway prototypes |

## Phase 2 — Build Standards & Guardrails (`skills/2-standards/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [skills/2-standards/token-efficiency.md](./skills/2-standards/token-efficiency.md) | Cut Claude/Gemini token burn (fresh sessions, Code Mode, model tiering) | Skip if already following `BRAIN.md` token rules |
| [skills/2-standards/oss-first-audit.md](./skills/2-standards/oss-first-audit.md) | Search GitHub OSS & enforce $0 free-tier tools before coding | Skip for 1-line copy/style edits |
| [skills/2-standards/kiss-ui-design.md](./skills/2-standards/kiss-ui-design.md) | Minimalist, high-contrast, mobile-first UI placement rules (KISS) | Skip for backend/CLI-only projects |
| [skills/2-standards/free-alpha-deploy.md](./skills/2-standards/free-alpha-deploy.md) | Safe multi-user Alpha checklist (isolation, encryption, RLS, secrets, Render/Auth0/Supabase) | Skip for local-only single-user scripts |

## Phase 3 — Maintenance (`skills/3-maintain/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [skills/3-maintain/prompt-audit.md](./skills/3-maintain/prompt-audit.md) | `/doctor prompt-audit` checklist for pruning bloat, vague triggers & weak guardrails | Skip during urgent bug fixes |

---

## Starter Templates (`templates/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [templates/AMBITION-BRIEF-template.md](./templates/AMBITION-BRIEF-template.md) | 1-page pre-flight Ambition Brief (Altitude/Depth/Range + Tier A/B + Coaching Note) | Skip for minor bug fixes |
| [templates/SUGGESTIONS-template.md](./templates/SUGGESTIONS-template.md) | Blank `[Project]/SUGGESTIONS.md` starter for ranked proposals & decision log | Skip if project already has `SUGGESTIONS.md` |
| [templates/BRAIN-template.md](./templates/BRAIN-template.md) | Blank `[Project]/BRAIN.md` starter | Skip if project already has `BRAIN.md` |
| [templates/PLAYBOOK-template.md](./templates/PLAYBOOK-template.md) | Blank `[Project]/PLAYBOOK.md` starter | Skip before finishing Playbook Interview |
| [templates/PROOF-template.md](./templates/PROOF-template.md) | Blank `[Project]/PROOF.md` starter | Skip if project already has `PROOF.md` |
| [templates/TOOLBOX-INDEX-template.md](./templates/TOOLBOX-INDEX-template.md) | Blank `[Project]/toolbox/INDEX.md` starter | Skip if `toolbox/INDEX.md` exists |
| [templates/AGENTS-template.md](./templates/AGENTS-template.md) | Auto-loaded root `AGENTS.md` (<40 lines) pointing to `BRAIN.md`/`PLAYBOOK.md`/`PROOF.md` | Skip if project already has `AGENTS.md` |
| [templates/rules/code-style.md](./templates/rules/code-style.md) | Modular KISS code-style rule (`.agents/rules/`) | Skip for non-code docs |
| [templates/rules/testing.md](./templates/rules/testing.md) | Modular testing & `tmp_path` isolation rule (`.agents/rules/`) | Skip for non-code docs |
| [templates/hooks-example.json](./templates/hooks-example.json) | Example `hooks.json` for post-edit verification reminders | Only needed when setting up automated hooks |
| [templates/SKILL-global-bootstrap.md](./templates/SKILL-global-bootstrap.md) | Antigravity global skill (`~/.gemini/config/skills/global-tools/SKILL.md`) | Only needed when installing/updating global discovery |

## Prompts & Setup Scripts
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [AI-DELEGATION-LOOP-PROMPT.md](./AI-DELEGATION-LOOP-PROMPT.md) | Copy-paste prompts for web chats (Claude.ai / gemini.google.com) | Skip inside Antigravity once `global-tools` skill is installed |
| [install-global.ps1](./install-global.ps1) | Copies `Global Tools` to `C:\Users\Chris\Documents\Global Tools` & registers Antigravity global skill | Run once (or after editing `Global Tools`) |
| [README.md](./README.md) | Setup instructions & how to start any new chat with this structure | Read once when onboarding |
