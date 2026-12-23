"""Running history analytics: yearly/weekly rollups, aerobic efficiency, VO2 max, best efforts, key workouts."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

METERS_PER_KM = 1000.0
METERS_PER_MILE = 1609.344

STANDARD_DISTANCES_M = {
    "1k": 1000.0,
    "5k": 5000.0,
    "10k": 10000.0,
    "half_marathon": 21097.5,
    "marathon": 42195.0,
}


def _parse_dt(activity: dict[str, Any]) -> datetime | None:
    raw = activity.get("startTimeLocal") or activity.get("startTimeGMT")
    if not raw or not isinstance(raw, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw[:19], fmt)
        except ValueError:
            continue
    return None


def _format_pace_per_km(distance_m: float, duration_s: float) -> str | None:
    if distance_m <= 0 or duration_s <= 0:
        return None
    sec_per_km = duration_s / (distance_m / METERS_PER_KM)
    mins = int(sec_per_km // 60)
    secs = int(round(sec_per_km % 60))
    if secs == 60:
        mins += 1
        secs = 0
    return f"{mins}:{secs:02d}/km"


def analyze_running_history(
    activities: list[dict[str, Any]],
    *,
    vo2_max_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute comprehensive running analytics from a list of Garmin activity dicts."""
    yearly: dict[str, dict[str, float]] = defaultdict(
        lambda: {"runs": 0, "distance_m": 0.0, "duration_s": 0.0, "elevation_gain_m": 0.0}
    )
    weekly: dict[str, dict[str, float]] = defaultdict(
        lambda: {"runs": 0, "distance_m": 0.0, "duration_s": 0.0, "elevation_gain_m": 0.0}
    )
    monthly: dict[str, dict[str, float]] = defaultdict(
        lambda: {"runs": 0, "distance_m": 0.0, "duration_s": 0.0, "elevation_gain_m": 0.0}
    )

    efficiency_points: list[dict[str, Any]] = []
    vo2_points: list[dict[str, Any]] = []
    best_efforts: dict[str, dict[str, Any]] = {}
    key_workouts: list[dict[str, Any]] = []

    longest_run: dict[str, Any] | None = None

    for act in activities:
        dt = _parse_dt(act)
        dist = float(act.get("distance") or 0.0)
        dur = float(act.get("duration") or 0.0)
        elev = float(act.get("elevationGain") or 0.0)
        avg_hr = act.get("averageHR")
        vo2 = act.get("vO2MaxValue")
        name = str(act.get("activityName") or "Run")

        if dt is not None:
            year_key = str(dt.year)
            month_key = f"{dt.year}-{dt.month:02d}"
            iso_year, iso_week, _ = dt.isocalendar()
            week_key = f"{iso_year}-W{iso_week:02d}"

            yearly[year_key]["runs"] += 1
            yearly[year_key]["distance_m"] += dist
            yearly[year_key]["duration_s"] += dur
            yearly[year_key]["elevation_gain_m"] += elev

            monthly[month_key]["runs"] += 1
            monthly[month_key]["distance_m"] += dist
            monthly[month_key]["duration_s"] += dur
            monthly[month_key]["elevation_gain_m"] += elev

            weekly[week_key]["runs"] += 1
            weekly[week_key]["distance_m"] += dist
            weekly[week_key]["duration_s"] += dur
            weekly[week_key]["elevation_gain_m"] += elev

        # Aerobic efficiency = meters per heartbeat (or speed m/min per bpm)
        if dist > 0 and dur > 0 and avg_hr and float(avg_hr) > 0:
            speed_m_per_min = (dist / dur) * 60.0
            ef = round(speed_m_per_min / float(avg_hr), 4)
            efficiency_points.append(
                {
                    "date": dt.date().isoformat() if dt else None,
                    "activityName": name,
                    "efficiency_factor": ef,
                    "average_hr": float(avg_hr),
                    "pace": _format_pace_per_km(dist, dur),
                }
            )

        if vo2 is not None:
            vo2_points.append(
                {
                    "date": dt.date().isoformat() if dt else None,
                    "vo2_max": float(vo2),
                }
            )

        # Longest run tracking
        if dist > 0 and (longest_run is None or dist > longest_run["distance_m"]):
            longest_run = {
                "date": dt.date().isoformat() if dt else None,
                "activityName": name,
                "distance_m": round(dist, 1),
                "distance_km": round(dist / METERS_PER_KM, 2),
                "duration_s": round(dur, 1),
                "pace": _format_pace_per_km(dist, dur),
            }

        # Best efforts approximation for standard distances (within >=95% of distance)
        if dist > 0 and dur > 0:
            speed_mps = dist / dur
            for label, target_m in STANDARD_DISTANCES_M.items():
                if dist >= target_m * 0.95:
                    est_time_s = round(target_m / speed_mps, 1)
                    prev = best_efforts.get(label)
                    if prev is None or est_time_s < prev["estimated_time_s"]:
                        best_efforts[label] = {
                            "date": dt.date().isoformat() if dt else None,
                            "activityName": name,
                            "estimated_time_s": est_time_s,
                            "pace": _format_pace_per_km(dist, dur),
                            "activity_distance_km": round(dist / METERS_PER_KM, 2),
                        }

        # Key workouts: long runs (>=15 km) or named quality sessions
        lower_name = name.lower()
        is_quality = any(
            kw in lower_name
            for kw in ("tempo", "threshold", "interval", "track", "race", "marathon", "5k", "10k", "vo2")
        )
        if dist >= 15000.0 or is_quality:
            key_workouts.append(
                {
                    "date": dt.date().isoformat() if dt else None,
                    "activityName": name,
                    "distance_km": round(dist / METERS_PER_KM, 2),
                    "duration_min": round(dur / 60.0, 1),
                    "pace": _format_pace_per_km(dist, dur),
                    "average_hr": float(avg_hr) if avg_hr else None,
                    "tag": "long_run" if dist >= 15000.0 and not is_quality else "quality_workout",
                }
            )

    if vo2_max_records:
        for rec in vo2_max_records:
            val = rec.get("vo2MaxPreciseValue") or rec.get("vo2MaxValue") or rec.get("vo2_max")
            if val is not None:
                vo2_points.append(
                    {
                        "date": rec.get("calendarDate") or rec.get("date"),
                        "vo2_max": float(val),
                    }
                )

    yearly_summary = {
        yr: {
            "runs": int(vals["runs"]),
            "distance_km": round(vals["distance_m"] / METERS_PER_KM, 2),
            "distance_mi": round(vals["distance_m"] / METERS_PER_MILE, 2),
            "duration_hours": round(vals["duration_s"] / 3600.0, 2),
            "elevation_gain_m": round(vals["elevation_gain_m"], 1),
            "avg_pace": _format_pace_per_km(vals["distance_m"], vals["duration_s"]),
        }
        for yr, vals in sorted(yearly.items())
    }

    weekly_summary = {
        wk: {
            "runs": int(vals["runs"]),
            "distance_km": round(vals["distance_m"] / METERS_PER_KM, 2),
            "distance_mi": round(vals["distance_m"] / METERS_PER_MILE, 2),
            "duration_hours": round(vals["duration_s"] / 3600.0, 2),
            "elevation_gain_m": round(vals["elevation_gain_m"], 1),
        }
        for wk, vals in sorted(weekly.items())
    }

    monthly_summary = {
        mo: {
            "runs": int(vals["runs"]),
            "distance_km": round(vals["distance_m"] / METERS_PER_KM, 2),
            "distance_mi": round(vals["distance_m"] / METERS_PER_MILE, 2),
            "duration_hours": round(vals["duration_s"] / 3600.0, 2),
            "elevation_gain_m": round(vals["elevation_gain_m"], 1),
            "avg_pace": _format_pace_per_km(vals["distance_m"], vals["duration_s"]),
        }
        for mo, vals in sorted(monthly.items())
    }

    num_weeks = max(len(weekly_summary), 1)
    num_months = max(len(monthly_summary), 1)
    weekly_averages = {
        "active_weeks": len(weekly_summary),
        "avg_runs_per_week": round(sum(v["runs"] for v in weekly_summary.values()) / num_weeks, 2) if weekly_summary else 0.0,
        "avg_distance_km": round(sum(v["distance_km"] for v in weekly_summary.values()) / num_weeks, 2) if weekly_summary else 0.0,
        "avg_distance_mi": round(sum(v["distance_mi"] for v in weekly_summary.values()) / num_weeks, 2) if weekly_summary else 0.0,
        "avg_duration_hours": round(sum(v["duration_hours"] for v in weekly_summary.values()) / num_weeks, 2) if weekly_summary else 0.0,
        "avg_elevation_gain_m": round(sum(v["elevation_gain_m"] for v in weekly_summary.values()) / num_weeks, 1) if weekly_summary else 0.0,
    }
    monthly_averages = {
        "active_months": len(monthly_summary),
        "avg_runs_per_month": round(sum(v["runs"] for v in monthly_summary.values()) / num_months, 2) if monthly_summary else 0.0,
        "avg_distance_km": round(sum(v["distance_km"] for v in monthly_summary.values()) / num_months, 2) if monthly_summary else 0.0,
        "avg_distance_mi": round(sum(v["distance_mi"] for v in monthly_summary.values()) / num_months, 2) if monthly_summary else 0.0,
        "avg_duration_hours": round(sum(v["duration_hours"] for v in monthly_summary.values()) / num_months, 2) if monthly_summary else 0.0,
        "avg_elevation_gain_m": round(sum(v["elevation_gain_m"] for v in monthly_summary.values()) / num_months, 1) if monthly_summary else 0.0,
    }

    ef_values = [p["efficiency_factor"] for p in efficiency_points]
    aerobic_efficiency = {
        "sample_count": len(ef_values),
        "average_ef": round(sum(ef_values) / len(ef_values), 4) if ef_values else None,
        "best_ef": max(ef_values) if ef_values else None,
        "recent_samples": efficiency_points[:10],
    }

    vo2_values = [p["vo2_max"] for p in vo2_points]
    vo2_summary = {
        "sample_count": len(vo2_values),
        "latest": vo2_points[0]["vo2_max"] if vo2_points else None,
        "peak": max(vo2_values) if vo2_values else None,
        "average": round(sum(vo2_values) / len(vo2_values), 2) if vo2_values else None,
    }

    return {
        "total_runs": len(activities),
        "yearly_rollups": yearly_summary,
        "monthly_rollups": monthly_summary,
        "weekly_rollups": weekly_summary,
        "weekly_averages": weekly_averages,
        "monthly_averages": monthly_averages,
        "aerobic_efficiency": aerobic_efficiency,
        "vo2_max": vo2_summary,
        "best_efforts": best_efforts,
        "longest_run": longest_run,
        "key_workouts": key_workouts[:25],
    }


def build_year_in_sport(
    activities: list[dict[str, Any]],
    *,
    year: int | None = None,
) -> dict[str, Any]:
    """Generate a Strava-style 'Year in Sport' summary for a given year."""
    parsed: list[tuple[datetime, dict[str, Any]]] = []
    years_set: set[int] = set()
    for act in activities:
        dt = _parse_dt(act)
        if dt is not None:
            parsed.append((dt, act))
            years_set.add(dt.year)

    available_years = sorted(years_set, reverse=True)
    target_year = year if year is not None else (available_years[0] if available_years else datetime.now().year)

    year_acts = [(dt, act) for dt, act in parsed if dt.year == target_year]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_buckets = [
        {"month": i + 1, "label": month_names[i], "runs": 0, "distance_m": 0.0, "duration_s": 0.0, "elevation_gain_m": 0.0}
        for i in range(12)
    ]

    active_dates: set[str] = set()
    total_dist = 0.0
    total_dur = 0.0
    total_elev = 0.0
    longest_run: dict[str, Any] | None = None
    biggest_climb: dict[str, Any] | None = None

    for dt, act in year_acts:
        dist = float(act.get("distance") or 0.0)
        dur = float(act.get("duration") or 0.0)
        elev = float(act.get("elevationGain") or 0.0)
        name = str(act.get("activityName") or "Run")

        active_dates.add(dt.date().isoformat())
        total_dist += dist
        total_dur += dur
        total_elev += elev

        b = monthly_buckets[dt.month - 1]
        b["runs"] += 1
        b["distance_m"] += dist
        b["duration_s"] += dur
        b["elevation_gain_m"] += elev

        if dist > 0 and (longest_run is None or dist > longest_run["distance_m"]):
            longest_run = {
                "date": dt.date().isoformat(),
                "activityName": name,
                "distance_m": round(dist, 1),
                "distance_km": round(dist / METERS_PER_KM, 2),
                "distance_mi": round(dist / METERS_PER_MILE, 2),
                "pace": _format_pace_per_km(dist, dur),
            }
        if elev > 0 and (biggest_climb is None or elev > biggest_climb["elevation_gain_m"]):
            biggest_climb = {
                "date": dt.date().isoformat(),
                "activityName": name,
                "elevation_gain_m": round(elev, 1),
                "distance_km": round(dist / METERS_PER_KM, 2),
            }

    # Compute longest consecutive active-day streak
    sorted_dates = sorted(datetime.strptime(d, "%Y-%m-%d").date() for d in active_dates)
    longest_streak = 0
    current_streak = 0
    prev_date = None
    for d in sorted_dates:
        if prev_date is not None and (d - prev_date).days == 1:
            current_streak += 1
        else:
            current_streak = 1
        longest_streak = max(longest_streak, current_streak)
        prev_date = d

    monthly_breakdown = [
        {
            "month": b["month"],
            "label": b["label"],
            "runs": b["runs"],
            "distance_km": round(b["distance_m"] / METERS_PER_KM, 2),
            "distance_mi": round(b["distance_m"] / METERS_PER_MILE, 2),
            "duration_hours": round(b["duration_s"] / 3600.0, 2),
            "elevation_gain_m": round(b["elevation_gain_m"], 1),
        }
        for b in monthly_buckets
    ]

    most_active_month = max(monthly_breakdown, key=lambda m: m["distance_km"], default=None)
    if most_active_month and most_active_month["runs"] == 0:
        most_active_month = None

    year_analysis = analyze_running_history([act for _, act in year_acts])

    return {
        "year": target_year,
        "available_years": available_years,
        "total_runs": len(year_acts),
        "active_days": len(active_dates),
        "longest_streak_days": longest_streak,
        "total_distance_km": round(total_dist / METERS_PER_KM, 2),
        "total_distance_mi": round(total_dist / METERS_PER_MILE, 2),
        "total_duration_hours": round(total_dur / 3600.0, 2),
        "total_elevation_gain_m": round(total_elev, 1),
        "avg_pace": _format_pace_per_km(total_dist, total_dur),
        "longest_run": longest_run,
        "biggest_climb": biggest_climb,
        "most_active_month": most_active_month,
        "monthly_breakdown": monthly_breakdown,
        "best_efforts": year_analysis["best_efforts"],
        "vo2_max": year_analysis["vo2_max"],
    }


def build_rpg_stats(activities: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute Diablo-inspired Character Sheet attributes, stat tree nodes, and milestone achievements."""
    analysis = analyze_running_history(activities)
    yis = build_year_in_sport(activities)

    total_km = sum(v["distance_km"] for v in analysis["yearly_rollups"].values())
    total_elev = sum(v["elevation_gain_m"] for v in analysis["yearly_rollups"].values())
    total_runs = analysis["total_runs"]
    longest_km = (analysis["longest_run"] or {}).get("distance_km", 0.0)
    peak_vo2 = (analysis["vo2_max"] or {}).get("peak") or 0.0
    avg_ef = (analysis["aerobic_efficiency"] or {}).get("average_ef") or 0.0
    streak = yis.get("longest_streak_days", 0)

    # XP & Character Level
    xp = int(total_km * 10 + total_elev * 0.5 + total_runs * 25)
    level = max(1, int(xp // 500) + 1)
    xp_in_level = xp % 500

    # 4 Classic Diablo Attributes (scaled 10-99)
    strength = min(99, 10 + int(total_elev // 150))
    dexterity = min(99, 10 + int(avg_ef * 25) + (10 if "5k" in analysis["best_efforts"] else 0))
    vitality = min(99, 10 + int(total_km // 25) + int(longest_km))
    magic = min(99, 10 + int(peak_vo2) + streak * 2)

    stat_tree = [
        {
            "branch": "STR — Mountain Slayer",
            "stat": strength,
            "nodes": [
                {"name": "Foothill Walker", "req": "500m total climb", "unlocked": total_elev >= 500},
                {"name": "Ridge Runner", "req": "2,500m total climb", "unlocked": total_elev >= 2500},
                {"name": "Peak Conqueror", "req": "10,000m total climb", "unlocked": total_elev >= 10000},
            ],
        },
        {
            "branch": "DEX — Windrunner",
            "stat": dexterity,
            "nodes": [
                {"name": "Swift Stride", "req": "Log a 5K effort", "unlocked": "5k" in analysis["best_efforts"]},
                {"name": "Tempo Adept", "req": "Log a 10K effort", "unlocked": "10k" in analysis["best_efforts"]},
                {"name": "Aerobic Master", "req": "Efficiency >= 1.20", "unlocked": avg_ef >= 1.2},
            ],
        },
        {
            "branch": "VIT — Iron Endurance",
            "stat": vitality,
            "nodes": [
                {"name": "Road Initiate", "req": "100 km total", "unlocked": total_km >= 100},
                {"name": "Half-Marathoner", "req": "21.1 km single run", "unlocked": longest_km >= 21.0},
                {"name": "Ultra Worm", "req": "1,000 km total", "unlocked": total_km >= 1000},
            ],
        },
        {
            "branch": "MAG — Arcane Lungs",
            "stat": magic,
            "nodes": [
                {"name": "Spark of Consistency", "req": "3-day streak", "unlocked": streak >= 3},
                {"name": "VO2 Adept", "req": "VO2 Max >= 50", "unlocked": peak_vo2 >= 50},
                {"name": "Cryptid Legend", "req": "7-day streak", "unlocked": streak >= 7},
            ],
        },
    ]

    achievements = [
        {
            "id": "first_blood",
            "title": "First Blood",
            "desc": "Sync your first Garmin run",
            "unlocked": total_runs >= 1,
            "progress": min(100, int(total_runs * 100)),
        },
        {
            "id": "centurion",
            "title": "Centurion of the Crypt",
            "desc": "Run 100 km total distance",
            "unlocked": total_km >= 100,
            "progress": min(100, int((total_km / 100.0) * 100)),
        },
        {
            "id": "mountain_goat",
            "title": "Lord of the Hills",
            "desc": "Climb 1,000m total elevation",
            "unlocked": total_elev >= 1000,
            "progress": min(100, int((total_elev / 1000.0) * 100)),
        },
        {
            "id": "half_marathon",
            "title": "Half-Marathon Champion",
            "desc": "Complete a 21.1 km run",
            "unlocked": longest_km >= 21.0,
            "progress": min(100, int((longest_km / 21.1) * 100)),
        },
        {
            "id": "streak_7",
            "title": "Unbroken Ritual",
            "desc": "Reach a 7-day running streak",
            "unlocked": streak >= 7,
            "progress": min(100, int((streak / 7.0) * 100)),
        },
        {
            "id": "legend_1000k",
            "title": "Cryptid Worm Immortal",
            "desc": "Run 1,000 km total distance",
            "unlocked": total_km >= 1000,
            "progress": min(100, int((total_km / 1000.0) * 100)),
        },
    ]

    return {
        "hero_title": "Cryptid-Running Garmin Worm",
        "level": level,
        "xp": xp,
        "xp_to_next": 500 - xp_in_level,
        "xp_percent": int((xp_in_level / 500.0) * 100),
        "attributes": {
            "STR": strength,
            "DEX": dexterity,
            "VIT": vitality,
            "MAG": magic,
        },
        "stat_tree": stat_tree,
        "achievements": achievements,
        "unlocked_count": sum(1 for a in achievements if a["unlocked"]),
        "total_achievements": len(achievements),
    }


def _format_pace_per_mi(distance_m: float, duration_s: float) -> str | None:
    if distance_m <= 0 or duration_s <= 0:
        return None
    sec_per_mi = duration_s / (distance_m / METERS_PER_MILE)
    mins = int(sec_per_mi // 60)
    secs = int(round(sec_per_mi % 60))
    if secs == 60:
        mins += 1
        secs = 0
    return f"{mins}:{secs:02d}/mi"


def _is_running_activity(activity: dict[str, Any]) -> bool:
    atype = activity.get("activityType")
    if isinstance(atype, dict):
        key = str(atype.get("typeKey") or "").lower()
    else:
        key = str(atype or "").lower()
    return "run" in key or "trail" in key or "treadmill" in key


def build_post_run_debrief(
    activities: list[dict[str, Any]],
    *,
    sleep: dict[str, Any] | list[Any] | None = None,
    hrv: dict[str, Any] | list[Any] | None = None,
    training_readiness: dict[str, Any] | list[Any] | None = None,
    last_rpe: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a compact (<150 word) post-run execution & readiness debrief from latest Garmin data."""
    if not activities:
        return {"available": False}

    running_acts = [a for a in activities if isinstance(a, dict) and _is_running_activity(a)]
    pool = running_acts if running_acts else [a for a in activities if isinstance(a, dict)]
    if not pool:
        return {"available": False}

    latest = pool[0]
    prior = pool[1:10]

    dist_m = float(latest.get("distance") or 0.0)
    dur_s = float(latest.get("duration") or 0.0)
    elev_m = float(latest.get("elevationGain") or 0.0)
    avg_hr_raw = latest.get("averageHR")
    avg_hr = int(round(float(avg_hr_raw))) if avg_hr_raw else None
    dist_mi = round(dist_m / METERS_PER_MILE, 2)
    dur_min = round(dur_s / 60.0, 1)
    pace_mi = _format_pace_per_mi(dist_m, dur_s)
    dt = _parse_dt(latest)
    act_date = dt.date().isoformat() if dt else str(latest.get("startTimeLocal") or "")[:10] or None
    act_name = str(latest.get("activityName") or "Latest Run")

    # Execution delta vs. recent baseline (up to 9 prior runs)
    prior_dists = [float(a.get("distance") or 0.0) / METERS_PER_MILE for a in prior if float(a.get("distance") or 0.0) > 0]
    prior_hrs = [float(a.get("averageHR")) for a in prior if a.get("averageHR")]
    delta_parts: list[str] = []
    if prior_dists and dist_mi > 0:
        avg_dist = sum(prior_dists) / len(prior_dists)
        diff_dist = dist_mi - avg_dist
        sign = "+" if diff_dist >= 0 else ""
        delta_parts.append(f"{sign}{diff_dist:.1f} mi vs. {avg_dist:.1f} mi avg")
    if prior_hrs and avg_hr is not None:
        base_hr = sum(prior_hrs) / len(prior_hrs)
        diff_hr = int(round(avg_hr - base_hr))
        sign = "+" if diff_hr >= 0 else ""
        delta_parts.append(f"{sign}{diff_hr} bpm vs. {int(round(base_hr))} bpm avg")
    execution_delta = " | ".join(delta_parts) if delta_parts else "First synced baseline run."

    # Recovery context extraction
    sleep_score: int | None = None
    sleep_hours: float | None = None
    if isinstance(sleep, dict):
        daily = sleep.get("dailySleepDTO") if isinstance(sleep.get("dailySleepDTO"), dict) else sleep
        scores = daily.get("sleepScores") if isinstance(daily.get("sleepScores"), dict) else {}
        overall = scores.get("overall") if isinstance(scores.get("overall"), dict) else {}
        raw_score = overall.get("value") or daily.get("sleepScore")
        if raw_score is not None:
            try:
                sleep_score = int(round(float(raw_score)))
            except (TypeError, ValueError):
                pass
        raw_sleep_s = daily.get("sleepTimeSeconds")
        if raw_sleep_s is not None:
            try:
                sleep_hours = round(float(raw_sleep_s) / 3600.0, 1)
            except (TypeError, ValueError):
                pass

    hrv_avg: int | None = None
    hrv_status: str | None = None
    if isinstance(hrv, dict):
        summary = hrv.get("hrvSummary") if isinstance(hrv.get("hrvSummary"), dict) else hrv
        if summary.get("lastNightAvg") is not None:
            try:
                hrv_avg = int(round(float(summary["lastNightAvg"])))
            except (TypeError, ValueError):
                pass
        if summary.get("status"):
            hrv_status = str(summary["status"]).upper()

    readiness_score: int | None = None
    readiness_level: str | None = None
    tr_obj = training_readiness[0] if isinstance(training_readiness, list) and training_readiness else training_readiness
    if isinstance(tr_obj, dict):
        if tr_obj.get("score") is not None:
            try:
                readiness_score = int(round(float(tr_obj["score"])))
            except (TypeError, ValueError):
                pass
        if tr_obj.get("level"):
            readiness_level = str(tr_obj["level"]).upper()

    feel = str(last_rpe.get("feel") or "").lower() if isinstance(last_rpe, dict) else ""
    rpe_val: int | None = None
    if isinstance(last_rpe, dict) and last_rpe.get("rpe") is not None:
        try:
            rpe_val = int(last_rpe["rpe"])
        except (TypeError, ValueError):
            pass

    recovery_parts: list[str] = []
    if sleep_score is not None or sleep_hours is not None:
        s_bits = []
        if sleep_score is not None:
            s_bits.append(f"score {sleep_score}")
        if sleep_hours is not None:
            s_bits.append(f"{sleep_hours}h")
        recovery_parts.append(f"Sleep {', '.join(s_bits)}")
    if hrv_avg is not None or hrv_status:
        h_str = f"HRV {hrv_avg} ms" if hrv_avg is not None else "HRV"
        if hrv_status:
            h_str += f" ({hrv_status})"
        recovery_parts.append(h_str)
    if readiness_score is not None:
        r_str = f"Readiness {readiness_score}"
        if readiness_level:
            r_str += f" ({readiness_level})"
        recovery_parts.append(r_str)
    if feel or rpe_val is not None:
        f_bits = []
        if rpe_val is not None:
            f_bits.append(f"RPE {rpe_val}/5")
        if feel:
            f_bits.append(feel)
        recovery_parts.append("Feel " + " ".join(f_bits))
    recovery_context = " · ".join(recovery_parts) if recovery_parts else "No sleep/HRV recovery data synced for today."

    flagged = (
        (hrv_status in ("LOW", "POOR"))
        or (sleep_score is not None and sleep_score < 65)
        or (readiness_score is not None and readiness_score < 45)
        or feel == "cooked"
        or (rpe_val is not None and rpe_val >= 5)
    )
    readiness_status = "YELLOW" if flagged else "GREEN"

    if readiness_status == "YELLOW":
        next_step = "Recovery is flagged — swap intensity for easy Z1–Z2 jogging or rest today."
    else:
        next_step = "Recovery looks steady — green light to proceed with your next scheduled session."

    metric_bits = [f"{dist_mi} mi", f"{dur_min} min"]
    if pace_mi:
        metric_bits.append(pace_mi)
    if avg_hr is not None:
        metric_bits.append(f"{avg_hr} bpm")
    summary_text = (
        f"{act_name} ({' · '.join(metric_bits)}). "
        f"Delta: {execution_delta}. "
        f"Recovery: {recovery_context}. "
        f"Next step: {next_step}"
    )
    # Hard safety cap under 150 words
    words = summary_text.split()
    if len(words) > 145:
        summary_text = " ".join(words[:145]) + "..."

    return {
        "available": True,
        "readiness_status": readiness_status,
        "activity_name": act_name,
        "date": act_date,
        "distance_mi": dist_mi,
        "duration_min": dur_min,
        "pace_per_mi": pace_mi,
        "avg_hr": avg_hr,
        "elevation_gain_m": round(elev_m, 1),
        "execution_delta": execution_delta,
        "recovery_context": recovery_context,
        "next_step": next_step,
        "summary_text": summary_text,
        "word_count": len(summary_text.split()),
        "recovery": {
            "sleep_score": sleep_score,
            "sleep_hours": sleep_hours,
            "hrv_avg": hrv_avg,
            "hrv_status": hrv_status,
            "training_readiness_score": readiness_score,
            "training_readiness_level": readiness_level,
            "last_rpe": last_rpe if isinstance(last_rpe, dict) else None,
        },
    }
