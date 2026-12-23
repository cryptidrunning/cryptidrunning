"""Synthetic 14-day runner dataset for 1-Click Sample Mode (zero PII, zero network)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


def _iso_local(days_ago: int, hour: int = 7, minute: int = 15) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return dt.replace(hour=hour, minute=minute, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


def get_sample_activities() -> list[dict[str, Any]]:
    """Return 10 realistic synthetic Garmin running activities spanning the last 14 days."""
    specs = [
        (0, "Easy Aerobic Shakeout", 8047.0, 2700.0, 141, 154, 48.0, 56.0, 2.8, 0.2),
        (1, "Threshold Cruise Intervals (3x10 min)", 11265.0, 3120.0, 165, 179, 74.0, 56.0, 3.8, 1.4),
        (3, "Recovery Run", 6437.0, 2260.0, 136, 148, 32.0, 55.0, 2.2, 0.0),
        (4, "Midweek Steady Progression", 12875.0, 3840.0, 154, 171, 96.0, 55.0, 3.5, 0.8),
        (6, "Sunday Long Run (Aerobic)", 19312.0, 6180.0, 148, 163, 185.0, 55.0, 4.1, 0.4),
        (7, "Easy Strides", 8047.0, 2670.0, 142, 168, 52.0, 55.0, 2.7, 0.5),
        (8, "VO2 Max Hills (6x2 min)", 9656.0, 2940.0, 162, 183, 164.0, 54.0, 3.6, 2.1),
        (10, "Easy Aerobic Base", 9656.0, 3240.0, 140, 152, 60.0, 54.0, 2.9, 0.1),
        (11, "Tempo 20 min Block", 10461.0, 3000.0, 164, 176, 68.0, 54.0, 3.7, 1.1),
        (13, "Long Trail Aerobic", 16093.0, 5460.0, 146, 161, 240.0, 54.0, 3.9, 0.3),
    ]
    items: list[dict[str, Any]] = []
    for idx, (days_ago, name, dist_m, dur_s, avg_hr, max_hr, elev_m, vo2, aer_te, ana_te) in enumerate(specs):
        items.append(
            {
                "activityId": 9900000010 - idx,
                "activityName": name,
                "activityType": {"typeKey": "running", "typeId": 1},
                "startTimeLocal": _iso_local(days_ago),
                "distance": dist_m,
                "duration": dur_s,
                "movingDuration": max(dur_s - 45.0, 0.0),
                "averageHR": float(avg_hr),
                "maxHR": float(max_hr),
                "elevationGain": elev_m,
                "vO2MaxValue": vo2,
                "aerobicTrainingEffect": aer_te,
                "anaerobicTrainingEffect": ana_te,
                "calories": int(round(dist_m * 0.068)),
                "averageSpeed": round(dist_m / dur_s, 3),
                "sample_data": True,
            }
        )
    return items


def get_sample_sleep(calendar_date: str | None = None) -> dict[str, Any]:
    """Return a realistic synthetic sleep payload matching Garmin's schema."""
    day = calendar_date or datetime.now(timezone.utc).date().isoformat()
    return {
        "dailySleepDTO": {
            "calendarDate": day,
            "sleepTimeSeconds": 27420,  # 7h 37m
            "deepSleepSeconds": 5100,
            "lightSleepSeconds": 16200,
            "remSleepSeconds": 6120,
            "awakeSleepSeconds": 900,
            "sleepScores": {
                "overall": {"value": 84, "qualifierKey": "GOOD"},
            },
        },
        "sample_data": True,
    }


def get_sample_hrv(calendar_date: str | None = None) -> dict[str, Any]:
    """Return a realistic synthetic HRV payload matching Garmin's schema."""
    day = calendar_date or datetime.now(timezone.utc).date().isoformat()
    return {
        "hrvSummary": {
            "calendarDate": day,
            "weeklyAvg": 64,
            "lastNightAvg": 67,
            "lastNight5MinHigh": 88,
            "baseline": {
                "lowUpper": 56,
                "balancedLow": 59,
                "balancedUpper": 72,
            },
            "status": "BALANCED",
            "feedbackPhrase": "HRV_BALANCED_1",
        },
        "sample_data": True,
    }


def get_sample_training_readiness(calendar_date: str | None = None) -> list[dict[str, Any]]:
    """Return a realistic synthetic Training Readiness payload matching Garmin's schema."""
    day = calendar_date or datetime.now(timezone.utc).date().isoformat()
    return [
        {
            "calendarDate": day,
            "score": 78,
            "level": "HIGH",
            "sleepScore": 84,
            "recoveryTime": 14,
            "hrvWeeklyAverage": 64,
            "feedbackShort": "READY_FOR_HARD_TRAINING",
            "sample_data": True,
        }
    ]
