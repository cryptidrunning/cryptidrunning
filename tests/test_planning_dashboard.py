"""Tests for the 6-window Planning Dashboard (/planner) with tmp_path isolation."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from cryptography.fernet import Fernet
from starlette.testclient import TestClient

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.planning_dashboard import (
    build_default_planner_state,
    compute_karvonen_zones,
    compute_rhr_red_flag,
    derive_schedule_weeks,
)
from garmin_gemini_mcp.user_store import EncryptedUserStore
from garmin_gemini_mcp.web_app import create_web_app


def _make_app(tmp_path: Path, captured: list[str] | None = None, reply_text: str = "Updated plan note."):
    db_path = tmp_path / "users.db"
    fernet_key = Fernet.generate_key().decode("utf-8")
    settings = Settings(
        gemini_api_key="fake-gemini-key",
        database_url=f"sqlite:///{db_path}",
        credentials_encryption_key=fernet_key,
        alpha_mode=True,
    )
    store = EncryptedUserStore(database_url=settings.database_url, encryption_key=fernet_key)

    def fake_factory(_api_key: str):
        class FakeModels:
            def generate_content(self, *, model: str, contents: str):
                if captured is not None:
                    captured.append(contents)
                return SimpleNamespace(text=reply_text)

        return SimpleNamespace(models=FakeModels())

    return create_web_app(settings, user_store=store, genai_client_factory=fake_factory)


def test_karvonen_and_red_flag_helpers():
    zones = compute_karvonen_zones(38, 167)
    assert len(zones) == 5
    assert zones[0]["low_bpm"] == 102
    assert zones[4]["high_bpm"] == 167

    state = build_default_planner_state(rhr=50, max_hr=180)
    assert len(state["daily_log"]) == 112
    assert len(derive_schedule_weeks(state)) == 16
    assert compute_rhr_red_flag(state)["triggered"] is False

    for i in range(3):
        state["daily_log"][i]["resting_hr"] = 58
    rf = compute_rhr_red_flag(state)
    assert rf["triggered"] is True
    assert rf["streak"] == 3


def test_planner_api_layout_isolation_and_coach_patch(tmp_path: Path):
    captured: list[str] = []
    patch_reply = (
        "Swapped Thursday to an easy treadmill run.\n\n"
        "```plan_patch\n"
        '{"daily_updates": [{"date": "2026-12-24", "planned": "Easy 4 mi Treadmill"}]}\n'
        "```"
    )
    app = _make_app(tmp_path, captured=captured, reply_text=patch_reply)
    client = TestClient(app)

    alice = {"X-User-Id": "alice"}
    bob = {"X-User-Id": "bob"}

    # Entry point exists on landing page & /planner renders
    assert "Open Planning Dashboard" in client.get("/").text
    planner_html = client.get("/planner").text
    assert "Planning Dashboard" in planner_html
    assert "Customize Windows" in planner_html

    # Load default planner for alice
    res = client.get("/api/planner", headers=alice)
    assert res.status_code == 200
    data = res.json()
    assert len(data["schedule_weeks"]) == 16
    assert len(data["hr_zones"]) == 5
    first_date = data["state"]["daily_log"][0]["date"]

    # Update layout, HR, daily log workout, and checklist for alice
    upd = client.post(
        "/api/planner",
        json={
            "meta": {"rhr": 45, "max_hr": 185, "tier": "advanced"},
            "layout": {"order": ["hr_zones", "schedule"], "hidden": ["strength"]},
            "daily_updates": [{"date": first_date, "planned": "Custom Mobility Session"}],
            "checklist_updates": [{"id": "mon-reg", "done": True}],
        },
        headers=alice,
    )
    assert upd.status_code == 200
    u = upd.json()
    assert u["state"]["meta"]["rhr"] == 45
    assert u["state"]["layout"]["order"][0] == "hr_zones"
    assert "strength" in u["state"]["layout"]["hidden"]
    # Schedule mirrors Daily Log (single source of truth)
    assert u["schedule_weeks"][0]["days"][0]["planned"] == "Custom Mobility Session"
    assert next(i for i in u["state"]["checklist"]["items"] if i["id"] == "mon-reg")["done"] is True

    # Bob is isolated from Alice's edits
    bob_data = client.get("/api/planner", headers=bob).json()
    assert bob_data["state"]["meta"]["rhr"] == 48
    assert bob_data["schedule_weeks"][0]["days"][0]["planned"] != "Custom Mobility Session"

    # Coach endpoint accepts context_ref and extracts plan_patch JSON cleanly
    coach = client.post(
        "/api/coach",
        json={
            "prompt": "Can we swap this to treadmill?",
            "planner_mode": True,
            "context_ref": {"section": "Schedule", "label": "Wk 7 Thu", "text": "Norwegian 4x4"},
            "allow_signal_logging": False,
        },
        headers=alice,
    )
    assert coach.status_code == 200
    c = coach.json()
    assert "plan_patch" not in c["reply"]
    assert c["plan_patch"]["daily_updates"][0]["planned"] == "Easy 4 mi Treadmill"
    assert captured and "Norwegian 4x4" in captured[0]

    # Reset restores defaults
    rst = client.post("/api/planner/reset", headers=alice)
    assert rst.status_code == 200
    assert rst.json()["state"]["meta"]["rhr"] == 48
