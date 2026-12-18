# Coach Orren — Garmin Connect IQ Watch Companion Starter

Starter Monkey C client (`OrrenWatchApp.mc`) for building a Garmin Connect IQ **Widget / Glance** or **Device App** that talks to your permanent Orren HTTPS backend (e.g. Render).

## Capabilities
1. **Morning / Post-Run Briefing:** `GET /api/watch/briefing` → readiness (`GREEN`/`YELLOW`/`SYNC`) + last run + ≤160-char Orren note.
2. **1-Button Live Check-In (Workout / Race):** `POST /api/watch/checkin` with `mode="workout"` or `mode="race"` → returns an ultra-short ≤140-char cue right on the watch screen (e.g., HR drift adjustment or carb/fueling reminder).
3. **1-Button Reroute / Route Guidance:** `POST /api/watch/checkin` with `mode="reroute"` + live GPS `lat`/`lon` → returns short bailout/reroute guidance on the watch plus a `phone_handoff_url`.
4. **Launch Gemini on Paired Phone:** `Communications.openWebPage("https://gemini.google.com/app", null, null)` opens Gemini right on the paired phone via Garmin Connect Mobile.
5. **1-Tap Post-Run RPE:** `POST /api/watch/rpe` (`rpe: 1–5`, `feel: fresh|normal|cooked`) feeds directly into Orren's next coaching recommendation.

## Garmin Platform Constraints to Know
- Requires a **permanent HTTPS URL** (deploy Orren to Render first via `DEPLOY.md`).
- Live mid-run web calls (`makeWebRequest`) require your **paired phone within Bluetooth range with cellular data** (Connect IQ apps cannot make standalone cellular calls unless on an LTE-enabled watch model).
- For hands-free voice on speaker/mic watches (Fenix 8, Venu 3, Forerunner 970), Garmin's built-in Phone Voice Assistant button triggers Gemini directly on your phone—and because Orren's `/mcp` server is connected to your Gemini account, voice queries automatically pull your Garmin data!
