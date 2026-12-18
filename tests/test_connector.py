"""Unit tests for web_client.py and connector.py."""

from unittest.mock import MagicMock

import pytest

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.connector import GarminConnector
from garmin_gemini_mcp.models import WorkoutSpec, WorkoutStepSpec
from garmin_gemini_mcp.web_client import GarminWebClient


class _FakeGarth:
    def __init__(self):
        self.saved = None

    def dumps(self):
        return '{"oauth1": "tok1", "oauth2": "tok2"}'

    def loads(self, raw):
        self.saved = raw


class _FakeGarmin:
    def __init__(self, email=None, password=None, return_on_mfa=False):
        self.email = email
        self.password = password
        self.return_on_mfa = return_on_mfa
        self.garth = _FakeGarth()
        self.connectapi_calls = []
        self.resumed_with = None

    def login(self, tokenstore=None):
        if self.return_on_mfa:
            return ("needs_mfa", {"mfa_ticket": "abc"})
        return True

    def resume_login(self, state, code):
        self.resumed_with = (state, code)

    def get_training_readiness(self, dt):
        return {"score": 82, "date": dt}

    def get_training_status(self, dt):
        return {"status": "PRODUCTIVE", "date": dt}

    def connectapi(self, path, method="GET", **kwargs):
        self.connectapi_calls.append((method, path, kwargs))
        if method == "POST" and path == "/workout-service/workout":
            return {"workoutId": 999}
        return {"path": path, "ok": True}


def test_web_client_mfa_and_calendar_zero_indexed(tmp_path):
    wc = GarminWebClient(
        email="runner@example.com",
        tokenstore=tmp_path,
        garmin_factory=_FakeGarmin,
    )
    res = wc.start_browser_login("runner@example.com", "secret")
    assert res["status"] == "mfa_required"

    done = wc.complete_mfa("123456")
    assert done["status"] == "authenticated"
    assert (tmp_path / "garmin_tokens.json").exists()

    # Month 10 (October) -> 0-indexed month 9
    cal = wc.get_calendar_month(2026, 10)
    assert cal["path"] == "/calendar-service/year/2026/month/9"

    with pytest.raises(ValueError):
        wc.get_calendar_month(2026, 13)


def test_connector_fallback_warning_and_dry_run():
    settings = Settings(
        garmin_personal_api_key="key",
        garmin_personal_api_key_expires_at="2020-01-01",
    )
    personal = MagicMock()
    personal.get_activities.side_effect = RuntimeError("Personal API down")
    web = MagicMock()
    web.get_activities.return_value = [{"activityId": 42}]
    web.create_workout.return_value = {"workoutId": 555}
    web.schedule_workout.return_value = {"scheduled": True}

    conn = GarminConnector(settings, personal_client=personal, web_client=web)

    # Read falls back to Web/SSO and attaches API key warning
    res = conn.get_activities(start=0, limit=5)
    assert res["source"] == "web_sso"
    assert res["data"] == [{"activityId": 42}]
    assert "api_key_warning" in res
    assert "fallback_reason" in res

    # Dry run workout preview does not call web_client.create_workout
    spec = WorkoutSpec(
        name="Easy 30m",
        steps=[WorkoutStepSpec(end_condition="time", duration_seconds=1800)],
    )
    preview = conn.create_workout(spec, schedule_date="2026-12-20", dry_run=True)
    assert preview["source"] == "dry_run"
    assert preview["data"]["dry_run"] is True
    assert preview["data"]["payload"]["workoutName"] == "Easy 30m"
    web.create_workout.assert_not_called()

    # Live workout creation + scheduling
    created = conn.create_workout(spec, schedule_date="2026-12-20", dry_run=False)
    assert created["source"] == "web_sso"
    assert created["data"]["created"]["workoutId"] == 555
    web.schedule_workout.assert_called_once_with(555, "2026-12-20")
