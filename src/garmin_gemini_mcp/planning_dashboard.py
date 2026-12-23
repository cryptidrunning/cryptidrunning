"""Structured Planning Dashboard model inspired by the 6-tab coaching workbook.

Single source of truth: Daily Log holds day-by-day workouts; the 16-week Training
Schedule derives directly from Daily Log rows. Pure Python, zero DB dependencies.
"""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta, timezone
from typing import Any

DEFAULT_WINDOW_ORDER = [
    "schedule",
    "daily_log",
    "hr_zones",
    "strength",
    "fueling",
    "checklist",
]

WINDOW_META: list[dict[str, str]] = [
    {"id": "schedule", "title": "16-Week Training Schedule", "wide": "1"},
    {"id": "daily_log", "title": "Daily Log & Telemetry", "wide": "1"},
    {"id": "hr_zones", "title": "Karvonen HR Zones", "wide": "0"},
    {"id": "strength", "title": "Strength & Mobility", "wide": "0"},
    {"id": "fueling", "title": "Fueling & Hydration", "wide": "1"},
    {"id": "checklist", "title": "Race Week Checklist", "wide": "0"},
]

PHASE_BY_WEEK: dict[int, tuple[str, str]] = {
    **{w: ("Base Building", "base") for w in range(1, 5)},
    **{w: ("Strength & Threshold", "threshold") for w in range(5, 11)},
    **{w: ("Peak", "peak") for w in range(11, 14)},
    **{w: ("Taper", "taper") for w in range(14, 17)},
}

VOLUME_TIERS: list[tuple[int, int, int, int, int, int]] = [
    # (M begin, M inter, M adv, HM begin, HM inter, HM adv)
    (20, 23, 26, 17, 20, 23),
    (21, 24, 27, 18, 21, 24),
    (22, 25, 28, 19, 22, 25),
    (21, 24, 27, 17, 20, 23),
    (24, 27, 30, 19, 22, 25),
    (25, 28, 31, 20, 23, 26),
    (26, 29, 32, 21, 24, 27),
    (22, 26, 29, 18, 21, 24),
    (26, 29, 33, 21, 24, 27),
    (28, 31, 34, 22, 25, 28),
    (29, 32, 35, 23, 26, 29),
    (24, 27, 30, 19, 22, 25),
    (30, 33, 36, 24, 27, 30),
    (25, 28, 31, 20, 23, 26),
    (22, 25, 28, 18, 21, 24),
    (38, 40, 42, 25, 27, 29),
]

WEEK_TEMPLATES: list[list[str]] = [
    # Week 1
    [
        "Strength: Side Planks, Single-Leg RDLs, Step-ups, Calf Raises, Plyos, Balance",
        "Run: 45 min Easy (Z1-Z2 HR)",
        "Easy Run (3-5 mi)",
        "Run: 45 min Easy (Z1-Z2 HR)",
        "Cross-train: 45 min Bike/Row/Incline/Swim/Hike",
        "Long Run: M 8-10 mi | HM 6-7 mi",
        "REST & RECOVER",
    ],
    # Week 2
    [
        "Strength: Side Planks, Single-Leg RDLs, Step-ups, Calf Raises, Plyos, Balance",
        "Run: 45 min Easy (Z1-Z2 HR)",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: 45 min Easy + 2x30s Strides",
        "Cross-train: 45 min Bike/Row/Incline/Swim/Hike",
        "Long Run: M 9-11 mi | HM 6-8 mi",
        "REST & RECOVER",
    ],
    # Week 3
    [
        "Strength: Side Planks, Single-Leg RDLs, Step-ups, Calf Raises, Plyos, Balance",
        "Run: 50 min Easy (Z1-Z2 HR)",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: 50 min Easy + 4x30s Strides",
        "Cross-train: 45 min Bike/Row/Incline/Swim/Hike",
        "Long Run: M 10-12 mi | HM 7-9 mi",
        "REST & RECOVER",
    ],
    # Week 4 (Cutback)
    [
        "Mobility & Light Strength: Foam Roll, Yoga, Ankle Mobility, Foot Work",
        "Run: 50 min Unstructured Fartlek / Optional Timed Mile",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: 50 min Easy + 6x30s Strides (Hilly)",
        "Cross-train: Bike",
        "Long Run Cutback: M 9-11 mi | HM 5-7 mi",
        "REST & RECOVER",
    ],
    # Week 5
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: 45 min Easy (Z2) + 4x20s Strides",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: 45 min Aerobic Progression",
        "REST & RECOVER",
        "Long Run: M 12-14 mi | HM 7-9 mi",
        "REST & RECOVER",
    ],
    # Week 6
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Hill Repeats",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: Track Pyramid (400-800-1200-800-400m, 200m rec)",
        "Cross-train: Uphill Treadmill (3 mph, 12%, 30 min)",
        "Long Run Fast Finish: M 13-15 mi | HM 8-10 mi",
        "REST & RECOVER",
    ],
    # Week 7
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: 3x1 Mile Repeats @ Z4 (90s rec)",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: Norwegian 4x4 @ Z4 HR (3 min rec)",
        "Cross-train: Bike or Swim 60 min",
        "Long Run: M 14-16 mi | HM 9-11 mi",
        "REST & RECOVER",
    ],
    # Week 8 (Cutback)
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Hill Repeats",
        "Easy Run (3-5 mi)",
        "Run: Track Pyramid (400-800-1200-800-400m, 200m rec)",
        "Cross-train: Uphill Treadmill (4 mph, 12%, 30 min)",
        "Long Run Cutback: M 10-13 mi | HM 6-8 mi",
        "REST & RECOVER",
    ],
    # Week 9
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Negative Split Reversal Run",
        "Easy Run (3-5 mi)",
        "Run: Norwegian 4x4 @ Z4 HR (3 min rec)",
        "Cross-train: Bike or Swim 60 min",
        "Long Run: M 14-17 mi | HM 9-11 mi",
        "REST & RECOVER",
    ],
    # Week 10
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Hill Repeats",
        "Easy Run (3-5 mi) or Cross-train",
        "Run: Cruise 2k x 3 @ Z4 (2 min jog rec)",
        "Cross-train: Uphill Treadmill (3 mph, 12%, 30 min)",
        "Long Run: M 16-18 mi | HM 10-12 mi",
        "REST & RECOVER",
    ],
    # Week 11 (Peak)
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Tempo 2x2 mi @ MP/HMP (5 min jog rec)",
        "Easy Run (3-5 mi)",
        "Run: Tempo 2x2 mi @ MP/HMP (5 min jog rec)",
        "Cross-train: Bike or Swim 60 min",
        "Long Run: M 17-19 mi | HM 11-13 mi",
        "REST & RECOVER",
    ],
    # Week 12 (Cutback)
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Easy 7 mi (Z2) w/ 4x30s uphill strides",
        "Easy Run (3-5 mi)",
        "Run: Yasso 800s x 6",
        "Cross-train: Uphill Treadmill (4 mph, 12%, 30 min)",
        "Long Run Cutback (Race Pace Mid): M 12-14 mi | HM 7-9 mi",
        "REST & RECOVER",
    ],
    # Week 13 (Peak)
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Easy 7 mi (Z2) w/ 4x30s uphill strides",
        "Easy Run (3-5 mi)",
        "Run: 5-6 Mile Tempo @ MP/HMP",
        "Cross-train: Bike or Swim 60 min",
        "Long Run: M 18-20 mi | HM 7-9 mi",
        "REST & RECOVER",
    ],
    # Week 14 (Taper)
    [
        "Strength: Lateral Band Walk, BSS, Hindu Squats, Tibialis, Calf Raises, Lunges, Plank Rot.",
        "Run: Easy 7 mi (Z2) w/ 4x30s uphill strides",
        "Easy Run (3 mi) or Cross-train",
        "Run: Yasso 800s x 8 (equal jog rec)",
        "Cross-train: Uphill Treadmill (4 mph, 12%, 30 min)",
        "Long Run: M 13-15 mi | HM 8-10 mi",
        "REST & RECOVER",
    ],
    # Week 15 (Taper)
    [
        "Mobility & Roll (20 min); core only; review Race Week Checklist",
        "Run: Easy 7 mi (Z2) w/ 4x20s strides",
        "Core & Mobility (15 min) + Evening Yoga",
        "Easy Run 4 mi (Z2) + 4x20s Strides",
        "Cross-train: Bike or Swim 60 min",
        "Long Run: M 10-12 mi | HM 6-8 mi",
        "REST & RECOVER",
    ],
    # Week 16 (Race Week)
    [
        "Mobility & Foam Roll Only; execute Race Week Checklist",
        "Run: Easy 4 mi (Z2)",
        "Light Core / Yoga; start carb load (8g/kg BW)",
        "Easy Shakeout 2 mi (Z2) + 3x30s Strides",
        "REST & RECOVER",
        "RACE DAY - 26.2 or 13.1 Miles",
        "Celebrate! Full rest & recovery walks",
    ],
]

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def compute_karvonen_zones(rhr: int, max_hr: int) -> list[dict[str, Any]]:
    """Compute 5 Karvonen heart rate zones from resting and max HR."""
    rhr_clamped = max(30, min(110, int(rhr)))
    max_clamped = max(rhr_clamped + 40, min(230, int(max_hr)))
    hrr = max_clamped - rhr_clamped
    specs = [
        ("Zone 1", "Warm Up", 0.50, 0.60, "Active recovery and easy movement."),
        ("Zone 2", "Easy", 0.60, 0.70, "Primary aerobic engine and fat adaptation."),
        ("Zone 3", "Aerobic", 0.70, 0.80, "Tempo pace and sustainable cardiorespiratory load."),
        ("Zone 4", "Threshold", 0.80, 0.90, "Lactate threshold and high-end speed endurance."),
        ("Zone 5", "Maximum", 0.90, 1.00, "Peak anaerobic capacity and short intervals."),
    ]
    zones: list[dict[str, Any]] = []
    for z, label, lo_pct, hi_pct, purpose in specs:
        lo = round(rhr_clamped + hrr * lo_pct)
        hi = round(rhr_clamped + hrr * hi_pct)
        zones.append(
            {
                "zone": z,
                "label": label,
                "low_bpm": lo,
                "high_bpm": hi,
                "range": f"{lo}–{hi} bpm",
                "purpose": purpose,
            }
        )
    return zones


def _resolve_plan_start_monday(race_date_str: str | None) -> date:
    """Align Week 16 Saturday to the user's A-race date, or start this week's Monday."""
    if race_date_str:
        try:
            rd = date.fromisoformat(str(race_date_str)[:10])
            # Place race in week 16: go back 15 weeks, then align to that week's Monday.
            wk16_mon = rd - timedelta(days=rd.weekday())
            return wk16_mon - timedelta(weeks=15)
        except ValueError:
            pass
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=today.weekday())


def build_default_planner_state(
    *,
    race_name: str = "Goal Race",
    race_date: str | None = None,
    distance: str = "Marathon",
    rhr: int = 48,
    max_hr: int = 182,
    tier: str = "intermediate",
) -> dict[str, Any]:
    """Build the initial 6-window Planning Dashboard state seeded from user inputs."""
    start_monday = _resolve_plan_start_monday(race_date)
    daily_log: list[dict[str, Any]] = []
    for w_idx, workouts in enumerate(WEEK_TEMPLATES):
        week_num = w_idx + 1
        phase_label, phase_key = PHASE_BY_WEEK[week_num]
        for d_idx, planned in enumerate(workouts):
            day_dt = start_monday + timedelta(days=w_idx * 7 + d_idx)
            daily_log.append(
                {
                    "week": week_num,
                    "phase": phase_label,
                    "phase_key": phase_key,
                    "date": day_dt.isoformat(),
                    "day": DAY_NAMES[d_idx],
                    "planned": planned,
                    "actual_mi": None,
                    "avg_hr": None,
                    "rpe": None,
                    "temp_f": None,
                    "dew_point_f": None,
                    "rh_pct": None,
                    "fueling": "",
                    "hydration_oz": None,
                    "carb_g_hr": None,
                    "fluid_oz_hr": None,
                    "sleep": "",
                    "resting_hr": None,
                    "notes": "",
                    "coach_comments": "",
                }
            )

    strength_exercises = [
        {"exercise": "Single-Leg RDL", "sets_reps": "3x8 each leg", "load": "BW or 10-15 lb DB", "cues": "Hinge at hip, soft knee, flat back, 3s descent", "progression": "3x10 by Wk 5; +5 lb each phase", "injury_notes": "Hamstring/glute; stop if sharp pain"},
        {"exercise": "Step-Ups (lat/fwd)", "sets_reps": "3x8 each leg", "load": "BW, 6-8 in step", "cues": "Drive through heel, 3s lower, no knee cave", "progression": "3x10 by Wk 5; add light DB Wk 9", "injury_notes": "Keep knee over 2nd toe"},
        {"exercise": "Eccentric Calf Raises", "sets_reps": "3x15", "load": "BW (step edge)", "cues": "Rise on 2 legs, lower on 1 leg over 3s", "progression": "Single-leg Wk 7; add load Wk 11", "injury_notes": "Critical for Achilles/calf health"},
        {"exercise": "Lateral Band Walks", "sets_reps": "3x12 each way", "load": "Light ankle band", "cues": "Slight squat, toes forward, no hip hike", "progression": "Heavier band by Wk 7", "injury_notes": "IT band & hip abductor stability"},
        {"exercise": "Tibialis Raises", "sets_reps": "3x15", "load": "BW against wall", "cues": "Heels down, pull toes up, hold 1s", "progression": "3x20 by Wk 7; add weight Wk 11", "injury_notes": "Shin splint prevention; daily if tight"},
        {"exercise": "Planks (std/side)", "sets_reps": "3x45s", "load": "Bodyweight", "cues": "Neutral spine, brace core, steady breathing", "progression": "3x60s Wk 7; shoulder taps Wk 11", "injury_notes": "Modify to knees if form drops"},
    ]

    strength_progression = [
        {"weeks": "Wk 1-3", "sets_reps": "3x8", "notes": "BW / light load — build movement patterns"},
        {"weeks": "Wk 4 (Cutback)", "sets_reps": "2x8", "notes": "Reduce load 20% — recovery week"},
        {"weeks": "Wk 5-7", "sets_reps": "3x10", "notes": "Progressive overload"},
        {"weeks": "Wk 8 (Cutback)", "sets_reps": "2x8", "notes": "Reduce load — recovery"},
        {"weeks": "Wk 9-11", "sets_reps": "3x10-12", "notes": "Peak strength block"},
        {"weeks": "Wk 12 (Cutback)", "sets_reps": "2x8", "notes": "Reduce load — recovery"},
        {"weeks": "Wk 13-14", "sets_reps": "3x10", "notes": "Moderate load — no max efforts"},
        {"weeks": "Wk 15 (Taper)", "sets_reps": "2x8", "notes": "Reduce load 30% — maintenance only"},
        {"weeks": "Wk 16 (Race Week)", "sets_reps": "NO ST", "notes": "Complete rest from strength training"},
    ]

    fueling_daily = [
        {"day_type": "Training Days", "targets": "Carbs 55-60% | Protein 1.8 g/kg BW | Fat 25-30%", "hydration": "80-100 oz/day"},
        {"day_type": "Long Run (>14 mi)", "targets": "+400-600 kcal vs rest; familiar foods only", "hydration": "100+ oz + electrolytes"},
        {"day_type": "Rest Days", "targets": "Maintain protein; lighter carbs", "hydration": "60-80 oz/day"},
        {"day_type": "Race Week (3-4d pre)", "targets": "Carb load 8-10 g/kg BW/day; low fiber", "hydration": "Steady all day; pale yellow urine"},
    ]

    fueling_long_run = [
        {"distance": "10-12 mi", "pre": "200-300 kcal 2h pre", "first": "1 gel at mi 6 (opt)", "freq": "Every 60 min if any", "electrolytes": "1 tab opt", "post": "Carb+protein within 45 min (3:1)"},
        {"distance": "13-15 mi", "pre": "300 kcal 2h pre; banana 30m pre", "first": "Mi 3", "freq": "Every 20 min (60-90g/hr)", "electrolytes": "Every 45 min", "post": "Carb+protein + 16-24 oz within 30 min"},
        {"distance": "16-18 mi", "pre": "300-400 kcal 2h pre", "first": "Mi 3", "freq": "Every 20 min", "electrolytes": "Every 45 min", "post": "Recovery meal within 30 min"},
        {"distance": "19-20 mi", "pre": "400 kcal 2h pre; banana+toast", "first": "Mi 3", "freq": "Every 20 min", "electrolytes": "Every 45 min", "post": "Shake+carbs <20 min; meal <60 min"},
        {"distance": "RACE DAY (26.2)", "pre": "400-500 kcal 3h pre + 20 oz water", "first": "Gel at mi 3", "freq": "Mi 5, 10, 15, 20 (21 opt)", "electrolytes": "Mi 5, 10, 15, 20", "post": "Recovery drink+food <20 min"},
    ]

    fueling_products = [
        {"product": "Huma Gel", "carbs_g": 24, "sodium_mg": 245},
        {"product": "Tailwind", "carbs_g": 54, "sodium_mg": 470},
        {"product": "Tailwind High Carb", "carbs_g": 90, "sodium_mg": 680},
        {"product": "Gu Gel", "carbs_g": 21, "sodium_mg": 120},
    ]

    checklist_items = [
        {"id": "mon-reg", "group": "Monday", "text": "Confirm race registration and bib number", "done": False},
        {"id": "mon-map", "group": "Monday", "text": "Review course map and aid station locations", "done": False},
        {"id": "mon-trans", "group": "Monday", "text": "Confirm race-morning transportation and parking", "done": False},
        {"id": "tw-carb", "group": "Tue-Wed", "text": "Eat familiar carb-rich meals; avoid alcohol/high-fiber", "done": False},
        {"id": "tw-hyd", "group": "Tue-Wed", "text": "Hydrate consistently (pale yellow urine)", "done": False},
        {"id": "thu-gear", "group": "Thursday", "text": "Lay out ALL race-day gear & pin bib", "done": False},
        {"id": "thu-watch", "group": "Thursday", "text": "Charge GPS watch and HR strap", "done": False},
        {"id": "thu-sleep", "group": "Thursday", "text": "Priority sleep night: target 8 hrs", "done": False},
        {"id": "fri-rest", "group": "Friday", "text": "REST — no running; light walk/stretch only", "done": False},
        {"id": "fri-dinner", "group": "Friday", "text": "Early carb-rich dinner (6 PM) + 16 oz water", "done": False},
        {"id": "fri-alarm", "group": "Friday", "text": "Set multiple alarms (2.5-3 hrs pre-gun)", "done": False},
        {"id": "am-meal", "group": "Race Morning", "text": "Pre-race meal (400-500 kcal) + 20 oz water", "done": False},
        {"id": "am-arrive", "group": "Race Morning", "text": "Arrive 45-60 min early; dynamic warm-up", "done": False},
        {"id": "am-gel", "group": "Race Morning", "text": "Gel #1 ready in pocket/belt; confirm GPS recording", "done": False},
        {"id": "gear-shoes", "group": "Gear", "text": "Tested racing shoes (NOT brand new)", "done": False},
        {"id": "gear-gels", "group": "Gear", "text": "5 gels + 4-5 electrolyte tabs", "done": False},
        {"id": "gear-chafe", "group": "Gear", "text": "Anti-chafe / Body Glide + emergency contact card", "done": False},
    ]

    pacing_plan = [
        {"segment": "Start Easy | Miles 1-6", "target": "Z2 — run by HR and feel", "notes": "Do not chase pace early"},
        {"segment": "Build to MP | Miles 7-13", "target": "Z3", "notes": "Settle into rhythm"},
        {"segment": "Hold MP | Miles 14-20", "target": "Z3", "notes": "Stay on top of fueling"},
        {"segment": "Finish Strong | Miles 21-26.2", "target": "Effort / Z3-Z4", "notes": "Add 10-15s/mi if >65°F"},
    ]

    return {
        "meta": {
            "race_name": race_name,
            "race_date": race_date,
            "distance": distance,
            "tier": tier if tier in ("beginner", "intermediate", "advanced") else "intermediate",
            "rhr": int(rhr),
            "max_hr": int(max_hr),
            "baseline_rhr": int(rhr),
        },
        "layout": {
            "order": list(DEFAULT_WINDOW_ORDER),
            "hidden": [],
            "collapsed": [],
        },
        "daily_log": daily_log,
        "strength": {
            "exercises": strength_exercises,
            "progression": strength_progression,
            "session_structure": [
                {"phase": "Warm-Up (8-12 min)", "detail": "Dynamic: leg swings, hip circles, calf raises, walking lunges, glute bridges 2x10"},
                {"phase": "Main Work", "detail": "Exercises 1-6 in sequence; 60-90s rest between sets; 2 min between exercises"},
                {"phase": "Cool-Down (10 min)", "detail": "Static stretch: calf, hip flexor, glute, hamstring; foam roll 8-10 min"},
            ],
            "safety": [
                "STOP if sharp joint pain, bone pain, or sudden severe muscle pain.",
                "REDUCE LOAD if resting HR >5 bpm above baseline for 3+ days, fatigue >4/5, or illness.",
                "Perform tibialis raises daily if shin tightness appears.",
            ],
        },
        "fueling": {
            "daily_targets": fueling_daily,
            "long_run_protocol": fueling_long_run,
            "products": fueling_products,
            "electrolytes": [
                {"name": "Sodium", "amount": "300-500 mg/hr", "notes": "Primary — prevents hyponatremia/cramping"},
                {"name": "Potassium", "amount": "100-200 mg/hr", "notes": "Gels, bananas, sports drinks"},
                {"name": "Magnesium", "amount": "150-200 mg at dinner", "notes": "Hard days — supports recovery & sleep"},
            ],
            "gi_rules": [
                "Practice ALL race-day foods and gels in training — nothing new on race week.",
                "Avoid high-fiber foods within 24 hrs of key workouts.",
                "Avoid high-fat meals the night before long runs.",
            ],
        },
        "checklist": {
            "items": checklist_items,
            "pacing_plan": pacing_plan,
            "safety": [
                "Know medical tent locations on the course map.",
                "Walk/slow immediately for dizziness, nausea, severe cramping, or confusion.",
                "Walk/run (e.g. 60s walk / 4 min run) is smart after Mile 20 if needed.",
            ],
        },
    }


def derive_schedule_weeks(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Derive the 16-week macro schedule directly from daily_log (Single Source of Truth)."""
    daily = state.get("daily_log") or []
    weeks: dict[int, list[dict[str, Any]]] = {}
    for row in daily:
        wk = int(row.get("week") or 1)
        weeks.setdefault(wk, []).append(row)

    out: list[dict[str, Any]] = []
    for wk in sorted(weeks.keys()):
        rows = weeks[wk]
        phase_label, phase_key = PHASE_BY_WEEK.get(wk, (rows[0].get("phase", ""), rows[0].get("phase_key", "base")))
        dates_range = f"{rows[0].get('date', '')} to {rows[-1].get('date', '')}" if rows else ""
        vol = VOLUME_TIERS[wk - 1] if 1 <= wk <= len(VOLUME_TIERS) else (0, 0, 0, 0, 0, 0)
        out.append(
            {
                "week": wk,
                "phase": phase_label,
                "phase_key": phase_key,
                "dates": dates_range,
                "days": [
                    {"day": r.get("day", ""), "date": r.get("date", ""), "planned": r.get("planned", "")}
                    for r in rows
                ],
                "marathon_vol": {"beginner": vol[0], "intermediate": vol[1], "advanced": vol[2]},
                "half_vol": {"beginner": vol[3], "intermediate": vol[4], "advanced": vol[5]},
            }
        )
    return out


def compute_rhr_red_flag(state: dict[str, Any]) -> dict[str, Any]:
    """Flag if resting HR is >5 bpm above baseline for 3+ consecutive logged days."""
    baseline = float((state.get("meta") or {}).get("baseline_rhr") or (state.get("meta") or {}).get("rhr") or 0)
    if baseline <= 0:
        return {"triggered": False, "streak": 0, "message": ""}
    streak = 0
    max_streak = 0
    for row in state.get("daily_log") or []:
        rhr = row.get("resting_hr")
        if rhr is None:
            continue
        if float(rhr) > baseline + 5:
            streak += 1
            if streak > max_streak:
                max_streak = streak
        else:
            streak = 0
    if max_streak >= 3:
        return {
            "triggered": True,
            "streak": max_streak,
            "message": (
                f"Resting HR >5 bpm above baseline ({int(baseline)} bpm) for {max_streak} consecutive "
                "logged days — reduce weekly volume 20-30%, skip intensity, and prioritize sleep/nutrition."
            ),
        }
    return {"triggered": False, "streak": max_streak, "message": ""}


def merge_activities_into_daily_log(
    state: dict[str, Any],
    activities: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Return a copy of state with matching Garmin/Sample activities overlaid into Daily Log."""
    merged = copy.deepcopy(state)
    if not activities:
        return merged
    by_date: dict[str, list[dict[str, Any]]] = {}
    for act in activities:
        if not isinstance(act, dict):
            continue
        d_str = str(act.get("startTimeLocal") or "")[:10]
        if not d_str:
            continue
        by_date.setdefault(d_str, []).append(act)

    for row in merged.get("daily_log") or []:
        acts = by_date.get(str(row.get("date") or ""))
        if not acts:
            continue
        total_m = sum(float(a.get("distance") or 0.0) for a in acts)
        if row.get("actual_mi") is None and total_m > 0:
            row["actual_mi"] = round(total_m / 1609.344, 2)
        hrs = [float(a["averageHR"]) for a in acts if a.get("averageHR")]
        if row.get("avg_hr") is None and hrs:
            row["avg_hr"] = int(round(sum(hrs) / len(hrs)))
    return merged


def apply_plan_patch(state: dict[str, Any], patch: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Safely apply a validated patch dict to a planner state copy.

    Supported patch keys:
      - meta: {rhr?, max_hr?, tier?, race_name?, race_date?, distance?, baseline_rhr?}
      - layout: {order?, hidden?, collapsed?}
      - daily_updates: [{date, planned?, actual_mi?, avg_hr?, rpe?, fueling?, hydration_oz?,
                         sleep?, resting_hr?, notes?, coach_comments?}]
      - checklist_updates: [{id, done}]
    """
    updated = copy.deepcopy(state)
    applied: list[str] = []

    meta_patch = patch.get("meta")
    if isinstance(meta_patch, dict):
        meta = updated.setdefault("meta", {})
        for k in ("race_name", "race_date", "distance", "tier"):
            if k in meta_patch and meta_patch[k] is not None:
                val = str(meta_patch[k]).strip()
                if k == "tier" and val not in ("beginner", "intermediate", "advanced"):
                    continue
                meta[k] = val
                applied.append(f"meta.{k}")
        for k in ("rhr", "max_hr", "baseline_rhr"):
            if k in meta_patch and meta_patch[k] is not None:
                try:
                    meta[k] = max(30, min(230, int(meta_patch[k])))
                    applied.append(f"meta.{k}")
                except (TypeError, ValueError):
                    pass

    layout_patch = patch.get("layout")
    if isinstance(layout_patch, dict):
        layout = updated.setdefault("layout", {"order": list(DEFAULT_WINDOW_ORDER), "hidden": [], "collapsed": []})
        valid_ids = set(DEFAULT_WINDOW_ORDER)
        if isinstance(layout_patch.get("order"), list):
            seen: list[str] = []
            for wid in layout_patch["order"]:
                if wid in valid_ids and wid not in seen:
                    seen.append(wid)
            for wid in DEFAULT_WINDOW_ORDER:
                if wid not in seen:
                    seen.append(wid)
            layout["order"] = seen
            applied.append("layout.order")
        for key in ("hidden", "collapsed"):
            if isinstance(layout_patch.get(key), list):
                layout[key] = [w for w in layout_patch[key] if w in valid_ids]
                applied.append(f"layout.{key}")

    daily_updates = patch.get("daily_updates")
    if isinstance(daily_updates, list):
        by_date = {str(r.get("date")): r for r in updated.get("daily_log") or []}
        str_fields = ("planned", "fueling", "sleep", "notes", "coach_comments")
        num_fields = ("actual_mi", "avg_hr", "rpe", "temp_f", "dew_point_f", "rh_pct", "hydration_oz", "carb_g_hr", "fluid_oz_hr", "resting_hr")
        for upd in daily_updates:
            if not isinstance(upd, dict):
                continue
            target = by_date.get(str(upd.get("date") or ""))
            if target is None:
                continue
            for sf in str_fields:
                if sf in upd and upd[sf] is not None:
                    target[sf] = str(upd[sf]).strip()
                    applied.append(f"daily.{upd['date']}.{sf}")
            for nf in num_fields:
                if nf in upd:
                    if upd[nf] in (None, ""):
                        target[nf] = None
                    else:
                        try:
                            target[nf] = float(upd[nf]) if nf in ("actual_mi", "hydration_oz") else int(round(float(upd[nf])))
                        except (TypeError, ValueError):
                            continue
                    applied.append(f"daily.{upd['date']}.{nf}")

    checklist_updates = patch.get("checklist_updates")
    if isinstance(checklist_updates, list):
        items_by_id = {str(it.get("id")): it for it in (updated.get("checklist") or {}).get("items") or []}
        for upd in checklist_updates:
            if not isinstance(upd, dict):
                continue
            item = items_by_id.get(str(upd.get("id") or ""))
            if item is not None and "done" in upd:
                item["done"] = bool(upd["done"])
                applied.append(f"checklist.{upd['id']}")

    return updated, applied
