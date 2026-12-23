"""Unit tests for Race Cycles Calendar, Post-Run Debrief Card, and Owner Telemetry Dashboard."""

from __future__ import annotations

import json
import sqlite3
from unittest.mock import MagicMock

from starlette.testclient import TestClient

from garmin_gemini_mcp.analytics import build_post_run_debrief
from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.user_store import EncryptedUserStore, UserCredentials
from garmin_gemini_mcp.web_app import create_web_app


def _make_connector(activities=None, sleep=None, hrv=None, readiness=None, web_authed=True):
    conn = MagicMock()
    conn.settings = Settings()
    conn.personal_client = MagicMock()
    conn.web_client.is_authenticated = web_authed
    conn.get_activities.return_value = {"source": "personal_api", "data": activities or []}
    conn.get_sleep.return_value = {"source": "personal_api", "data": sleep or {}}
    conn.get_hrv.return_value = {"source": "personal_api", "data": hrv or {}}
    conn.get_training_readiness.return_value = {"source": "web_sso", "data": readiness or {}}
    conn.create_workout.side_effect = lambda spec, schedule_date=None, dry_run=False: (
        {"dry_run": True, "payload": {"workoutName": spec.name}}
        if dry_run
        else {"dry_run": False, "workout_id": 424242, "scheduled": {"date": schedule_date}}
    )
    return conn


def test_proposal_1_cycles_calendar_crud_and_session_push(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'cycles.db'}")
    conn = _make_connector()
    app = create_web_app(settings, connector=conn)
    client = TestClient(app)

    # Landing page renders updated A/B/C calendar UI & debrief card
    html = client.get("/").text
    assert "Plan &amp; Races (A/B/C)" in html
    assert 'id="cycle-countdown-bar"' in html
    assert 'id="debrief-card"' in html
    assert 'id="debrief-details"' in html
    assert 'id="status-popover"' in html
    assert 'id="more-skills-popover"' in html
    assert 'id="owner-telemetry-section"' in html

    # New users start with an empty race schedule (no pre-loaded personal races)
    res = client.get("/api/cycles")
    assert res.status_code == 200
    assert res.json()["cycles"] == []
    assert 'id="cycle-empty-setup"' in html
    assert "Sign-in in one tap" in html
    assert "Gemini &gt; Menu &gt; More &gt; Customize &gt; Connectors &gt; (+) or Add" in html

    # Race autocomplete lookup returns matching race metadata
    r_lookup = client.get("/api/race-lookup?q=boston")
    assert r_lookup.status_code == 200
    matches = r_lookup.json()["results"]
    assert matches and matches[0]["name"] == "Boston Marathon"
    assert matches[0]["distance"] == "Marathon"
    assert matches[0]["website_url"].startswith("https://")

    # Add an A-race cycle with distance and website link
    r_create = client.post(
        "/api/cycles",
        json={
            "id": "spring-a-race",
            "name": "Spring Marathon",
            "priority": "A",
            "distance": "Marathon",
            "website_url": "https://example.com/marathon",
            "race_date": "2027-04-19",
            "blocks": [
                {
                    "name": "Block 1: Base",
                    "weeks": "Weeks 1–4",
                    "focus": "Easy aerobic base",
                    "target": "40 mi/wk",
                    "sessions": [
                        {
                            "id": "b1-easy",
                            "day": "Tue",
                            "title": "Easy + Strides",
                            "workout": {
                                "name": "Easy + Strides",
                                "sport": "running",
                                "steps": [
                                    {"kind": "step", "step_type": "warmup", "end_condition": "time", "duration_seconds": 1800, "target_type": "no_target"}
                                ],
                            },
                        }
                    ],
                }
            ],
        },
    )
    assert r_create.status_code == 200
    created_cycle = r_create.json()["cycle"]
    assert created_cycle["distance"] == "Marathon"
    assert created_cycle["website_url"] == "https://example.com/marathon"
    first_session = created_cycle["blocks"][0]["sessions"][0]
    assert first_session["workout"]["steps"]

    # Preview and push a planned cycle session
    r_prev = client.post(
        "/api/workouts/push",
        json={"workout": first_session["workout"], "schedule_date": "2027-01-05", "dry_run": True},
    )
    assert r_prev.status_code == 200
    assert r_prev.json()["status"] == "preview"

    r_push = client.post(
        "/api/workouts/push",
        json={"workout": first_session["workout"], "schedule_date": "2027-01-05", "dry_run": False},
    )
    assert r_push.status_code == 200
    assert r_push.json()["status"] == "pushed"

    # Add a B-race cycle, append a custom session, and delete the cycle
    r_add = client.post(
        "/api/cycles",
        json={
            "id": "b-race-5k",
            "name": "Bond Brothers 5K",
            "priority": "B",
            "race_date": "2027-03-06",
            "blocks": [{"name": "Tune-Up", "weeks": "Week 10", "focus": "Sharpen", "target": "5K pace", "sessions": []}],
        },
    )
    assert r_add.status_code == 200
    assert any(c["id"] == "b-race-5k" for c in r_add.json()["cycles"])

    r_sess = client.post(
        "/api/cycles/b-race-5k/sessions",
        json={
            "block_index": 0,
            "day": "Thu",
            "title": "5K Strides",
            "workout": {
                "name": "5K Tune-Up Strides",
                "sport": "running",
                "steps": [
                    {"kind": "step", "step_type": "warmup", "end_condition": "time", "duration_seconds": 1200, "target_type": "no_target"}
                ],
            },
        },
    )
    assert r_sess.status_code == 200
    assert r_sess.json()["session"]["title"] == "5K Strides"

    r_del = client.delete("/api/cycles/b-race-5k")
    assert r_del.status_code == 200
    assert not any(c["id"] == "b-race-5k" for c in r_del.json()["cycles"])


def test_proposal_2_post_run_debrief_green_yellow_and_empty(tmp_path):
    assert build_post_run_debrief([]) == {"available": False}

    activities = [
        {
            "activityName": "Tempo Run",
            "activityType": {"typeKey": "running"},
            "startTimeLocal": "2026-12-22 07:00:00",
            "distance": 12874.8,  # 8.0 mi
            "duration": 3600.0,  # 60 min (7:30/mi)
            "averageHR": 162,
            "elevationGain": 90.0,
        },
        {
            "activityName": "Easy Run",
            "activityType": {"typeKey": "running"},
            "startTimeLocal": "2026-12-21 07:00:00",
            "distance": 9656.1,  # 6.0 mi
            "duration": 3120.0,
            "averageHR": 144,
        },
    ]

    green = build_post_run_debrief(
        activities,
        sleep={"dailySleepDTO": {"sleepTimeSeconds": 28800, "sleepScores": {"overall": {"value": 84}}}},
        hrv={"hrvSummary": {"lastNightAvg": 64, "status": "BALANCED"}},
        training_readiness={"score": 78, "level": "HIGH"},
    )
    assert green["available"] is True
    assert green["readiness_status"] == "GREEN"
    assert green["word_count"] < 150
    assert "+2.0 mi" in green["execution_delta"]
    assert "HRV 64 ms (BALANCED)" in green["recovery_context"]

    yellow = build_post_run_debrief(
        activities,
        sleep={"dailySleepDTO": {"sleepScores": {"overall": {"value": 55}}}},
        hrv={"hrvSummary": {"lastNightAvg": 41, "status": "LOW"}},
        last_rpe={"rpe": 5, "feel": "cooked"},
    )
    assert yellow["readiness_status"] == "YELLOW"
    assert yellow["word_count"] < 150
    assert "Z1–Z2" in yellow["next_step"]

    # Endpoint integration
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'debrief.db'}")
    conn = _make_connector(
        activities=activities,
        sleep={"dailySleepDTO": {"sleepTimeSeconds": 27000, "sleepScores": {"overall": {"value": 80}}}},
        hrv={"hrvSummary": {"lastNightAvg": 60, "status": "BALANCED"}},
        readiness={"score": 72, "level": "MODERATE"},
    )
    client = TestClient(create_web_app(settings, connector=conn))
    resp = client.get("/api/debrief/latest")
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is True
    assert data["activity_name"] == "Tempo Run"
    assert data["word_count"] < 150


def test_proposal_3_admin_signals_owner_gating_and_zero_pii(tmp_path):
    db_path = tmp_path / "admin.db"
    settings = Settings(
        alpha_mode=True,
        admin_token="owner-secret-token-xyz",
        admin_user_ids="auth0|owner-1",
        database_url=f"sqlite:///{db_path}",
    )
    store = EncryptedUserStore(database_url=settings.database_url, encryption_key="enc-key")
    store.save(UserCredentials(user_id="auth0|tester-1", garmin_email="private@example.com"))
    store.save(UserCredentials(user_id="auth0|owner-1", garmin_email="owner@example.com"))
    store.record_feature_signal("workout_push", "workouts", skill_id="workout_pusher")
    store.record_feature_signal("workout_pushed_live", "workouts", skill_id="push_workout")

    conn = _make_connector()
    client = TestClient(create_web_app(settings, connector=conn, user_store=store))

    # Non-owner gets 403 and is_owner=False in health
    assert client.get("/api/health", headers={"X-User-Id": "auth0|tester-1"}).json()["is_owner"] is False
    assert client.get("/api/admin/signals", headers={"X-User-Id": "auth0|tester-1"}).status_code == 403

    # Owner via ADMIN_USER_IDS succeeds
    r_owner = client.get("/api/admin/signals?days=7", headers={"X-User-Id": "auth0|owner-1"})
    assert r_owner.status_code == 200
    body = r_owner.json()
    assert body["active_testers"] == 2
    assert body["total_registered_testers"] == 2
    assert body["workout_pushes"] == 1
    assert body["total_signals"] == 2

    # Owner via X-Admin-Token succeeds
    r_tok = client.get("/api/admin/signals?days=7", headers={"X-Admin-Token": "owner-secret-token-xyz"})
    assert r_tok.status_code == 200

    # Strictly zero PII (no emails, no user IDs) in telemetry payload
    serialized = json.dumps(body)
    assert "private@example.com" not in serialized
    assert "owner@example.com" not in serialized
    assert "auth0|tester-1" not in serialized
    assert "auth0|owner-1" not in serialized

    # Verify live workout push increments workout_pushes count (use non-alpha mode so mock connector is used)
    non_alpha_settings = Settings(
        alpha_mode=False,
        admin_token="owner-secret-token-xyz",
        admin_user_ids="auth0|owner-1",
        database_url=f"sqlite:///{db_path}",
    )
    push_client = TestClient(create_web_app(non_alpha_settings, connector=conn, user_store=store))
    r_push = push_client.post(
        "/api/workouts/push",
        json={
            "workout": {
                "name": "Quick Easy",
                "sport": "running",
                "steps": [
                    {"kind": "step", "step_type": "interval", "end_condition": "time", "duration_seconds": 600, "target_type": "no_target"}
                ],
            },
            "dry_run": False,
        },
    )
    assert r_push.status_code == 200
    with sqlite3.connect(str(db_path)) as db:
        cnt = db.execute("SELECT COUNT(*) FROM feature_signals WHERE topic='workout_pushed_live'").fetchone()[0]
    assert cnt == 2
