# Maintain — Industry Benchmark & Framework Audit

> **Goal:** Periodically audit `Global Tools` against current AI-engineering best practices so our workflow evolves instead of fossilizing.

## When to Load
- Quarterly, after major AI tooling/SDK shifts, or when onboarding a new type of project.
- **Do NOT load** during routine feature delivery or bug fixes.

## 5-Point Benchmark Rubric
1. **Cross-Tool Instruction Standard (`AGENTS.md` / `BRAIN.md`):**
   - Root instruction files stay under 120 lines, put exact commands first, and avoid duplicating prose across tool-specific files.
2. **Progressive Disclosure (`core/` vs. `packs/`):**
   - Universal skills live in `core/` (zero project/stack names); stack- or domain-specific guides live in opt-in `packs/`.
3. **Enforce With Code, Not Prose:**
   - Critical guardrails (broken links, core purity, test isolation, line budgets) are enforced automatically by `doctor.ps1` and CI — never left as "please remember" text.
4. **Live Docs Over Stale Memory:**
   - Use version-pinned documentation tools (e.g., Context7 or official CLI `--help` / OpenAPI specs) whenever integrating external APIs or SDKs.
5. **Outside-Judge Evals:**
   - Non-deterministic AI features (chatbots, extractors, prompts) are verified by an automated eval script (`templates/eval-runner-template.py`) rather than manual eyeballing.

## Audit Output
- Run `powershell -ExecutionPolicy Bypass -File ".\Global Tools\doctor.ps1"`.
- Report gaps in a compact 5-row scorecard + at most 2 concrete upgrades to `Global Tools`.
