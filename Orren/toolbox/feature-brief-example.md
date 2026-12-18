# Feature Brief: Coach Tone Dial (0–11)

- **Trigger / Signal:** Ad-hoc idea — let runners tune Orren's voice between blunt watch-style realism and upbeat trail encouragement.
- **Goal (1 sentence):** Add a 0–11 tone slider with two scales (Garmin ↔ Strava and David Goggins ↔ Andy Glaze) that shapes chat style without adding clutter.
- **GitHub Open-Source Check:** Pure prompt-injection + HTML5 `<input type="range">` — no third-party package needed.
- **Placement Rule (KISS):** Inside **Account & Setup** drawer (not needed on every visit).
- **Privacy & Free-Tier Check:** Stored in browser `localStorage`; $0 cost; zero personal health data logged.
- **Files Touched:** `src/garmin_gemini_mcp/skills.py`, `src/garmin_gemini_mcp/web_app.py`
- **Proof Checks Needed:**
  - [x] Unit tests pass in `pytest` (21/21)
  - [x] Live `/api/health` + `/api/coach` responds in <3s
  - [x] Dial persists across page reloads via `localStorage` and updates left/right labels when toggled
