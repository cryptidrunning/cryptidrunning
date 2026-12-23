# Orren Toolbox Index

Format: `file - what it's for - when not to use it`

- `verify-all.ps1` - Inner-loop verification gate: Python/AST/JS/secret lint (`ast_lint.py`), `pytest -q`, `doctor.ps1`, headless desktop/mobile UI smoke screenshots, and `.proof-receipt.json` writer (required before `git push`) - Do not use for live Render/Garmin network probes (use `verify-live.ps1` for that).
- `ast_lint.py` - Python syntax/AST check (enforcing `jwt_loader`/`jwt_saver` on `GarminPersonalAPIClient`), `node --check` on inline HTML `<script>` blocks, secret hygiene scan, and isolated smoke server helper - Usually invoked via `verify-all.ps1`.
- `verify-live.ps1` - Runs pytest, live `/api/health`, live `/api/coach` prompt check against Garmin data, and optional public HTTPS tunnel check in one command - Do not use if no local server is running (pass `-Port` only when server is up, or run `pytest` alone for offline unit tests).
- `eval_orren.py` - Outside-Judge AI eval suite verifying prompt rules, Tone Dial calibration (0-11), workout_pusher schema, and WorkoutSpec extractor - Do not use for live Garmin API network checks (use `verify-live.ps1` for that).
- `feature-brief-template.md` - Minimal 1-page feature spec covering user signal, GitHub OSS check, KISS placement, privacy, and proof checks (pair with `feature-brief-example.md`) - Do not use for 1-line typo fixes.
- `feature-brief-example.md` - Filled-in gold-standard example of `feature-brief-template.md` (Coach Tone Dial) - Do not edit as a live spec; copy `feature-brief-template.md` instead.
- `weekly-features-template.md` - Weekly prioritized checklist generated from threshold-scored anonymized user questions (pair with `weekly-features-example.md`) - Do not use for ad-hoc urgent bug fixes.
- `weekly-features-example.md` - Filled-in gold-standard example of `weekly-features-template.md` - Do not edit directly for new weeks; copy `weekly-features-template.md` instead.
