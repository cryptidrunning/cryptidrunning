"""Unit tests for web_app.py and cli.py."""

from unittest.mock import MagicMock

from starlette.testclient import TestClient

from garmin_gemini_mcp.cli import main_coach
from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.web_app import create_web_app


def test_web_app_routes(tmp_path):
    settings = Settings(
        gemini_api_key="fake-gemini-key",
        gemini_model="gemini-4-hydrogen",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
    )
    connector = MagicMock()
    connector.settings = settings
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = True
    connector.web_client.start_browser_login.return_value = {"status": "mfa_required"}
    connector.web_client.complete_mfa.return_value = {"status": "authenticated"}
    connector.get_activities.return_value = {
        "source": "personal_api",
        "data": [
            {
                "activityName": "Morning Run",
                "startTimeLocal": "2026-10-20 06:00:00",
                "distance": 5000.0,
                "duration": 1500.0,
                "averageHR": 145,
            }
        ],
    }

    fake_genai = MagicMock()
    fake_genai.models.generate_content.return_value = MagicMock(text="Great consistency! Try a 20m tempo.")

    app = create_web_app(settings, connector=connector, genai_client_factory=lambda _k: fake_genai)
    client = TestClient(app)

    r_idx = client.get("/")
    assert r_idx.status_code == 200
    assert "Coach Orren" in r_idx.text
    assert "/static/orren-logo.png" in r_idx.text

    r_logo = client.get("/static/orren-logo.png")
    assert r_logo.status_code == 200
    assert r_logo.headers["content-type"] == "image/png"
    assert len(r_logo.content) > 1000

    r_fav = client.get("/favicon.ico")
    assert r_fav.status_code == 200
    assert r_fav.headers["content-type"] == "image/png"

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_login = client.post("/api/auth/login", json={"email": "a@b.com", "password": "pw"})
    assert r_login.json()["status"] == "mfa_required"

    r_mfa = client.post("/api/auth/mfa", json={"code": "654321"})
    assert r_mfa.json()["status"] == "authenticated"

    r_analytics = client.get("/api/analytics")
    assert r_analytics.status_code == 200
    assert r_analytics.json()["total_runs"] == 1

    r_rpg = client.get("/api/rpg-stats")
    assert r_rpg.status_code == 200
    assert r_rpg.json()["hero_title"] == "Cryptid-Running Garmin Worm"
    assert len(r_rpg.json()["stat_tree"]) == 4
    assert len(r_rpg.json()["achievements"]) >= 5

    r_coach = client.post("/api/coach", json={"prompt": "What should I run tomorrow?", "skill_id": "weekly_checkin"})
    assert r_coach.status_code == 200
    assert "tempo" in r_coach.json()["reply"]

    r_skills = client.get("/api/skills")
    assert r_skills.status_code == 200
    assert len(r_skills.json()["skills"]) == 8

    r_rp = client.get("/api/runner-profile")
    assert r_rp.status_code == 200
    assert r_rp.json()["total_runs"] == 1

    r_cyc = client.get("/api/cycles")
    assert r_cyc.status_code == 200
    assert r_cyc.json()["cycles"] == []

    r_add_cyc = client.post(
        "/api/cycles",
        json={"name": "Fall 50K Trail", "priority": "A", "race_date": "2027-10-15", "blocks": [{"name": "Vert Build", "weeks": "Weeks 1-4"}]},
    )
    assert r_add_cyc.status_code == 200
    assert r_add_cyc.json()["cycle"]["name"] == "Fall 50K Trail"

    r_prof = client.post("/api/profile", json={"athlete_profile": "A Goal: Boston Marathon 2027"})
    assert r_prof.status_code == 200
    assert r_prof.json()["has_athlete_profile"] is True
    assert "Boston Marathon" in client.get("/api/profile").json()["athlete_profile"]


def test_cli_coach_help_returns_zero():
    assert main_coach([]) == 0


def test_daily_chat_limit_and_byok_bypass(tmp_path):
    settings = Settings(
        gemini_api_key="server-shared-key",
        gemini_model="gemini-3.5-flash-lite",
        database_url=f"sqlite:///{tmp_path / 'limit.db'}",
        daily_chat_limit=1,
    )
    connector = MagicMock()
    connector.settings = settings
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = False
    connector.get_activities.return_value = {"source": "personal_api", "data": []}

    seen_keys: list[str] = []

    def fake_factory(api_key: str):
        seen_keys.append(api_key)
        m = MagicMock()
        m.models.generate_content.return_value = MagicMock(text="Solid aerobic effort.")
        return m

    app = create_web_app(settings, connector=connector, genai_client_factory=fake_factory)
    client = TestClient(app)

    # 1st shared call passes and decrements remaining from 1 -> 0
    r1 = client.post("/api/coach", json={"prompt": "Check 1"})
    assert r1.status_code == 200
    assert r1.json()["used_byok"] is False
    assert r1.json()["daily_chat_used"] == 1
    assert r1.json()["daily_chat_remaining"] == 0
    assert seen_keys[-1] == "server-shared-key"

    # 2nd shared call hits daily limit (429) with remaining == 0
    r2 = client.post("/api/coach", json={"prompt": "Check 2"})
    assert r2.status_code == 429
    assert r2.json()["daily_chat_remaining"] == 0
    assert "Daily shared chat limit" in r2.json()["error"]

    # Saving personal BYOK key bypasses the shared daily cap
    r_save = client.post("/api/credentials", json={"gemini_api_key": "user-own-key"})
    assert r_save.status_code == 200
    assert r_save.json()["has_gemini_api_key"] is True

    r3 = client.post("/api/coach", json={"prompt": "Check 3 with BYOK"})
    assert r3.status_code == 200
    assert r3.json()["used_byok"] is True
    assert seen_keys[-1] == "user-own-key"

    # Clearing BYOK restores server key + cap
    r_clear = client.post("/api/credentials", json={"clear_gemini_api_key": True})
    assert r_clear.status_code == 200
    assert r_clear.json()["has_gemini_api_key"] is False
    assert client.post("/api/coach", json={"prompt": "Check 4"}).status_code == 429


def test_alpha_mode_isolation_and_watch_endpoints(tmp_path):
    settings = Settings(
        garmin_personal_api_key="owner-secret-key",
        garmin_email="owner@example.com",
        gemini_api_key="server-key",
        database_url=f"sqlite:///{tmp_path / 'alpha.db'}",
        alpha_mode=True,
    )
    app = create_web_app(settings)
    client = TestClient(app)

    # New friend in ALPHA_MODE must NEVER inherit owner's Garmin key or email
    r_health = client.get("/api/health", headers={"X-User-Id": "auth0|friend-1"})
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["alpha_mode"] is True
    assert body["garmin_api_ok"] is False
    assert body["garmin_email"] is None

    # Watch briefing asks unlinked friend to sync
    r_brief = client.get("/api/watch/briefing", headers={"X-User-Id": "auth0|friend-1"})
    assert r_brief.status_code == 200
    assert r_brief.json()["readiness"] == "SYNC"
    assert len(r_brief.json()["note"]) <= 160

    # Post 1-tap RPE from watch & verify persistence
    r_rpe = client.post(
        "/api/watch/rpe",
        headers={"X-User-Id": "auth0|friend-1"},
        json={"rpe": 5, "feel": "cooked", "note": "Heavy legs after hills"},
    )
    assert r_rpe.status_code == 200
    assert r_rpe.json()["rpe"]["feel"] == "cooked"

    # Invalid feel rejected cleanly
    assert (
        client.post(
            "/api/watch/rpe",
            headers={"X-User-Id": "auth0|friend-1"},
            json={"rpe": 3, "feel": "invalid"},
        ).status_code
        == 400
    )

    # Watch live workout check-in (HR above target)
    r_wk = client.post(
        "/api/watch/checkin",
        headers={"X-User-Id": "auth0|friend-1"},
        json={"mode": "workout", "lap": 3, "hr": 170, "target_hr_max": 164, "use_ai": False},
    )
    assert r_wk.status_code == 200
    assert "HR +6bpm high" in r_wk.json()["cue"]
    assert len(r_wk.json()["cue"]) <= 140

    # Watch race fueling check-in
    r_race = client.post(
        "/api/watch/checkin",
        headers={"X-User-Id": "auth0|friend-1"},
        json={"mode": "race", "distance_mi": 8.0, "hr": 158, "elapsed_min": 48, "use_ai": False},
    )
    assert r_race.status_code == 200
    assert "carbs" in r_race.json()["cue"].lower()

    # Watch reroute check-in with GPS returns Maps handoff URL
    r_route = client.post(
        "/api/watch/checkin",
        headers={"X-User-Id": "auth0|friend-1"},
        json={"mode": "reroute", "lat": 35.79, "lon": -78.78, "note": "cut short 2mi", "use_ai": False},
    )
    assert r_route.status_code == 200
    assert "google.com/maps" in r_route.json()["phone_handoff_url"]
