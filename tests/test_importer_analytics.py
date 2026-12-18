"""Unit tests for importer.py and analytics.py."""

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock

from garmin_gemini_mcp.analytics import analyze_running_history
from garmin_gemini_mcp.importer import import_running_history


def test_import_running_history_filters_by_type_and_cutoff(tmp_path):
    connector = MagicMock()
    connector.get_activities.return_value = {
        "source": "personal_api",
        "data": [
            {
                "activityId": 1,
                "activityName": "Tempo Run",
                "startTimeLocal": "2026-10-20 07:00:00",
                "activityType": {"typeKey": "running"},
                "distance": 10000.0,
                "duration": 2700.0,
                "averageHR": 160,
                "vO2MaxValue": 55.0,
            },
            {
                "activityId": 2,
                "activityName": "Cycling",
                "startTimeLocal": "2026-10-19 08:00:00",
                "activityType": {"typeKey": "cycling"},
                "distance": 30000.0,
                "duration": 3600.0,
            },
            {
                "activityId": 3,
                "activityName": "Very Old Run",
                "startTimeLocal": "2020-01-01 08:00:00",
                "activityType": {"typeKey": "running"},
                "distance": 5000.0,
                "duration": 1500.0,
            },
        ],
    }

    out = tmp_path / "history.json"
    result = import_running_history(
        connector,
        years=4,
        output_path=out,
        reference_now=datetime(2026, 12, 16, tzinfo=timezone.utc),
    )
    assert result["run_count"] == 1
    assert out.exists()
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["activities"][0]["activityName"] == "Tempo Run"


def test_analyze_running_history():
    activities = [
        {
            "activityName": "Long Run",
            "startTimeLocal": "2026-10-18 07:00:00",
            "distance": 21100.0,
            "duration": 6330.0,
            "elevationGain": 180.0,
            "averageHR": 150,
            "vO2MaxValue": 54.0,
        },
        {
            "activityName": "5K Tempo",
            "startTimeLocal": "2026-10-15 07:00:00",
            "distance": 5000.0,
            "duration": 1200.0,
            "elevationGain": 25.0,
            "averageHR": 170,
            "vO2MaxValue": 55.0,
        },
    ]

    summary = analyze_running_history(activities)
    assert summary["total_runs"] == 2
    assert "2026" in summary["yearly_rollups"]
    assert summary["yearly_rollups"]["2026"]["runs"] == 2
    assert summary["aerobic_efficiency"]["sample_count"] == 2
    assert summary["vo2_max"]["peak"] == 55.0
    assert "5k" in summary["best_efforts"]
    assert "half_marathon" in summary["best_efforts"]
    assert summary["longest_run"]["activityName"] == "Long Run"
    assert len(summary["key_workouts"]) == 2
