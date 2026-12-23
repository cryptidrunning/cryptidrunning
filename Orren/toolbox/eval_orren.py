"""Coach Orren Outside-Judge Eval Suite.

Verifies Coach Orren's prompt assembly, Tone Dial calibration (0-11), skill instructions,
and ```garmin-workout structured workout extraction without requiring live API calls.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from garmin_gemini_mcp.skills import build_coach_prompt  # noqa: E402
from garmin_gemini_mcp.web_app import _extract_workout_specs  # noqa: E402


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    # 1. Default tone prompt enforces concise, factual, science-based coaching (not overly wordy)
    p_default = build_coach_prompt("How was my week?", skill_id="weekly_checkin")
    checks.append((
        "prompt_concise_factual_rules",
        ("concise" in p_default.lower() or "succinct" in p_default.lower()) and "hrv" in p_default.lower(),
        "Default weekly_checkin prompt enforces concise factual tone and HRV context",
    ))

    # 2. Tone Dial 0/11 (Goggins) vs 11/11 (Andy Glaze) produce distinct voice instructions
    p_goggins = build_coach_prompt("Push me", tone_mode="legends", tone_level=0)
    p_glaze = build_coach_prompt("Cheer me on", tone_mode="legends", tone_level=11)
    checks.append((
        "tone_dial_legends_distinct",
        ("goggins" in p_goggins.lower() and "andy glaze" in p_glaze.lower() and p_goggins != p_glaze),
        "Tone Dial 0/11 (Goggins) and 11/11 (Andy Glaze) inject distinct voice personas",
    ))

    # 3. workout_pusher skill includes ```garmin-workout schema so Web UI gets 1-click Preview & Push
    p_workout = build_coach_prompt("Build Wednesday threshold", skill_id="workout_pusher")
    checks.append((
        "workout_pusher_emits_schema",
        "```garmin-workout" in p_workout and "heart_rate_range" in p_workout,
        "workout_pusher skill instructs model to emit valid ```garmin-workout JSON",
    ))

    # 4. Structured workout extractor strips raw JSON fence and validates WorkoutSpec cleanly
    sample_reply = (
        "Run 3x6min sub-threshold at 158-164 bpm.\n"
        "```garmin-workout\n"
        '{"schedule_date":"2026-12-23","name":"Sub-Threshold 3x6min","sport":"running","steps":['
        '{"kind":"step","step_type":"warmup","end_condition":"time","duration_seconds":900,"target_type":"no_target"},'
        '{"kind":"repeat","iterations":3,"steps":['
        '{"kind":"step","step_type":"interval","end_condition":"time","duration_seconds":360,"target_type":"heart_rate_range","target_min":158,"target_max":164},'
        '{"kind":"step","step_type":"recovery","end_condition":"time","duration_seconds":90,"target_type":"no_target"}'
        "]}]}\n```"
    )
    clean_text, workouts = _extract_workout_specs(sample_reply)
    checks.append((
        "workout_extractor_clean_and_valid",
        "```garmin-workout" not in clean_text and len(workouts) == 1 and workouts[0]["workout"]["name"] == "Sub-Threshold 3x6min",
        "Extractor removes raw JSON from chat text and produces validated WorkoutSpec",
    ))

    # 5. Malformed workout block does not crash extractor
    bad_text, bad_workouts = _extract_workout_specs("Here is a workout:\n```garmin-workout\n{not json}\n```")
    checks.append((
        "workout_extractor_handles_malformed",
        len(bad_workouts) == 0 and "Here is a workout" in bad_text,
        "Malformed workout JSON fails safely without crashing chat",
    ))

    failed = 0
    for name, ok, desc in checks:
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"{status} [{name}]: {desc}")
    print(f"\nOrren Evals: {len(checks) - failed}/{len(checks)} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
