# Global Tools — Master Index

> **Routing Rule:** For any task, check this index first, pick the **one** skill or playbook that fits, and load only that one. If none fits, tell the user and offer to interview them for a new one.

Read this index **first** in any new project or chat. Load **only** the 1–2 files needed for your current step (progressive disclosure saves tokens).

---

## Modular Skills (`skills/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [skills/01-playbook-interview.md](./skills/01-playbook-interview.md) | Run the ≥8-question interview to extract `[Project]/PLAYBOOK.md` | Skip once `PLAYBOOK.md` is already approved |
| [skills/02-toolbox-builder.md](./skills/02-toolbox-builder.md) | Extract reusable scripts/templates + gold examples into `toolbox/` | Skip for one-off drafts that won't repeat |
| [skills/03-proof-gate.md](./skills/03-proof-gate.md) | Build `[Project]/PROOF.md` + run pre-handoff evidence checks & >2 circuit breaker | Skip for pure brainstorming questions |
| [skills/04-brain-memory.md](./skills/04-brain-memory.md) | Create lean (<120-line) `[Project]/BRAIN.md` + post-error Correction Loop | Skip during throwaway prototypes |
| [skills/05-token-efficiency.md](./skills/05-token-efficiency.md) | Cut Claude/Gemini token burn (fresh sessions, Code Mode, model tiering) | Skip if already following `BRAIN.md` token rules |
| [skills/06-oss-first-audit.md](./skills/06-oss-first-audit.md) | Search GitHub OSS & enforce $0 free-tier tools before coding | Skip for 1-line copy/style edits |
| [skills/07-kiss-ui-design.md](./skills/07-kiss-ui-design.md) | Minimalist, high-contrast, mobile-first UI placement rules (KISS) | Skip for backend/CLI-only projects |
| [skills/08-free-alpha-deploy.md](./skills/08-free-alpha-deploy.md) | Safe multi-user Alpha checklist (isolation, encryption, RLS, secrets, Render/Auth0/Supabase) | Skip for local-only single-user scripts |
| [skills/09-prompt-audit.md](./skills/09-prompt-audit.md) | `/doctor prompt-audit` checklist for pruning bloat, vague triggers & weak guardrails | Skip during urgent bug fixes |
| [skills/10-proactive-advisor.md](./skills/10-proactive-advisor.md) | Proactive SME trajectory review: max 3 ranked proposals + founder questions (`SUGGESTIONS.md`) | Skip during urgent bug fixes or scoped execution |

## Starter Templates (`templates/`)
| File | What It's For | When NOT to Load |
| :--- | :--- | :--- |
| [templates/BRAIN-template.md](./templates/BRAIN-template.md) | Blank `[Project]/BRAIN.md` starter | Skip if project already has `BRAIN.md` |
| [templates/PLAYBOOK-template.md](./templates/PLAYBOOK-template.md) | Blank `[Project]/PLAYBOOK.md` starter | Skip before finishing Skill 01 interview |
| [templates/PROOF-template.md](./templates/PROOF-template.md) | Blank `[Project]/PROOF.md` starter | Skip if project already has `PROOF.md` |
| [templates/TOOLBOX-INDEX-template.md](./templates/TOOLBOX-INDEX-template.md) | Blank `[Project]/toolbox/INDEX.md` starter | Skip if `toolbox/INDEX.md` exists |
| [templates/SUGGESTIONS-template.md](./templates/SUGGESTIONS-template.md) | Blank `[Project]/SUGGESTIONS.md` starter for ranked proposals & decision log | Skip if project already has `SUGGESTIONS.md` |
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
