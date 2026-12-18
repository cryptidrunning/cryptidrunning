# [PROJECT_NAME] Playbook — [Repeatable Job Name]

## 1. Purpose
[What this job accomplishes, in the user's words.]

## 2. When to use it
- **Trigger:** [What starts the job]
- **Cadence:** [Ad-hoc / daily / weekly]

## 3. Inputs
- **Workspace / Repo:** `[path or URL]`
- **Config / Secrets (env var names only — never paste secrets):** `[.env vars]`
- **External Tools / References:** `[GitHub OSS check, APIs, hosting]`

## 4. Steps
1. [One concrete action per line; reference `toolbox/...` files explicitly]
2. Check `[PROJECT]/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md`.
3. [Search GitHub OSS before building custom code]
4. [Build minimal change + isolated tests]
5. [Run `[PROJECT]/toolbox/verify.*` and all checks in `[PROJECT]/PROOF.md`]

## 5. Decisions (if X, then Y)
- **If** [condition], **then** [rule].
- **If** more than 2 Proof checks fail on pass 1, **then** stop and diagnose which Playbook step broke.

## 6. Done means
- [Concrete, verifiable finish line — zero vague adjectives]

## 7. Edge cases
- **[Known failure mode]:** [How to prevent or recover]
