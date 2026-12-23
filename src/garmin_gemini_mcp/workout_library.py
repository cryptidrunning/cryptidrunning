"""Standard running workout library templates and Garmin WorkoutSpec builder."""

from __future__ import annotations

from typing import Any

WORKOUT_TYPE_LABELS: dict[str, str] = {
    "threshold": "Threshold",
    "speed": "Speed / Intervals",
    "recovery": "Easy / Recovery",
    "heart_rate": "Heart Rate (Zone 2)",
    "progression": "Progression / Steady",
}


def compute_duration_minutes(editor: dict[str, Any]) -> int:
    """Calculate total workout duration in minutes from quick-edit parameters."""
    warmup = max(0, int(editor.get("warmup_min") or 0))
    cooldown = max(0, int(editor.get("cooldown_min") or 0))
    if editor.get("main_mode") == "steady":
        main = max(1, int(editor.get("steady_min") or 20))
    else:
        reps = max(1, int(editor.get("reps") or 1))
        rep_min = max(0.5, float(editor.get("rep_min") or 1))
        rec_min = max(0.0, float(editor.get("recovery_min") or 0))
        main = round(reps * (rep_min + rec_min))
    return int(round(warmup + main + cooldown))


def build_workout_spec_from_editor(
    title: str,
    notes: str | None,
    editor: dict[str, Any],
    *,
    sport: str = "running",
) -> dict[str, Any]:
    """Build a valid WorkoutSpec dictionary from quick-edit fields."""
    steps: list[dict[str, Any]] = []
    warmup_min = max(0, int(editor.get("warmup_min") or 0))
    cooldown_min = max(0, int(editor.get("cooldown_min") or 0))
    target_zone = editor.get("target_zone")
    zone_val = int(target_zone) if target_zone in (1, 2, 3, 4, 5, "1", "2", "3", "4", "5") else None

    def _target(z: int | None) -> dict[str, Any]:
        if z is None:
            return {"target_type": "no_target"}
        return {"target_type": "heart_rate_zone", "target_zone": z}

    if warmup_min > 0:
        steps.append(
            {
                "kind": "step",
                "step_type": "warmup",
                "end_condition": "time",
                "duration_seconds": warmup_min * 60,
                "target_type": "heart_rate_zone",
                "target_zone": 2,
            }
        )

    if editor.get("main_mode") == "steady":
        steady_min = max(1, int(editor.get("steady_min") or 20))
        steps.append(
            {
                "kind": "step",
                "step_type": "interval",
                "end_condition": "time",
                "duration_seconds": steady_min * 60,
                **_target(zone_val),
            }
        )
    else:
        reps = max(1, min(50, int(editor.get("reps") or 1)))
        rep_min = max(0.5, float(editor.get("rep_min") or 1))
        rec_min = max(0.0, float(editor.get("recovery_min") or 0))
        repeat_steps: list[dict[str, Any]] = [
            {
                "kind": "step",
                "step_type": "interval",
                "end_condition": "time",
                "duration_seconds": int(round(rep_min * 60)),
                **_target(zone_val),
            }
        ]
        if rec_min > 0:
            repeat_steps.append(
                {
                    "kind": "step",
                    "step_type": "recovery",
                    "end_condition": "time",
                    "duration_seconds": int(round(rec_min * 60)),
                    "target_type": "no_target",
                }
            )
        steps.append({"kind": "repeat", "iterations": reps, "steps": repeat_steps})

    if cooldown_min > 0:
        steps.append(
            {
                "kind": "step",
                "step_type": "cooldown",
                "end_condition": "time",
                "duration_seconds": cooldown_min * 60,
                "target_type": "heart_rate_zone",
                "target_zone": 1,
            }
        )

    if not steps:
        steps.append(
            {
                "kind": "step",
                "step_type": "interval",
                "end_condition": "time",
                "duration_seconds": 1800,
                "target_type": "heart_rate_zone",
                "target_zone": 2,
            }
        )

    spec: dict[str, Any] = {
        "name": title.strip() or "Running Workout",
        "sport": sport or "running",
        "steps": steps,
    }
    if notes and notes.strip():
        spec["description"] = notes.strip()[:500]
    return spec


def _make_template(
    item_id: str,
    title: str,
    wtype: str,
    notes: str,
    editor: dict[str, Any],
) -> dict[str, Any]:
    duration_min = compute_duration_minutes(editor)
    return {
        "id": item_id,
        "title": title,
        "type": wtype,
        "type_label": WORKOUT_TYPE_LABELS[wtype],
        "source": "standard",
        "duration_min": duration_min,
        "notes": notes,
        "sport": "running",
        "editor": dict(editor),
        "workout": build_workout_spec_from_editor(title, notes, editor),
    }


STANDARD_WORKOUT_TEMPLATES: list[dict[str, Any]] = [
    # Threshold (30 / 45 / 60 min)
    _make_template(
        "std-threshold-30",
        "Sub-Threshold 3x4 min",
        "threshold",
        "Controlled effort just below lactate threshold. Stay smooth and relaxed.",
        {"warmup_min": 8, "main_mode": "repeat", "reps": 3, "rep_min": 4, "recovery_min": 1, "target_zone": 4, "cooldown_min": 7},
    ),
    _make_template(
        "std-threshold-45",
        "Cruise Threshold 3x6 min",
        "threshold",
        "Classic Norwegian-style sub-threshold session for high aerobic yield.",
        {"warmup_min": 12, "main_mode": "repeat", "reps": 3, "rep_min": 6, "recovery_min": 2, "target_zone": 4, "cooldown_min": 9},
    ),
    _make_template(
        "std-threshold-60",
        "Extended Threshold 4x8 min",
        "threshold",
        "Sustained threshold reps for 10K to Marathon endurance.",
        {"warmup_min": 12, "main_mode": "repeat", "reps": 4, "rep_min": 8, "recovery_min": 2, "target_zone": 4, "cooldown_min": 8},
    ),
    # Speed / Intervals (30 / 45 / 60 min)
    _make_template(
        "std-speed-30",
        "Quick VO2 5x1 min",
        "speed",
        "Fast, crisp 1-minute surges to wake up leg turnover without heavy fatigue.",
        {"warmup_min": 10, "main_mode": "repeat", "reps": 5, "rep_min": 1, "recovery_min": 1, "target_zone": 5, "cooldown_min": 10},
    ),
    _make_template(
        "std-speed-45",
        "Interval Builder 6x2 min",
        "speed",
        "Strong aerobic power reps; keep recoveries easy jogs.",
        {"warmup_min": 12, "main_mode": "repeat", "reps": 6, "rep_min": 2, "recovery_min": 2, "target_zone": 5, "cooldown_min": 9},
    ),
    _make_template(
        "std-speed-60",
        "VO2 Max 5x4 min",
        "speed",
        "Sustained VO2 max intervals to lift aerobic ceiling.",
        {"warmup_min": 15, "main_mode": "repeat", "reps": 5, "rep_min": 4, "recovery_min": 2, "target_zone": 5, "cooldown_min": 15},
    ),
    # Easy / Recovery (30 / 45 / 60 min)
    _make_template(
        "std-recovery-30",
        "Shakeout Recovery 30m",
        "recovery",
        "Ultra-easy flush run. Conversational pace, keep HR low.",
        {"warmup_min": 0, "main_mode": "steady", "steady_min": 30, "target_zone": 1, "cooldown_min": 0},
    ),
    _make_template(
        "std-recovery-45",
        "Easy Aerobic Flush 45m",
        "recovery",
        "Relaxed recovery run between quality sessions.",
        {"warmup_min": 0, "main_mode": "steady", "steady_min": 45, "target_zone": 1, "cooldown_min": 0},
    ),
    _make_template(
        "std-recovery-60",
        "Easy Base Miles 60m",
        "recovery",
        "Gentle aerobic volume to build durability without stress.",
        {"warmup_min": 0, "main_mode": "steady", "steady_min": 60, "target_zone": 2, "cooldown_min": 0},
    ),
    # Heart Rate / Zone 2 (30 / 45 / 60 min)
    _make_template(
        "std-hr-30",
        "Zone 2 Aerobic 30m",
        "heart_rate",
        "Hold steady in HR Zone 2 for efficient mitochondrial stimulus.",
        {"warmup_min": 5, "main_mode": "steady", "steady_min": 20, "target_zone": 2, "cooldown_min": 5},
    ),
    _make_template(
        "std-hr-45",
        "Zone 2 Builder 45m",
        "heart_rate",
        "Consistent Zone 2 aerobic cruise. Cap effort on hills.",
        {"warmup_min": 5, "main_mode": "steady", "steady_min": 35, "target_zone": 2, "cooldown_min": 5},
    ),
    _make_template(
        "std-hr-60",
        "Zone 2 Endurance 60m",
        "heart_rate",
        "Steady Zone 2 foundation run focused on low aerobic drift.",
        {"warmup_min": 5, "main_mode": "steady", "steady_min": 50, "target_zone": 2, "cooldown_min": 5},
    ),
    # Progression / Steady (30 / 45 / 60 min)
    _make_template(
        "std-prog-30",
        "Steady Tempo 30m",
        "progression",
        "Easy warmup then controlled Zone 3 aerobic rhythm.",
        {"warmup_min": 8, "main_mode": "steady", "steady_min": 15, "target_zone": 3, "cooldown_min": 7},
    ),
    _make_template(
        "std-prog-45",
        "Steady State 45m",
        "progression",
        "Solid mid-week aerobic strength session in Zone 3.",
        {"warmup_min": 10, "main_mode": "steady", "steady_min": 25, "target_zone": 3, "cooldown_min": 10},
    ),
    _make_template(
        "std-prog-60",
        "Marathon Rhythm 60m",
        "progression",
        "Sustained Zone 3 steady block mimicking race rhythm.",
        {"warmup_min": 10, "main_mode": "steady", "steady_min": 40, "target_zone": 3, "cooldown_min": 10},
    ),
]


def get_merged_workout_library(personal_workouts: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Return standard templates combined with personally created workouts."""
    items = [dict(w) for w in STANDARD_WORKOUT_TEMPLATES]
    if personal_workouts:
        for w in personal_workouts:
            if isinstance(w, dict) and w.get("id") and w.get("title"):
                items.append({**w, "source": "personal"})
    return items
