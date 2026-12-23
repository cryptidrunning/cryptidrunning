"""Unit tests for Proposals 1, 2, 3: Onboarding UI, anonymized feature signals, and persisted encrypted Garmin Web/SSO tokens."""

from __future__ import annotations

import json
import sqlite3
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from starlette.testclient import TestClient

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.user_store import EncryptedUserStore, UserCredentials, classify_question_signal
from garmin_gemini_mcp.web_app import create_web_app
from garmin_gemini_mcp.web_client import GarminWebClient


def test_feature_signal_classifier_and_zero_pii_persistence(tmp_path):
    assert classify_question_signal("Push a 3x15min threshold workout to my Garmin") == ("workout_push", "workouts")
    assert classify_question_signal("My HRV dropped and sleep was terrible") == ("recovery_hrv_sleep", "recovery")
    assert classify_question_signal("What should my Boston Marathon taper look like?") == ("race_planning", "planning")

    db_path = tmp_path / "signals.db"
    settings = Settings(
        gemini_api_key="fake-key",
        gemini_model="gemini-3.5-flash-lite",
        database_url=f"sqlite:///{db_path}",
    )
    connector = MagicMock()
    connector.settings = settings
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = False
    connector.get_activities.return_value = {"source": "personal_api", "data": []}

    fake_genai = MagicMock()
    fake_genai.models.generate_content.return_value = MagicMock(text="Keep tomorrow easy.")

    app = create_web_app(settings, connector=connector, genai_client_factory=lambda _k: fake_genai)
    client = TestClient(app)

    # Onboarding checklist markup present on landing page
    assert "Get Started in 60 Seconds" in client.get("/").text

    # Send two chat questions containing sensitive-looking text
    secret_phrase = "MY_PRIVATE_MEDICAL_NOTE_XYZ123"
    r1 = client.post("/api/coach", json={"prompt": f"Schedule a threshold workout {secret_phrase}"})
    assert r1.status_code == 200
    r2 = client.post("/api/coach", json={"prompt": "My HRV and sleep score are low today"})
    assert r2.status_code == 200

    # Verify /api/feature-signals returns ranked anonymized counts
    sig = client.get("/api/feature-signals?days=7").json()
    assert sig["total_signals"] == 2
    topics = {item["topic"] for item in sig["top_topics"]}
    assert topics == {"workout_push", "recovery_hrv_sleep"}

    # Verify raw prompt text / PII was NEVER written to SQLite
    with sqlite3.connect(str(db_path)) as conn:
        rows = conn.execute("SELECT topic, category, skill_id FROM feature_signals").fetchall()
    assert secret_phrase not in str(rows)


def test_web_sso_in_memory_dump_and_load_no_disk_write(tmp_path):
    state_holder: dict[str, str] = {}

    class FakeGarth:
        def dumps(self):
            return json.dumps({"oauth1_token": "tok1", "oauth2_token": "tok2"})

        def loads(self, raw):
            state_holder["loaded"] = raw

    class FakeGarmin:
        def __init__(self, email=None, password=None, return_on_mfa=False):
            self.garth = FakeGarth()

        def login(self):
            return ("needs_mfa", {"ticket": "t1"})

        def resume_login(self, mfa_state, code):
            assert code == "654321"

    token_dir = tmp_path / "should_not_be_created"
    wc = GarminWebClient(
        email="runner@example.com",
        tokenstore=token_dir,
        persist_to_disk=False,
        garmin_factory=FakeGarmin,
    )
    assert wc.start_browser_login("runner@example.com", "pw")["status"] == "mfa_required"
    assert wc.complete_mfa("654321")["status"] == "authenticated"
    assert not token_dir.exists()

    dumped = wc.dump_session_tokens()
    assert dumped is not None and "oauth2_token" in dumped

    wc2 = GarminWebClient(email="runner@example.com", persist_to_disk=False, garmin_factory=FakeGarmin)
    assert wc2.load_session_tokens(dumped) is True
    assert wc2.is_authenticated is True
    assert state_holder["loaded"] == dumped


@pytest.mark.asyncio
async def test_persisted_sso_tokens_restore_in_mcp_server(tmp_path, monkeypatch):
    from mcp.server.auth.middleware.auth_context import auth_context_var
    from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
    from mcp.server.auth.provider import AccessToken

    from garmin_gemini_mcp.server import create_mcp_server

    store = EncryptedUserStore(database_url=f"sqlite:///{tmp_path / 'sso_mcp.db'}", encryption_key="enc")
    store.save(
        UserCredentials(
            user_id="auth0|sso-user",
            garmin_email="sso@example.com",
            garmin_sso_tokens_json='{"oauth1_token":"encrypted_in_db"}',
        )
    )

    def fake_load_tokens(self, tokens_json):
        self._client = SimpleNamespace(
            get_training_readiness=lambda d: {"score": 88, "date": d},
        )
        return True

    monkeypatch.setattr(GarminWebClient, "load_session_tokens", fake_load_tokens)

    settings = Settings(mcp_auth_mode="local", mcp_code_mode=True, alpha_mode=True)
    mcp, _ = create_mcp_server(settings, user_store=store)

    tok = auth_context_var.set(
        AuthenticatedUser(AccessToken(token="t", client_id="gem", scopes=[], subject="auth0|sso-user"))
    )
    try:
        res = await mcp.call_tool(
            "execute_garmin_batch",
            {"calls": [{"id": "tr", "op": "get_training_readiness", "args": {"calendar_date": "2026-12-22"}}]},
        )
        text = str(res)
        assert '"score": 88' in text
    finally:
        auth_context_var.reset(tok)


def test_web_ui_chat_workout_extraction_preview_and_push(tmp_path):
    settings = Settings(
        gemini_api_key="fake-key",
        gemini_model="gemini-3.5-flash-lite",
        database_url=f"sqlite:///{tmp_path / 'wk_push.db'}",
    )
    connector = MagicMock()
    connector.settings = settings
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = True
    connector.get_activities.return_value = {"source": "personal_api", "data": []}
    connector.create_workout.side_effect = lambda spec, schedule_date=None, dry_run=False: (
        {"dry_run": True, "payload": {"workoutName": spec.name}}
        if dry_run
        else {"dry_run": False, "workout_id": 98765, "scheduled": {"date": schedule_date}}
    )

    sample_reply = (
        "Here is Wednesday's sub-threshold session:\n"
        "```garmin-workout\n"
        '{"schedule_date": "2026-12-23", "name": "Sub-Threshold 3x6min", "sport": "running", "steps": ['
        '{"kind": "step", "step_type": "warmup", "end_condition": "time", "duration_seconds": 900, "target_type": "no_target"},'
        '{"kind": "repeat", "iterations": 3, "steps": ['
        '{"kind": "step", "step_type": "interval", "end_condition": "time", "duration_seconds": 360, "target_type": "heart_rate_range", "target_min": 158, "target_max": 164},'
        '{"kind": "step", "step_type": "recovery", "end_condition": "time", "duration_seconds": 90, "target_type": "no_target"}'
        "]}"
        "]}\n"
        "```"
    )
    fake_genai = MagicMock()
    fake_genai.models.generate_content.return_value = MagicMock(text=sample_reply)

    app = create_web_app(settings, connector=connector, genai_client_factory=lambda _k: fake_genai)
    client = TestClient(app)

    r_coach = client.post("/api/coach", json={"prompt": "Build Wednesday's workout", "skill_id": "workout_pusher"})
    assert r_coach.status_code == 200
    body = r_coach.json()
    assert "```garmin-workout" not in body["reply"]
    assert len(body["workouts"]) == 1
    wk = body["workouts"][0]
    assert wk["workout"]["name"] == "Sub-Threshold 3x6min"
    assert wk["schedule_date"] == "2026-12-23"

    # Preview (dry_run=True)
    r_prev = client.post("/api/workouts/push", json={"workout": wk["workout"], "schedule_date": "2026-12-23", "dry_run": True})
    assert r_prev.status_code == 200
    assert r_prev.json()["status"] == "preview"
    assert r_prev.json()["step_count"] == 2

    # Live push (dry_run=False)
    r_push = client.post("/api/workouts/push", json={"workout": wk["workout"], "schedule_date": "2026-12-23", "dry_run": False})
    assert r_push.status_code == 200
    assert r_push.json()["status"] == "pushed"
    assert r_push.json()["workout_id"] == 98765
