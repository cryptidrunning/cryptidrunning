"""Unit tests for Running Tools rename and Workout Library API/UI."""

from __future__ import annotations

from unittest.mock import MagicMock

from starlette.testclient import TestClient

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.models import WorkoutSpec
from garmin_gemini_mcp.web_app import create_web_app
from garmin_gemini_mcp.workout_library import STANDARD_WORKOUT_TEMPLATES


def test_workout_library_standard_templates_valid():
    assert len(STANDARD_WORKOUT_TEMPLATES) == 15
    by_type: dict[str, list[dict]] = {}
    for w in STANDARD_WORKOUT_TEMPLATES:
        assert w["source"] == "standard"
        WorkoutSpec.model_validate(w["workout"])
        by_type.setdefault(w["type"], []).append(w)
    assert len(by_type) == 5
    for wtype, items in by_type.items():
        assert len(items) == 3, f"{wtype} should have 3 templates"
        durations = sorted(i["duration_min"] for i in items)
        assert durations == [30, 45, 60], f"{wtype} durations were {durations}"


def test_workout_library_ui_and_crud(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'wl.db'}")
    conn = MagicMock()
    conn.settings = settings
    conn.personal_client = MagicMock()
    conn.web_client.is_authenticated = True
    conn.create_workout.return_value = {"dry_run": False, "workout_id": 777, "scheduled": {"date": "2026-12-23"}}
    app = create_web_app(settings, connector=conn)
    client = TestClient(app)

    html = client.get("/").text
    assert "<summary>Calculators &amp; Guides</summary>" in html
    assert "<summary>Workouts</summary>" in html
    assert 'name="orren-tools"' in html
    assert '<output id="wl-ed-total"' in html
    assert 'id="workout-editor-dialog"' in html
    assert 'id="wl-filter-source"' in html
    assert 'id="wl-filter-type"' in html
    assert 'id="wl-filter-duration"' in html
    assert 'id="wl-sort"' in html
    assert "+ Google Cal" in html

    # Default library returns 15 standard templates
    res = client.get("/api/workout-library")
    assert res.status_code == 200
    assert len(res.json()["workouts"]) == 15

    # Save a personally edited copy (retains all 15 templates)
    create_res = client.post(
        "/api/workout-library",
        json={
            "title": "My Tuesday Threshold",
            "type": "threshold",
            "notes": "Keep shoulders relaxed, smooth cadence.",
            "editor": {
                "warmup_min": 10,
                "cooldown_min": 10,
                "main_mode": "repeat",
                "reps": 4,
                "rep_min": 6,
                "recovery_min": 1.5,
                "target_zone": 4,
            },
        },
    )
    assert create_res.status_code == 200
    body = create_res.json()
    created = body["workout"]
    assert created["source"] == "personal"
    assert created["title"] == "My Tuesday Threshold"
    assert created["duration_min"] == 50
    assert created["notes"] == "Keep shoulders relaxed, smooth cadence."
    assert len(body["workouts"]) == 16

    # Push the personal workout to Garmin Calendar
    push_res = client.post(
        "/api/workouts/push",
        json={"workout": created["workout"], "schedule_date": "2026-12-23", "dry_run": False},
    )
    assert push_res.status_code == 200
    assert push_res.json()["status"] == "pushed"

    # Cannot delete a standard template
    assert client.delete("/api/workout-library/std-threshold-30").status_code == 404

    # Can delete personal workout
    del_res = client.delete(f"/api/workout-library/{created['id']}")
    assert del_res.status_code == 200
    assert len(del_res.json()["workouts"]) == 15
