"""Tests for 1-Click Sample Runner Data Sandbox Mode (isolated with tmp_path)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from cryptography.fernet import Fernet
from starlette.testclient import TestClient

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.user_store import EncryptedUserStore
from garmin_gemini_mcp.web_app import create_web_app


def _make_app(tmp_path: Path, captured_prompts: list[str] | None = None):
    db_path = tmp_path / "users.db"
    fernet_key = Fernet.generate_key().decode("utf-8")
    settings = Settings(
        gemini_api_key="fake-gemini-key",
        database_url=f"sqlite:///{db_path}",
        credentials_encryption_key=fernet_key,
        alpha_mode=True,
    )
    store = EncryptedUserStore(database_url=settings.database_url, encryption_key=fernet_key)

    def fake_client_factory(_api_key: str):
        class FakeModels:
            def generate_content(self, *, model: str, contents: str):
                if captured_prompts is not None:
                    captured_prompts.append(contents)
                return SimpleNamespace(text="Sample debrief reply.")

        return SimpleNamespace(models=FakeModels())

    return create_web_app(settings, user_store=store, genai_client_factory=fake_client_factory)


def test_sample_mode_lifecycle_and_isolation(tmp_path: Path):
    captured: list[str] = []
    app = _make_app(tmp_path, captured_prompts=captured)
    client = TestClient(app)

    headers_a = {"X-User-Id": "alice"}
    headers_b = {"X-User-Id": "bob"}

    # Initially off
    health = client.get("/api/health", headers=headers_a).json()
    assert health["sample_mode"] is False
    assert health["garmin_api_ok"] is False

    # UI ships the 1-click Sample Data toggle
    html = client.get("/").text
    assert "Try Sample Data" in html
    assert "setSampleMode" in html

    # Enable Sample Mode for alice only
    r = client.post("/api/sample-mode", json={"enabled": True}, headers=headers_a)
    assert r.status_code == 200
    assert r.json() == {"sample_mode": True}

    assert client.get("/api/health", headers=headers_a).json()["sample_mode"] is True
    assert client.get("/api/health", headers=headers_b).json()["sample_mode"] is False

    # Runner profile returns 10 synthetic runs
    prof = client.get("/api/runner-profile?limit=100", headers=headers_a)
    assert prof.status_code == 200
    prof_data = prof.json()
    assert prof_data["sample_mode"] is True
    assert prof_data["total_runs"] == 10
    assert len(prof_data["weekly_series"]) >= 2

    # Debrief card returns available synthetic debrief
    deb = client.get("/api/debrief/latest", headers=headers_a)
    assert deb.status_code == 200
    deb_data = deb.json()
    assert deb_data["available"] is True
    assert deb_data["sample_mode"] is True

    # /api/coach injects sample physiology into prompt
    coach = client.post(
        "/api/coach",
        json={"prompt": "How was my recent training?", "allow_signal_logging": False},
        headers=headers_a,
    )
    assert coach.status_code == 200
    assert captured
    assert "Easy Aerobic Shakeout" in captured[0]
    assert "sample_mode" in captured[0]
    assert "hrvSummary" in captured[0]
    assert "dailySleepDTO" in captured[0]

    # Saving real Garmin credentials exits Sample Mode cleanly
    save = client.post(
        "/api/credentials",
        json={"garmin_personal_api_key": "GCDC_TEST_FAKE_KEY"},
        headers=headers_a,
    )
    assert save.status_code == 200
    after = client.get("/api/health", headers=headers_a).json()
    assert after["sample_mode"] is False
    assert after["garmin_api_ok"] is True
