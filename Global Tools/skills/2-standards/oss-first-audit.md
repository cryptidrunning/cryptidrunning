# Skill 06 — Open-Source First & $0 Free-Tier Audit

**Goal:** Avoid reinventing solved problems and keep projects running on $0 free tools unless explicitly approved otherwise.

## Checklist Before Building Any New Capability
1. **Check local/global toolbox first:** Read `[Project]/toolbox/INDEX.md` and `Global Tools/MASTER-INDEX.md`.
2. **Search GitHub for open-source solutions:** Look for actively maintained, permissively licensed (MIT/Apache/BSD) libraries or reference starters before writing custom code.
3. **Check installed plugins/MCPs:** Audit connected plugins/tools in the session that already solve part of the problem.
4. **Enforce $0 Free-Tier Default:**
   - Hosting: Render Free / Cloudflare Workers Free / Hugging Face Spaces
   - Database: SQLite (dev) → Supabase Free or Neon Free Postgres (cloud)
   - Auth: Auth0 Free Tier (up to 25k MAU) or built-in OAuth 2.1
   - If a tool requires a paid tier, reject it and propose a $0 alternative.
5. **Report transparently:** State what existing OSS tool/library was reused (or why a minimal zero-dependency implementation beat adding a heavy package).
