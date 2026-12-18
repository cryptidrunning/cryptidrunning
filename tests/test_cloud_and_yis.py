"""Unit tests for user_store.py, Year in Sport analytics, and cloud_app.py."""

from unittest.mock import MagicMock

import pytest
from starlette.testclient import TestClient

from garmin_gemini_mcp.analytics import analyze_running_history, build_year_in_sport
from garmin_gemini_mcp.cloud_app import create_cloud_app
from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.user_store import EncryptedUserStore, UserCredentials


def test_encrypted_user_store_crud(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'users.db'}"
    store = EncryptedUserStore(database_url=db_url, encryption_key="super-secret-passphrase")

    creds = UserCredentials(
        user_id="auth0|runner-1",
        garmin_personal_api_key="GCDC_secret_key",
        garmin_personal_api_key_expires_at="2027-12-08",
        garmin_email="runner@example.com",
    )
    store.save(creds)

    loaded = store.get("auth0|runner-1")
    assert loaded is not None
    assert loaded.garmin_personal_api_key == "GCDC_secret_key"
    assert loaded.public_summary()["has_personal_api_key"] is True
    assert "GCDC_secret_key" not in str(loaded.public_summary())

    # Wrong encryption key cannot decrypt
    wrong_store = EncryptedUserStore(database_url=db_url, encryption_key="wrong-key")
    with pytest.raises(ValueError, match="Failed to decrypt"):
        wrong_store.get("auth0|runner-1")

    assert store.delete("auth0|runner-1") is True
    assert store.get("auth0|runner-1") is None


def test_monthly_averages_and_year_in_sport():
    activities = [
        {
            "activityName": "Hill Climb",
            "startTimeLocal": "2026-10-01 07:00:00",
            "distance": 10000.0,
            "duration": 3000.0,
            "elevationGain": 320.0,
            "averageHR": 155,
            "vO2MaxValue": 55.0,
        },
        {
            "activityName": "Easy Recovery",
            "startTimeLocal": "2026-10-02 07:00:00",
            "distance": 5000.0,
            "duration": 1600.0,
            "elevationGain": 40.0,
            "averageHR": 140,
        },
        {
            "activityName": "November Long Run",
            "startTimeLocal": "2026-11-10 07:00:00",
            "distance": 21100.0,
            "duration": 6300.0,
            "elevationGain": 210.0,
            "averageHR": 152,
        },
    ]

    analysis = analyze_running_history(activities)
    assert "2026-10" in analysis["monthly_rollups"]
    assert "2026-11" in analysis["monthly_rollups"]
    assert analysis["weekly_averages"]["active_weeks"] == 2
    assert analysis["monthly_averages"]["active_months"] == 2

    yis = build_year_in_sport(activities, year=2026)
    assert yis["year"] == 2026
    assert yis["total_runs"] == 3
    assert yis["active_days"] == 3
    assert yis["longest_streak_days"] == 2
    assert yis["longest_run"]["activityName"] == "November Long Run"
    assert yis["biggest_climb"]["activityName"] == "Hill Climb"
    assert len(yis["monthly_breakdown"]) == 12
    assert yis["most_active_month"]["label"] == "Nov"


def test_cloud_app_serves_ui_credentials_yis_and_oauth_metadata(tmp_path):
    settings = Settings(
        mcp_auth_mode="local",
        mcp_public_url="https://garmin-coach.onrender.com",
        database_url=f"sqlite:///{tmp_path / 'cloud.db'}",
        encryption_key="test-key",
    )
    connector = MagicMock()
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = False
    connector.settings = settings
    connector.get_activities.return_value = {
        "source": "personal_api",
        "data": [
            {
                "activityName": "Morning 10K",
                "startTimeLocal": "2026-12-01 06:30:00",
                "distance": 10000.0,
                "duration": 2900.0,
                "elevationGain": 120.0,
                "averageHR": 158,
            }
        ],
    }

    app = create_cloud_app(settings, connector=connector)
    with TestClient(app) as client:
        # Web UI
        r_idx = client.get("/")
        assert r_idx.status_code == 200
        assert "Coach Orren" in r_idx.text

        # Save & read per-user credentials
        r_save = client.post(
            "/api/credentials",
            headers={"X-User-Id": "user-42"},
            json={"garmin_personal_api_key": "GCDC_user42", "garmin_personal_api_key_expires_at": "2027-12-08"},
        )
        assert r_save.status_code == 200
        assert r_save.json()["has_personal_api_key"] is True

        r_get = client.get("/api/credentials", headers={"X-User-Id": "user-42"})
        assert r_get.status_code == 200
        assert r_get.json()["configured"] is True

        # Year in Sport API
        r_yis = client.get("/api/year-in-sport?year=2026")
        assert r_yis.status_code == 200
        assert r_yis.json()["total_runs"] == 1

        # OAuth discovery from mounted MCP app
        r_meta = client.get("/.well-known/oauth-authorization-server")
        assert r_meta.status_code == 200
        assert r_meta.json()["issuer"] == "https://garmin-coach.onrender.com/"
