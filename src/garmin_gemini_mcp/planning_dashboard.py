"""Structured Planning Dashboard model for Orren Training HQ ('/planner').

Single source of truth: Daily Log holds day-by-day workouts; the 16-week Training
Schedule derives directly from Daily Log rows. Pure Python, zero DB dependencies.
"""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta, timezone
import re
from statistics import median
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
    {"id": "hr_zones", "title": "Karvonen Heart Rate Zones", "wide": "0"},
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
    # (Marathon begin, inter, adv, Half Marathon begin, inter, adv)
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

STRENGTH_BASE = (
    "Strength: Side Planks, Single-Leg Romanian Deadlifts, Step-Ups, Calf Raises, "
    "Plyometrics, and Balance Drills"
)
STRENGTH_BUILD = (
    "Strength: Lateral Band Walks, Bulgarian Split Squats, Hindu Squats, Tibialis Raises, "
    "Calf Raises, Lunges, and Plank Rotations"
)

WEEK_TEMPLATES: list[list[str]] = [
    # Week 1
    [
        STRENGTH_BASE,
        "Easy Run: 45 minutes (Zone 1–2 Heart Rate)",
        "Easy Run: 3–5 miles",
        "Easy Run: 45 minutes (Zone 1–2 Heart Rate)",
        "Cross-Training: 45 minutes Bike, Row, Incline Walk, Swim, or Hike",
        "Long Run: Marathon 8–10 miles | Half Marathon 6–7 miles",
        "Rest & Recovery",
    ],
    # Week 2
    [
        STRENGTH_BASE,
        "Easy Run: 45 minutes (Zone 1–2 Heart Rate)",
        "Easy Run: 3–5 miles or Cross-Training",
        "Easy Run: 45 minutes plus 2 × 30-second Strides",
        "Cross-Training: 45 minutes Bike, Row, Incline Walk, Swim, or Hike",
        "Long Run: Marathon 9–11 miles | Half Marathon 6–8 miles",
        "Rest & Recovery",
    ],
    # Week 3
    [
        STRENGTH_BASE,
        "Easy Run: 50 minutes (Zone 1–2 Heart Rate)",
        "Easy Run: 3–5 miles or Cross-Training",
        "Easy Run: 50 minutes plus 4 × 30-second Strides",
        "Cross-Training: 45 minutes Bike, Row, Incline Walk, Swim, or Hike",
        "Long Run: Marathon 10–12 miles | Half Marathon 7–9 miles",
        "Rest & Recovery",
    ],
    # Week 4 (Cutback)
    [
        "Mobility & Light Strength: Foam Rolling, Yoga, Ankle Mobility, and Foot Work",
        "Quality Run: 50-minute Unstructured Fartlek or Optional Timed Mile",
        "Easy Run: 3–5 miles or Cross-Training",
        "Easy Run: 50 minutes plus 6 × 30-second Hill Strides",
        "Cross-Training: Easy Cycling",
        "Long Run (Cutback): Marathon 9–11 miles | Half Marathon 5–7 miles",
        "Rest & Recovery",
    ],
    # Week 5
    [
        STRENGTH_BUILD,
        "Easy Run: 45 minutes (Zone 2) plus 4 × 20-second Strides",
        "Easy Run: 3–5 miles or Cross-Training",
        "Quality Run: 45-minute Aerobic Progression",
        "Rest & Recovery",
        "Long Run: Marathon 12–14 miles | Half Marathon 7–9 miles",
        "Rest & Recovery",
    ],
    # Week 6
    [
        STRENGTH_BUILD,
        "Quality Run: Hill Repeats",
        "Easy Run: 3–5 miles or Cross-Training",
        "Quality Run: Track Pyramid (400–800–1200–800–400 meters, 200-meter jog recovery)",
        "Cross-Training: Uphill Treadmill Walk (3 mph at 12% incline for 30 minutes)",
        "Long Run (Fast Finish): Marathon 13–15 miles | Half Marathon 8–10 miles",
        "Rest & Recovery",
    ],
    # Week 7
    [
        STRENGTH_BUILD,
        "Quality Run: 3 × 1-Mile Repeats at Zone 4 (90-second recovery)",
        "Easy Run: 3–5 miles or Cross-Training",
        "Quality Run: Norwegian 4 × 4 Intervals at Zone 4 Heart Rate (3-minute recovery)",
        "Cross-Training: 60 minutes Cycling or Swimming",
        "Long Run: Marathon 14–16 miles | Half Marathon 9–11 miles",
        "Rest & Recovery",
    ],
    # Week 8 (Cutback)
    [
        STRENGTH_BUILD,
        "Quality Run: Hill Repeats",
        "Easy Run: 3–5 miles",
        "Quality Run: Track Pyramid (400–800–1200–800–400 meters, 200-meter jog recovery)",
        "Cross-Training: Uphill Treadmill Walk (4 mph at 12% incline for 30 minutes)",
        "Long Run (Cutback): Marathon 10–13 miles | Half Marathon 6–8 miles",
        "Rest & Recovery",
    ],
    # Week 9
    [
        STRENGTH_BUILD,
        "Quality Run: Negative Split Reversal Run",
        "Easy Run: 3–5 miles",
        "Quality Run: Norwegian 4 × 4 Intervals at Zone 4 Heart Rate (3-minute recovery)",
        "Cross-Training: 60 minutes Cycling or Swimming",
        "Long Run: Marathon 14–17 miles | Half Marathon 9–11 miles",
        "Rest & Recovery",
    ],
    # Week 10
    [
        STRENGTH_BUILD,
        "Quality Run: Hill Repeats",
        "Easy Run: 3–5 miles or Cross-Training",
        "Quality Run: Cruise 3 × 2-Kilometer Intervals at Zone 4 (2-minute jog recovery)",
        "Cross-Training: Uphill Treadmill Walk (3 mph at 12% incline for 30 minutes)",
        "Long Run: Marathon 16–18 miles | Half Marathon 10–12 miles",
        "Rest & Recovery",
    ],
    # Week 11 (Peak)
    [
        STRENGTH_BUILD,
        "Quality Run: Tempo 2 × 2 miles at Marathon / Half Marathon Pace (5-minute jog recovery)",
        "Easy Run: 3–5 miles",
        "Quality Run: Tempo 2 × 2 miles at Marathon / Half Marathon Pace (5-minute jog recovery)",
        "Cross-Training: 60 minutes Cycling or Swimming",
        "Long Run: Marathon 17–19 miles | Half Marathon 11–13 miles",
        "Rest & Recovery",
    ],
    # Week 12 (Cutback)
    [
        STRENGTH_BUILD,
        "Easy Run: 7 miles (Zone 2) with 4 × 30-second Uphill Strides",
        "Easy Run: 3–5 miles",
        "Quality Run: 6 × Yasso 800-meter Repeats",
        "Cross-Training: Uphill Treadmill Walk (4 mph at 12% incline for 30 minutes)",
        "Long Run (Cutback, Race Pace Middle): Marathon 12–14 miles | Half Marathon 7–9 miles",
        "Rest & Recovery",
    ],
    # Week 13 (Peak)
    [
        STRENGTH_BUILD,
        "Easy Run: 7 miles (Zone 2) with 4 × 30-second Uphill Strides",
        "Easy Run: 3–5 miles",
        "Quality Run: 5–6 Mile Tempo at Marathon / Half Marathon Pace",
        "Cross-Training: 60 minutes Cycling or Swimming",
        "Long Run: Marathon 18–20 miles | Half Marathon 7–9 miles",
        "Rest & Recovery",
    ],
    # Week 14 (Taper)
    [
        STRENGTH_BUILD,
        "Easy Run: 7 miles (Zone 2) with 4 × 30-second Uphill Strides",
        "Easy Run: 3 miles or Cross-Training",
        "Quality Run: 8 × Yasso 800-meter Repeats (equal jog recovery)",
        "Cross-Training: Uphill Treadmill Walk (4 mph at 12% incline for 30 minutes)",
        "Long Run: Marathon 13–15 miles | Half Marathon 8–10 miles",
        "Rest & Recovery",
    ],
    # Week 15 (Taper)
    [
        "Mobility & Foam Rolling (20 minutes): core only; review Race Week Checklist",
        "Easy Run: 7 miles (Zone 2) with 4 × 20-second Strides",
        "Core & Mobility (15 minutes) plus Evening Yoga",
        "Easy Run: 4 miles (Zone 2) plus 4 × 20-second Strides",
        "Cross-Training: 60 minutes Cycling or Swimming",
        "Long Run: Marathon 10–12 miles | Half Marathon 6–8 miles",
        "Rest & Recovery",
    ],
    # Week 16 (Race Week)
    [
        "Mobility & Foam Rolling Only: execute Race Week Checklist",
        "Easy Run: 4 miles (Zone 2)",
        "Light Core & Yoga: start carbohydrate loading (8 grams per kilogram of body weight)",
        "Easy Shakeout Run: 2 miles (Zone 2) plus 3 × 30-second Strides",
        "Rest & Recovery",
        "RACE DAY — 26.2 or 13.1 Miles",
        "Celebrate! Full rest & gentle recovery walks",
    ],
]

DAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

CATEGORY_LABELS: dict[str, str] = {
    "easy": "Easy Run",
    "quality": "Quality Session",
    "long": "Long Run",
    "strength": "Strength & Mobility",
    "cross": "Cross-Training",
    "rest": "Rest & Recovery",
    "race": "Race Day",
}

_DISTANCE_RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:[-–]\s*(\d+(?:\.\d+)?))?\s*miles?\b", re.IGNORECASE)
_MINUTES_RE = re.compile(r"(\d+)\s*[-\s]?minutes?\b|\b(\d+)\s*min\b", re.IGNORECASE)
_MARATHON_DIST_RE = re.compile(r"\bMarathon\s+(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*miles?\b", re.IGNORECASE)
_HALF_DIST_RE = re.compile(r"\bHalf\s+Marathon\s+(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*miles?\b", re.IGNORECASE)
_LEGACY_M_RE = re.compile(r"\bM\s+(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*mi\b", re.IGNORECASE)
_LEGACY_HM_RE = re.compile(r"\bHM\s+(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*mi\b", re.IGNORECASE)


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


def _format_pace_mmss(seconds_per_mile: float) -> str:
    total = max(1, int(round(seconds_per_mile)))
    mins, secs = divmod(total, 60)
    return f"{mins}:{secs:02d}"


def derive_pace_hints(activities: list[dict[str, Any]] | None) -> dict[str, str]:
    """Derive plain-English Easy, Marathon, and Threshold pace hints from running history."""
    if not activities:
        return {}
    paces_sec_per_mi: list[float] = []
    for act in activities:
        if not isinstance(act, dict):
            continue
        act_type = act.get("activityType")
        type_key = ""
        if isinstance(act_type, dict):
            type_key = str(act_type.get("typeKey") or "").lower()
        elif isinstance(act_type, str):
            type_key = act_type.lower()
        if type_key and "run" not in type_key:
            continue
        try:
            speed_mps = float(act.get("averageSpeed") or 0.0)
        except (TypeError, ValueError):
            continue
        if speed_mps <= 0:
            continue
        sec_per_mi = 1609.344 / speed_mps
        if 240.0 <= sec_per_mi <= 1200.0:
            paces_sec_per_mi.append(sec_per_mi)
    if not paces_sec_per_mi:
        return {}
    base = float(median(paces_sec_per_mi))
    return {
        "easy": f"{_format_pace_mmss(base * 1.06)}–{_format_pace_mmss(base * 1.14)} per mile",
        "marathon": f"{_format_pace_mmss(base * 0.94)}–{_format_pace_mmss(base * 1.00)} per mile",
        "threshold": f"{_format_pace_mmss(base * 0.85)}–{_format_pace_mmss(base * 0.90)} per mile",
    }


def _extract_workout_duration_or_distance(
    planned: str,
    category: str,
    distance: str,
) -> tuple[float | None, float | None]:
    """Return (duration_seconds, distance_meters) extracted from planned workout text."""
    is_half = "half" in str(distance or "").lower()
    if category == "race":
        return None, (21097.5 if is_half else 42195.0)

    # Prefer explicit distance-specific range for Long Runs
    if is_half:
        m = _HALF_DIST_RE.search(planned) or _LEGACY_HM_RE.search(planned)
    else:
        m = _MARATHON_DIST_RE.search(planned) or _LEGACY_M_RE.search(planned)
    if m:
        hi = float(m.group(2) or m.group(1))
        lo = float(m.group(1))
        miles = (lo + hi) / 2.0
        return None, round(miles * 1609.344, 1)

    min_match = _MINUTES_RE.search(planned)
    if min_match:
        mins = float(min_match.group(1) or min_match.group(2))
        if mins > 0:
            return mins * 60.0, None

    dist_match = _DISTANCE_RANGE_RE.search(planned)
    if dist_match:
        lo = float(dist_match.group(1))
        hi = float(dist_match.group(2) or lo)
        miles = (lo + hi) / 2.0
        if miles > 0:
            return None, round(miles * 1609.344, 1)

    defaults = {
        "easy": (2700.0, None),
        "quality": (1800.0, None),
        "long": (5400.0, None),
        "cross": (2700.0, None),
        "strength": (1800.0, None),
    }
    return defaults.get(category, (2700.0, None))


def _build_garmin_workout(
    *,
    planned: str,
    category: str,
    category_label: str,
    distance: str,
    hr_low: int | None,
    hr_high: int | None,
    easy_low: int | None,
    easy_high: int | None,
) -> dict[str, Any] | None:
    """Build a valid WorkoutSpec dict for Garmin Connect push, or None for rest days."""
    if category == "rest":
        return None

    sport_map = {
        "easy": "running",
        "quality": "running",
        "long": "running",
        "race": "running",
        "cross": "cycling",
        "strength": "strength_training",
    }
    sport = sport_map.get(category, "running")
    dur_s, dist_m = _extract_workout_duration_or_distance(planned, category, distance)

    short_title = planned.split(":", 1)[1].strip() if ":" in planned else planned.strip()
    if len(short_title) > 58:
        short_title = short_title[:55].rstrip() + "..."
    name = f"Orren {category_label}: {short_title}"[:95]

    def _step(
        step_type: str,
        description: str,
        *,
        duration_seconds: float | None = None,
        distance_meters: float | None = None,
        lo_bpm: int | None = None,
        hi_bpm: int | None = None,
    ) -> dict[str, Any]:
        s: dict[str, Any] = {
            "kind": "step",
            "step_type": step_type,
            "description": description[:120],
        }
        if distance_meters is not None and distance_meters > 0:
            s["end_condition"] = "distance"
            s["distance_meters"] = float(distance_meters)
        else:
            s["end_condition"] = "time"
            s["duration_seconds"] = float(duration_seconds if duration_seconds and duration_seconds > 0 else 1800.0)
        if sport != "strength_training" and lo_bpm is not None and hi_bpm is not None and lo_bpm <= hi_bpm:
            s["target_type"] = "heart_rate_range"
            s["target_min"] = float(lo_bpm)
            s["target_max"] = float(hi_bpm)
        else:
            s["target_type"] = "no_target"
        return s

    if category == "quality":
        steps = [
            _step("warmup", "Easy aerobic warm-up", duration_seconds=600.0, lo_bpm=easy_low, hi_bpm=easy_high),
            _step("interval", planned, duration_seconds=dur_s, distance_meters=dist_m, lo_bpm=hr_low, hi_bpm=hr_high),
            _step("cooldown", "Easy cool-down jog", duration_seconds=600.0, lo_bpm=easy_low, hi_bpm=easy_high),
        ]
    elif category == "long":
        steps = [
            _step("interval", planned, duration_seconds=dur_s, distance_meters=dist_m, lo_bpm=hr_low, hi_bpm=hr_high),
        ]
    elif category == "race":
        steps = [
            _step("interval", planned, duration_seconds=None, distance_meters=dist_m, lo_bpm=hr_low, hi_bpm=hr_high),
        ]
    elif category == "strength":
        steps = [
            _step("warmup", "Dynamic mobility warm-up", duration_seconds=480.0),
            _step("interval", planned, duration_seconds=dur_s),
            _step("cooldown", "Static stretching and foam rolling", duration_seconds=480.0),
        ]
    else:
        steps = [
            _step("interval", planned, duration_seconds=dur_s, distance_meters=dist_m, lo_bpm=hr_low, hi_bpm=hr_high),
        ]

    return {
        "name": name,
        "sport": sport,
        "description": planned[:500],
        "steps": steps,
    }


def classify_workout_day(
    planned: str,
    hr_zones: list[dict[str, Any]] | None = None,
    distance: str = "Marathon",
    pace_hints: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Classify a planned workout and attach live HR, pace, and Garmin WorkoutSpec targets."""
    text = str(planned or "").strip()
    low = text.lower()

    if "race day" in low:
        category = "race"
    elif "rest & recover" in low or "celebrate" in low or low == "rest":
        category = "rest"
    elif (
        low.startswith("strength")
        or low.startswith("mobility")
        or low.startswith("core & mobility")
        or low.startswith("light core")
    ):
        category = "strength"
    elif low.startswith("cross-train"):
        category = "cross"
    elif "long run" in low:
        category = "long"
    elif any(
        kw in low
        for kw in (
            "hill",
            "pyramid",
            "repeats",
            "norwegian",
            "tempo",
            "yasso",
            "cruise",
            "progression",
            "fartlek",
            "negative split",
        )
    ):
        category = "quality"
    else:
        category = "easy"

    category_label = CATEGORY_LABELS[category]
    zones_ok = isinstance(hr_zones, list) and len(hr_zones) >= 5
    easy_low = int(hr_zones[0]["low_bpm"]) if zones_ok else None
    easy_high = int(hr_zones[1]["high_bpm"]) if zones_ok else None

    hr_low: int | None = None
    hr_high: int | None = None
    hr_target = "Recovery / No heart-rate target"

    if category in ("strength", "rest"):
        hr_target = "Recovery / No heart-rate target"
    else:
        if "zone 1–2" in low or "zone 1-2" in low or "z1-z2" in low:
            z_label = "Zone 1–2"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[0]["low_bpm"]), int(hr_zones[1]["high_bpm"])
        elif "zone 4" in low or "z4" in low:
            z_label = "Zone 4"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[3]["low_bpm"]), int(hr_zones[3]["high_bpm"])
        elif (
            "tempo" in low
            or "marathon pace" in low
            or "half marathon pace" in low
            or "marathon / half marathon pace" in low
            or "mp/hmp" in low
        ):
            z_label = "Zone 3–4"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[2]["low_bpm"]), int(hr_zones[3]["high_bpm"])
        elif "zone 3" in low or "z3" in low:
            z_label = "Zone 3"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[2]["low_bpm"]), int(hr_zones[2]["high_bpm"])
        elif "zone 2" in low or "z2" in low:
            z_label = "Zone 2"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[1]["low_bpm"]), int(hr_zones[1]["high_bpm"])
        elif category in ("easy", "long"):
            z_label = "Zone 2"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[1]["low_bpm"]), int(hr_zones[1]["high_bpm"])
        elif category == "quality":
            z_label = "Zone 4"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[3]["low_bpm"]), int(hr_zones[3]["high_bpm"])
        elif category == "race":
            z_label = "Zone 2–3"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[1]["low_bpm"]), int(hr_zones[2]["high_bpm"])
        else:
            z_label = "Zone 1–2"
            if zones_ok:
                hr_low, hr_high = int(hr_zones[0]["low_bpm"]), int(hr_zones[1]["high_bpm"])

        if hr_low is not None and hr_high is not None:
            hr_target = f"{z_label} ({hr_low}–{hr_high} bpm)"
        else:
            hr_target = z_label

    hints = pace_hints or {}
    if category == "easy":
        pace_target = hints.get("easy") or "Conversational effort (able to speak in full sentences)"
    elif category == "long":
        base_lr = hints.get("easy") or "Steady aerobic effort; keep the first half relaxed"
        if "fast finish" in low or "race pace" in low:
            mp = hints.get("marathon")
            pace_target = f"{base_lr}; finish near {mp}" if mp else f"{base_lr}; finish at steady race effort"
        else:
            pace_target = base_lr
    elif category == "quality":
        if "tempo" in low or "marathon" in low or "half marathon" in low or "mp/hmp" in low:
            pace_target = hints.get("marathon") or "Controlled comfortably hard race-pace effort"
        else:
            pace_target = hints.get("threshold") or "Strong threshold effort (brief phrases only)"
    elif category == "race":
        pace_target = hints.get("marathon") or "Even, patient goal race pace"
    elif category == "cross":
        pace_target = "Low-impact steady aerobic effort"
    elif category == "strength":
        pace_target = "Controlled movement quality; rest 60–90 seconds between sets"
    else:
        pace_target = "Full recovery — optional gentle walk or light stretching"

    garmin_workout = _build_garmin_workout(
        planned=text,
        category=category,
        category_label=category_label,
        distance=distance,
        hr_low=hr_low,
        hr_high=hr_high,
        easy_low=easy_low,
        easy_high=easy_high,
    )

    return {
        "category": category,
        "category_label": category_label,
        "hr_target": hr_target,
        "pace_target": pace_target,
        "garmin_workout": garmin_workout,
    }


def build_command_strip_summary(
    state: dict[str, Any],
    schedule_weeks: list[dict[str, Any]],
    hr_zones: list[dict[str, Any]],
    red_flag: dict[str, Any],
    *,
    today_iso: str | None = None,
    debrief: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build top-of-page Command Strip telemetry summary for Orren Training HQ."""
    meta = state.get("meta") or {}
    race_name = str(meta.get("race_name") or "Goal Race")
    race_date_raw = meta.get("race_date")
    race_date_str = str(race_date_raw)[:10] if race_date_raw else None
    distance = str(meta.get("distance") or "Marathon")
    tier = str(meta.get("tier") or "intermediate")
    if tier not in ("beginner", "intermediate", "advanced"):
        tier = "intermediate"

    today_str = today_iso or datetime.now(timezone.utc).date().isoformat()
    try:
        today_dt = date.fromisoformat(today_str[:10])
    except ValueError:
        today_dt = datetime.now(timezone.utc).date()
        today_str = today_dt.isoformat()

    days_to_race: int | None = None
    countdown_label = "Add a race date"
    if race_date_str:
        try:
            rd = date.fromisoformat(race_date_str)
            days_to_race = (rd - today_dt).days
            if days_to_race > 1:
                countdown_label = f"{days_to_race} days to race"
            elif days_to_race == 1:
                countdown_label = "1 day to race"
            elif days_to_race == 0:
                countdown_label = "Race Day!"
            else:
                countdown_label = "Race completed"
        except ValueError:
            days_to_race = None
            countdown_label = "Add a race date"

    daily_log = state.get("daily_log") or []
    today_row = next((r for r in daily_log if str(r.get("date") or "") == today_str), None)
    if today_row is not None:
        current_week = int(today_row.get("week") or 1)
    elif daily_log:
        first_date = str(daily_log[0].get("date") or "")
        last_date = str(daily_log[-1].get("date") or "")
        if first_date and today_str < first_date:
            current_week = int(daily_log[0].get("week") or 1)
        elif last_date and today_str > last_date:
            current_week = int(daily_log[-1].get("week") or 16)
        else:
            current_week = 1
        today_row = next((r for r in daily_log if int(r.get("week") or 1) == current_week), daily_log[0])
    else:
        current_week = 1

    phase_label, phase_key = PHASE_BY_WEEK.get(current_week, ("Base Building", "base"))
    wk_obj = next((w for w in schedule_weeks if int(w.get("week") or 0) == current_week), None)
    if wk_obj:
        phase_label = str(wk_obj.get("phase") or phase_label)
        phase_key = str(wk_obj.get("phase_key") or phase_key)
        vol_map = wk_obj.get("half_vol") if "half" in distance.lower() else wk_obj.get("marathon_vol")
        weekly_target = int((vol_map or {}).get(tier) or 0)
    else:
        weekly_target = 0

    weekly_actual = 0.0
    for row in daily_log:
        if int(row.get("week") or 0) == current_week and row.get("actual_mi") is not None:
            try:
                weekly_actual += float(row["actual_mi"])
            except (TypeError, ValueError):
                pass
    weekly_actual = round(weekly_actual, 1)
    weekly_volume_pct = min(100, max(0, round((weekly_actual / weekly_target) * 100))) if weekly_target > 0 else 0

    resting_hr = int(meta.get("rhr") or 48)
    if red_flag.get("triggered"):
        readiness_status = "RED"
        readiness_label = "Resting heart rate elevated 3+ days — reduce volume 20–30%"
    elif isinstance(debrief, dict) and debrief.get("readiness_status"):
        readiness_status = str(debrief["readiness_status"]).upper()
        readiness_label = str(debrief.get("recovery_summary") or debrief.get("next_step") or "Synced from recovery data")
    else:
        readiness_status = "READY"
        readiness_label = f"Baseline resting heart rate {resting_hr} bpm"

    today_workout: dict[str, Any] | None = None
    if today_row is not None:
        if today_row.get("category") and today_row.get("hr_target"):
            today_workout = {
                "date": today_row.get("date"),
                "day": today_row.get("day"),
                "week": today_row.get("week"),
                "planned": today_row.get("planned"),
                "category": today_row.get("category"),
                "category_label": today_row.get("category_label") or CATEGORY_LABELS.get(today_row["category"], "Easy Run"),
                "hr_target": today_row.get("hr_target"),
                "pace_target": today_row.get("pace_target") or "",
            }
        else:
            enriched = classify_workout_day(str(today_row.get("planned") or ""), hr_zones=hr_zones, distance=distance)
            today_workout = {
                "date": today_row.get("date"),
                "day": today_row.get("day"),
                "week": today_row.get("week"),
                "planned": today_row.get("planned"),
                "category": enriched["category"],
                "category_label": enriched["category_label"],
                "hr_target": enriched["hr_target"],
                "pace_target": enriched["pace_target"],
            }

    return {
        "race_name": race_name,
        "race_date": race_date_str,
        "distance": distance,
        "days_to_race": days_to_race,
        "countdown_label": countdown_label,
        "current_week": current_week,
        "current_phase": phase_label,
        "current_phase_key": phase_key,
        "weekly_actual_miles": weekly_actual,
        "weekly_target_miles": weekly_target,
        "weekly_volume_pct": weekly_volume_pct,
        "readiness_status": readiness_status,
        "readiness_label": readiness_label,
        "resting_hr": resting_hr,
        "today_workout": today_workout,
    }


def _resolve_plan_start_monday(race_date_str: str | None) -> date:
    """Align Week 16 Saturday to the user's A-race date, or start this week's Monday."""
    if race_date_str:
        try:
            rd = date.fromisoformat(str(race_date_str)[:10])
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
    """Build the initial Planning Dashboard state seeded from user inputs with zero shorthand."""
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
        {
            "exercise": "Single-Leg Romanian Deadlift",
            "sets_reps": "3 sets × 8 reps each leg",
            "load": "Bodyweight or 10–15 pound dumbbell",
            "cues": "Hinge at hip, soft knee, flat back, 3-second descent",
            "progression": "3 sets × 10 reps by Week 5; add 5 pounds each phase",
            "injury_notes": "Hamstring and glute focus; stop if sharp pain",
        },
        {
            "exercise": "Step-Ups (Lateral & Forward)",
            "sets_reps": "3 sets × 8 reps each leg",
            "load": "Bodyweight, 6–8 inch step",
            "cues": "Drive through heel, 3-second lower, no knee cave",
            "progression": "3 sets × 10 reps by Week 5; add light dumbbell Week 9",
            "injury_notes": "Keep knee aligned over the second toe",
        },
        {
            "exercise": "Eccentric Calf Raises",
            "sets_reps": "3 sets × 15 reps",
            "load": "Bodyweight (step edge)",
            "cues": "Rise on 2 legs, lower on 1 leg over 3 seconds",
            "progression": "Single-leg Week 7; add load Week 11",
            "injury_notes": "Critical for Achilles and calf health",
        },
        {
            "exercise": "Lateral Band Walks",
            "sets_reps": "3 sets × 12 steps each way",
            "load": "Light ankle resistance band",
            "cues": "Slight squat, toes forward, no hip hike",
            "progression": "Heavier band by Week 7",
            "injury_notes": "Iliotibial band and hip abductor stability",
        },
        {
            "exercise": "Tibialis Raises",
            "sets_reps": "3 sets × 15 reps",
            "load": "Bodyweight against wall",
            "cues": "Heels down, pull toes up, hold 1 second",
            "progression": "3 sets × 20 reps by Week 7; add weight Week 11",
            "injury_notes": "Shin splint prevention; daily if tight",
        },
        {
            "exercise": "Planks (Standard & Side)",
            "sets_reps": "3 sets × 45 seconds",
            "load": "Bodyweight",
            "cues": "Neutral spine, brace core, steady breathing",
            "progression": "3 sets × 60 seconds Week 7; shoulder taps Week 11",
            "injury_notes": "Modify to knees if form drops",
        },
    ]

    strength_progression = [
        {"weeks": "Weeks 1–3", "sets_reps": "3 sets × 8 reps", "notes": "Bodyweight or light load — build movement patterns"},
        {"weeks": "Week 4 (Cutback)", "sets_reps": "2 sets × 8 reps", "notes": "Reduce load 20% — recovery week"},
        {"weeks": "Weeks 5–7", "sets_reps": "3 sets × 10 reps", "notes": "Progressive overload"},
        {"weeks": "Week 8 (Cutback)", "sets_reps": "2 sets × 8 reps", "notes": "Reduce load — recovery week"},
        {"weeks": "Weeks 9–11", "sets_reps": "3 sets × 10–12 reps", "notes": "Peak strength block"},
        {"weeks": "Week 12 (Cutback)", "sets_reps": "2 sets × 8 reps", "notes": "Reduce load — recovery week"},
        {"weeks": "Weeks 13–14", "sets_reps": "3 sets × 10 reps", "notes": "Moderate load — no maximal efforts"},
        {"weeks": "Week 15 (Taper)", "sets_reps": "2 sets × 8 reps", "notes": "Reduce load 30% — maintenance only"},
        {"weeks": "Week 16 (Race Week)", "sets_reps": "No Strength Training", "notes": "Complete rest from strength training"},
    ]

    fueling_daily = [
        {
            "day_type": "Training Days",
            "targets": "Carbohydrates 55–60% | Protein 1.8 grams per kilogram of body weight | Fat 25–30%",
            "hydration": "80–100 ounces per day",
        },
        {
            "day_type": "Long Run (Over 14 miles)",
            "targets": "Add 400–600 kilocalories versus rest day; familiar foods only",
            "hydration": "100+ ounces plus electrolytes",
        },
        {
            "day_type": "Rest Days",
            "targets": "Maintain protein intake; lighter carbohydrates",
            "hydration": "60–80 ounces per day",
        },
        {
            "day_type": "Race Week (3–4 days before race)",
            "targets": "Carbohydrate load 8–10 grams per kilogram of body weight per day; low fiber",
            "hydration": "Steady all day; aim for pale yellow urine",
        },
    ]

    fueling_long_run = [
        {
            "distance": "10–12 miles",
            "pre": "200–300 kilocalories 2 hours before",
            "first": "1 gel at Mile 6 (optional)",
            "freq": "Every 60 minutes if needed",
            "electrolytes": "1 tablet (optional)",
            "post": "Carbohydrates and protein within 45 minutes (3:1 ratio)",
        },
        {
            "distance": "13–15 miles",
            "pre": "300 kilocalories 2 hours before; banana 30 minutes before",
            "first": "Mile 3",
            "freq": "Every 20 minutes (60–90 grams per hour)",
            "electrolytes": "Every 45 minutes",
            "post": "Carbohydrates, protein, and 16–24 ounces fluid within 30 minutes",
        },
        {
            "distance": "16–18 miles",
            "pre": "300–400 kilocalories 2 hours before",
            "first": "Mile 3",
            "freq": "Every 20 minutes",
            "electrolytes": "Every 45 minutes",
            "post": "Recovery meal within 30 minutes",
        },
        {
            "distance": "19–20 miles",
            "pre": "400 kilocalories 2 hours before; banana and toast",
            "first": "Mile 3",
            "freq": "Every 20 minutes",
            "electrolytes": "Every 45 minutes",
            "post": "Shake plus carbohydrates within 20 minutes; full meal within 60 minutes",
        },
        {
            "distance": "Race Day (26.2 miles)",
            "pre": "400–500 kilocalories 3 hours before plus 20 ounces water",
            "first": "Gel at Mile 3",
            "freq": "Miles 5, 10, 15, 20 (Mile 21 optional)",
            "electrolytes": "Miles 5, 10, 15, 20",
            "post": "Recovery drink and food within 20 minutes",
        },
    ]

    fueling_products = [
        {"product": "Huma Gel", "carbs_g": 24, "sodium_mg": 245},
        {"product": "Tailwind Endurance Fuel", "carbs_g": 54, "sodium_mg": 470},
        {"product": "Tailwind High Carb", "carbs_g": 90, "sodium_mg": 680},
        {"product": "Gu Energy Gel", "carbs_g": 21, "sodium_mg": 120},
    ]

    checklist_items = [
        {"id": "mon-reg", "group": "Monday", "text": "Confirm race registration and bib number", "done": False},
        {"id": "mon-map", "group": "Monday", "text": "Review course map and aid station locations", "done": False},
        {"id": "mon-trans", "group": "Monday", "text": "Confirm race-morning transportation and parking", "done": False},
        {"id": "tw-carb", "group": "Tuesday–Wednesday", "text": "Eat familiar carbohydrate-rich meals; avoid alcohol and high fiber", "done": False},
        {"id": "tw-hyd", "group": "Tuesday–Wednesday", "text": "Hydrate consistently (aim for pale yellow urine)", "done": False},
        {"id": "thu-gear", "group": "Thursday", "text": "Lay out all race-day gear and pin bib", "done": False},
        {"id": "thu-watch", "group": "Thursday", "text": "Charge GPS watch and heart rate strap", "done": False},
        {"id": "thu-sleep", "group": "Thursday", "text": "Priority sleep night: target 8 hours", "done": False},
        {"id": "fri-rest", "group": "Friday", "text": "Rest day — no running; gentle walk or light stretch only", "done": False},
        {"id": "fri-dinner", "group": "Friday", "text": "Early carbohydrate-rich dinner (6:00 PM) plus 16 ounces water", "done": False},
        {"id": "fri-alarm", "group": "Friday", "text": "Set multiple alarms (2.5–3 hours before gun time)", "done": False},
        {"id": "am-meal", "group": "Race Morning", "text": "Pre-race meal (400–500 kilocalories) plus 20 ounces water", "done": False},
        {"id": "am-arrive", "group": "Race Morning", "text": "Arrive 45–60 minutes early and complete dynamic warm-up", "done": False},
        {"id": "am-gel", "group": "Race Morning", "text": "Pack Gel #1 in pocket or belt and confirm GPS signal", "done": False},
        {"id": "gear-shoes", "group": "Gear", "text": "Tested racing shoes (never brand new)", "done": False},
        {"id": "gear-gels", "group": "Gear", "text": "5 energy gels plus 4–5 electrolyte tablets", "done": False},
        {"id": "gear-chafe", "group": "Gear", "text": "Anti-chafe balm and emergency contact card", "done": False},
    ]

    pacing_plan = [
        {"segment": "Start Easy | Miles 1–6", "target": "Zone 2 — run by heart rate and feel", "notes": "Do not chase pace early"},
        {"segment": "Build to Marathon Pace | Miles 7–13", "target": "Zone 3", "notes": "Settle into relaxed rhythm"},
        {"segment": "Hold Marathon Pace | Miles 14–20", "target": "Zone 3", "notes": "Stay on top of fueling and fluids"},
        {"segment": "Finish Strong | Miles 21–26.2", "target": "Effort / Zone 3–4", "notes": "Slow 10–15 seconds per mile if temperature exceeds 65°F"},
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
                {"phase": "Warm-Up (8–12 minutes)", "detail": "Dynamic: leg swings, hip circles, calf raises, walking lunges, and glute bridges (2 sets × 10 reps)"},
                {"phase": "Main Work", "detail": "Exercises 1–6 in sequence; 60–90 seconds rest between sets; 2 minutes between exercises"},
                {"phase": "Cool-Down (10 minutes)", "detail": "Static stretch: calf, hip flexor, glute, and hamstring; foam roll 8–10 minutes"},
            ],
            "safety": [
                "STOP immediately for sharp joint pain, bone pain, or sudden severe muscle pain.",
                "REDUCE LOAD if resting heart rate is over 5 bpm above baseline for 3+ days, fatigue exceeds 4/5, or illness appears.",
                "Perform tibialis raises daily if shin tightness appears.",
            ],
        },
        "fueling": {
            "daily_targets": fueling_daily,
            "long_run_protocol": fueling_long_run,
            "products": fueling_products,
            "electrolytes": [
                {"name": "Sodium", "amount": "300–500 mg per hour", "notes": "Primary electrolyte — prevents hyponatremia and cramping"},
                {"name": "Potassium", "amount": "100–200 mg per hour", "notes": "Gels, bananas, and sports drinks"},
                {"name": "Magnesium", "amount": "150–200 mg at dinner", "notes": "Hard training days — supports recovery and sleep"},
            ],
            "gi_rules": [
                "Practice all race-day foods and gels in training — nothing new on race week.",
                "Avoid high-fiber foods within 24 hours of key workouts.",
                "Avoid high-fat meals the night before long runs.",
            ],
        },
        "checklist": {
            "items": checklist_items,
            "pacing_plan": pacing_plan,
            "safety": [
                "Know medical tent locations on the course map.",
                "Walk or slow immediately for dizziness, nausea, severe cramping, or confusion.",
                "Run-walk intervals (for example, 60 seconds walking / 4 minutes running) are smart after Mile 20 if needed.",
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
                    {
                        "day": r.get("day", ""),
                        "date": r.get("date", ""),
                        "planned": r.get("planned", ""),
                        "category": r.get("category", ""),
                    }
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
                f"Resting heart rate is over 5 bpm above baseline ({int(baseline)} bpm) for {max_streak} consecutive "
                "logged days — reduce weekly volume 20–30%, skip intensity, and prioritize sleep and nutrition."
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
        num_fields = (
            "actual_mi",
            "avg_hr",
            "rpe",
            "temp_f",
            "dew_point_f",
            "rh_pct",
            "hydration_oz",
            "carb_g_hr",
            "fluid_oz_hr",
            "resting_hr",
        )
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
