"""Tests for Orren Training HQ ('/planner') with tmp_path isolation."""

from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace

from cryptography.fernet import Fernet
from starlette.testclient import TestClient

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.models import WorkoutSpec
from garmin_gemini_mcp.planning_dashboard import (
    SUPPORTED_DISTANCES,
    attach_cycle_races_to_weeks,
    build_command_strip_summary,
    build_default_planner_state,
    build_dial_back_patch,
    classify_workout_day,
    compute_karvonen_zones,
    compute_rhr_red_flag,
    derive_pace_hints,
    derive_schedule_weeks,
    estimate_recent_weekly_miles,
    generate_personalized_plan,
)
from garmin_gemini_mcp.user_store import EncryptedUserStore
from garmin_gemini_mcp.web_app import create_web_app

SHORTHAND_PATTERNS = [
    r"\bBSS\b",
    r"\bRDL\b",
    r"\bRDLs\b",
    r"\bNO ST\b",
    r"\bWk \d",
    r"\brec\b",
    r"\bM \d+-\d+ mi\b",
    r"\bHM \d+-\d+ mi\b",
    r"\bw/",
]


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


def _collect_strings(obj) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for item in obj:
            out.extend(_collect_strings(item))
    elif isinstance(obj, dict):
        for val in obj.values():
            out.extend(_collect_strings(val))
    return out


def test_zero_author_shorthand_in_default_state():
    state = build_default_planner_state(race_name="Goal Race", race_date="2027-04-19", distance="Marathon")
    corpus = "\n".join(
        _collect_strings(state["daily_log"])
        + _collect_strings(state["strength"])
        + _collect_strings(state["fueling"])
        + _collect_strings(state["checklist"])
    )
    for pat in SHORTHAND_PATTERNS:
        match = re.search(pat, corpus)
        assert match is None, f"Found forbidden shorthand {pat!r} in default planner state: {match.group(0)!r}"


def test_karvonen_red_flag_and_command_strip():
    zones = compute_karvonen_zones(38, 167)
    assert len(zones) == 5
    assert zones[0]["low_bpm"] == 102
    assert zones[4]["high_bpm"] == 167

    state = build_default_planner_state(race_name="City Marathon", race_date="2027-04-19", distance="Marathon", rhr=50, max_hr=180)
    assert len(state["daily_log"]) == 112
    weeks = derive_schedule_weeks(state)
    assert len(weeks) == 16
    assert compute_rhr_red_flag(state)["triggered"] is False

    # Normal readiness summary
    first_date = state["daily_log"][0]["date"]
    cs_ok = build_command_strip_summary(state, weeks, zones, compute_rhr_red_flag(state), today_iso=first_date)
    assert cs_ok["current_week"] == 1
    assert cs_ok["readiness_status"] == "READY"
    assert cs_ok["countdown_label"].endswith("to race")
    assert cs_ok["today_workout"] is not None
    assert cs_ok["weekly_volume_pct"] == 0

    # Trigger RHR red flag -> readiness turns RED
    for i in range(3):
        state["daily_log"][i]["resting_hr"] = 58
    rf = compute_rhr_red_flag(state)
    assert rf["triggered"] is True
    assert rf["streak"] == 3
    cs_red = build_command_strip_summary(state, weeks, zones, rf, today_iso=first_date)
    assert cs_red["readiness_status"] == "RED"


def test_classify_workout_day_and_valid_garmin_specs():
    zones = compute_karvonen_zones(48, 182)
    pace_hints = derive_pace_hints([
        {"activityType": {"typeKey": "running"}, "averageSpeed": 3.0},
        {"activityType": {"typeKey": "running"}, "averageSpeed": 3.2},
    ])
    assert "easy" in pace_hints and "marathon" in pace_hints and "threshold" in pace_hints

    state = build_default_planner_state(race_date="2027-04-19", distance="Half Marathon")
    categories_seen: set[str] = set()
    pushable_count = 0
    for row in state["daily_log"]:
        info = classify_workout_day(row["planned"], hr_zones=zones, distance="Half Marathon", pace_hints=pace_hints)
        categories_seen.add(info["category"])
        assert info["hr_target"]
        assert info["pace_target"]
        if info["category"] == "rest":
            assert info["garmin_workout"] is None
        else:
            assert info["garmin_workout"] is not None
            spec = WorkoutSpec.model_validate(info["garmin_workout"])
            assert spec.steps
            pushable_count += 1

    assert pushable_count > 80
    assert {"easy", "quality", "long", "strength", "cross", "rest", "race"} <= categories_seen


def test_planner_hq_api_isolation_push_preview_and_coach_patch(tmp_path: Path):
    captured: list[str] = []
    patch_reply = (
        "Swapped Thursday to an easy treadmill run.\n\n"
        "```plan_patch\n"
        '{"daily_updates": [{"date": "2026-12-24", "planned": "Easy Run: 4 miles on Treadmill"}]}\n'
        "```"
    )
    app = _make_app(tmp_path, captured=captured, reply_text=patch_reply)
    client = TestClient(app)

    alice = {"X-User-Id": "alice"}
    bob = {"X-User-Id": "bob"}

    # Entry point exists on landing page & /planner renders Training HQ
    assert "Open Orren Training HQ" in client.get("/").text
    planner_html = client.get("/planner").text
    for expected in (
        "Orren Training HQ",
        "/static/orren-logo.png",
        "coachTonePrefs",
        "This Week",
        "Block Roadmap",
        "Coach's Playbook",
        "Push to Garmin",
    ):
        assert expected in planner_html, f"Missing {expected!r} in /planner HTML"

    # Load default planner for alice
    res = client.get("/api/planner", headers=alice)
    assert res.status_code == 200
    data = res.json()
    assert len(data["schedule_weeks"]) == 16
    assert len(data["hr_zones"]) == 5
    assert "command_strip" in data
    assert data["command_strip"]["readiness_status"] in ("READY", "GREEN", "YELLOW", "RED")
    assert data["command_strip"]["today_workout"] is not None
    assert "garmin_web_connected" in data

    # Dry-run push endpoint accepts generated garmin_workout from enriched daily_log
    pushable = next(r for r in data["state"]["daily_log"] if r.get("garmin_workout"))
    prev_res = client.post(
        "/api/workouts/push",
        json={"workout": pushable["garmin_workout"], "schedule_date": pushable["date"], "dry_run": True},
        headers=alice,
    )
    assert prev_res.status_code == 200
    assert prev_res.json()["status"] == "preview"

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

    # Coach endpoint accepts context_ref, tone prefs, and extracts plan_patch JSON cleanly
    coach = client.post(
        "/api/coach",
        json={
            "prompt": "Can we swap this to treadmill?",
            "planner_mode": True,
            "tone_mode": "legends",
            "tone_level": 7,
            "context_ref": {"section": "Week 7", "label": "Thursday", "text": "Norwegian 4 × 4 Intervals"},
            "allow_signal_logging": False,
        },
        headers=alice,
    )
    assert coach.status_code == 200
    c = coach.json()
    assert "plan_patch" not in c["reply"]
    assert c["plan_patch"]["daily_updates"][0]["planned"] == "Easy Run: 4 miles on Treadmill"
    assert captured and "Norwegian 4 × 4 Intervals" in captured[0]
    assert "zero shorthand" in captured[0].lower()

    # Reset restores defaults
    rst = client.post("/api/planner/reset", headers=alice)
    assert rst.status_code == 200
    assert rst.json()["state"]["meta"]["rhr"] == 48


def test_generate_personalized_plan_all_distances_safety_and_shorthand():
    zones = compute_karvonen_zones(48, 182)
    configs = [
        ("5K", 6, 3, 6, 2, True, True),
        ("10K", 10, 4, 5, 1, True, False),
        ("Half Marathon", 12, 5, 6, 3, False, True),
        ("Marathon", 16, 4, 5, 2, True, True),
        ("50K / Trail", 20, 6, 5, 2, True, True),
        ("General Base", 8, 3, 6, 2, True, False),
    ]
    assert set(c[0] for c in configs) == set(SUPPORTED_DISTANCES)

    for dist, num_weeks, run_days, lr_day, q_day, inc_st, inc_xt in configs:
        race_date = None if dist == "General Base" else "2027-05-16"
        plan = generate_personalized_plan(
            race_name=f"Test {dist}",
            race_date=race_date,
            distance=dist,
            weeks=num_weeks,
            starting_weekly_miles=22.0,
            goal_focus="high_performance",
            run_days_per_week=run_days,
            long_run_day=lr_day,
            quality_day=q_day,
            include_strength=inc_st,
            include_cross_training=inc_xt,
            rhr=48,
            max_hr=182,
            today_iso="2026-12-23",
        )
        assert len(plan["daily_log"]) == num_weeks * 7
        sched = derive_schedule_weeks(plan)
        assert len(sched) == num_weeks

        # Check safe progression (<=10% ramp on consecutive non-cutback build weeks)
        prev_build = None
        for wk in sched:
            if wk["phase_key"] == "taper":
                break
            target = wk["target_miles"]
            if wk["is_cutback"]:
                assert prev_build is None or target < prev_build
            else:
                if prev_build is not None:
                    assert target <= round(prev_build * 1.10) + 1, f"{dist} wk {wk['week']} jumped {prev_build}->{target}"
                prev_build = target

        # Zero shorthand & valid WorkoutSpec for every non-rest row
        corpus = "\n".join(_collect_strings(plan["daily_log"]) + _collect_strings(plan["checklist"]["pacing_plan"]))
        for pat in SHORTHAND_PATTERNS:
            assert re.search(pat, corpus) is None, f"Forbidden shorthand {pat!r} in {dist} plan"

        for row in plan["daily_log"]:
            info = classify_workout_day(row["planned"], hr_zones=zones, distance=dist)
            if info["category"] == "rest":
                assert info["garmin_workout"] is None
            else:
                spec = WorkoutSpec.model_validate(info["garmin_workout"])
                assert spec.steps


def test_generate_preserves_logged_actuals_and_recent_miles_estimator():
    from datetime import date

    est = estimate_recent_weekly_miles(
        [
            {"activityType": {"typeKey": "running"}, "startTimeLocal": "2026-12-22 07:00:00", "distance": 16093.44},
            {"activityType": {"typeKey": "running"}, "startTimeLocal": "2026-12-08 07:00:00", "distance": 16093.44},
            {"activityType": {"typeKey": "cycling"}, "startTimeLocal": "2026-12-20 07:00:00", "distance": 40000.0},
        ],
        today=date(2026, 12, 23),
    )
    assert est is not None and 7.0 <= est <= 10.0

    existing = generate_personalized_plan(
        race_name="Spring Half",
        race_date="2027-04-18",
        distance="Half Marathon",
        weeks=12,
        today_iso="2026-12-23",
    )
    sample_row = existing["daily_log"][5]
    sample_date = sample_row["date"]
    sample_row["actual_mi"] = 8.4
    sample_row["rpe"] = 6
    sample_row["resting_hr"] = 47
    sample_row["notes"] = "Felt smooth in cool rain"
    existing["checklist"]["items"][0]["done"] = True

    rebuilt = generate_personalized_plan(
        race_name="Spring Half PR",
        race_date="2027-04-18",
        distance="Half Marathon",
        weeks=12,
        run_days_per_week=5,
        existing_state=existing,
        preserve_logged_actuals=True,
        today_iso="2026-12-23",
    )
    match_row = next(r for r in rebuilt["daily_log"] if r["date"] == sample_date)
    assert match_row["actual_mi"] == 8.4
    assert match_row["rpe"] == 6
    assert match_row["resting_hr"] == 47
    assert match_row["notes"] == "Felt smooth in cool rain"
    assert rebuilt["checklist"]["items"][0]["done"] is True


def test_phase_b_generate_api_a_race_sync_bc_roadmap_and_dial_back(tmp_path: Path):
    app = _make_app(tmp_path)
    client = TestClient(app)
    alice = {"X-User-Id": "alice"}
    bob = {"X-User-Id": "bob"}

    planner_html = client.get("/planner").text
    for expected in ("Build My Plan", "wizard-backdrop", "/api/planner/generate", "Dial Back Today"):
        assert expected in planner_html, f"Missing {expected!r} in /planner HTML"

    # Save a B-race tune-up first so we verify A-race sync preserves it.
    b_res = client.post(
        "/api/cycles",
        json={"name": "Coastal 10K Tune-Up", "priority": "B", "distance": "10K", "race_date": "2027-03-07"},
        headers=alice,
    )
    assert b_res.status_code == 200

    # Preview only does not overwrite Alice's saved planner state
    prev = client.post(
        "/api/planner/generate",
        json={
            "race_name": "Bayshore Half Marathon",
            "race_date": "2027-04-11",
            "distance": "Half Marathon",
            "weeks": 12,
            "starting_weekly_miles": 22,
            "goal_focus": "pr",
            "run_days_per_week": 5,
            "long_run_day": 6,
            "quality_day": 2,
            "preview_only": True,
        },
        headers=alice,
    )
    assert prev.status_code == 200
    pv = prev.json()
    assert pv["preview"] is True
    assert pv["total_weeks"] == 12
    assert len(pv["week1_days"]) == 7
    assert len(client.get("/api/planner", headers=alice).json()["schedule_weeks"]) == 16

    # Persist personalized plan and sync A-race to training_cycles_json
    gen = client.post(
        "/api/planner/generate",
        json={
            "race_name": "Bayshore Half Marathon",
            "race_date": "2027-04-11",
            "distance": "Half Marathon",
            "weeks": 12,
            "starting_weekly_miles": 22,
            "goal_focus": "pr",
            "run_days_per_week": 5,
            "long_run_day": 6,
            "quality_day": 2,
            "preview_only": False,
            "sync_a_race": True,
        },
        headers=alice,
    )
    assert gen.status_code == 200
    gd = gen.json()
    assert gd["generated"] is True
    assert len(gd["schedule_weeks"]) == 12
    assert gd["command_strip"]["total_weeks"] == 12
    assert "wizard_defaults" in gd

    # Verify A-race synced AND B-race tune-up preserved & attached to Block Roadmap!
    cycles = client.get("/api/cycles", headers=alice).json()["cycles"]
    assert any(c["priority"] == "A" and c["name"] == "Bayshore Half Marathon" for c in cycles)
    assert any(c["priority"] == "B" and c["name"] == "Coastal 10K Tune-Up" for c in cycles)
    roadmap_races = [r for w in gd["schedule_weeks"] for r in (w.get("races") or [])]
    assert any(r["name"] == "Coastal 10K Tune-Up" and r["priority"] == "B" for r in roadmap_races)
    assert any(r["name"] == "Bayshore Half Marathon" and r["priority"] == "A" for r in roadmap_races)

    # Bob stays completely isolated
    bob_weeks = client.get("/api/planner", headers=bob).json()["schedule_weeks"]
    assert len(bob_weeks) == 16

    # Trigger Phase B.2 Dial Back Today via 3 elevated RHR days
    first_3 = [gd["state"]["daily_log"][i]["date"] for i in range(3)]
    rhr_upd = client.post(
        "/api/planner",
        json={"daily_updates": [{"date": d, "resting_hr": 58} for d in first_3]},
        headers=alice,
    )
    assert rhr_upd.status_code == 200
    rd = rhr_upd.json()
    assert rd["red_flag"]["triggered"] is True
    sug = rd["dial_back_suggestion"]
    # If today's row happens to be rest, verify helper directly on a running workout day too
    if sug["available"]:
        applied = client.post("/api/planner", json=sug["patch"], headers=alice)
        assert applied.status_code == 200
    else:
        fake_cs = {
            "readiness_status": "RED",
            "today_workout": {"date": first_3[0], "category": "quality"},
        }
        direct = build_dial_back_patch(rd["state"], fake_cs, rd["red_flag"])
        assert direct["available"] is True and direct["severity"] == "red"
        applied = client.post("/api/planner", json=direct["patch"], headers=alice)
        assert applied.status_code == 200

    # Also verify attach_cycle_races_to_weeks unit helper directly
    sample_weeks = derive_schedule_weeks(build_default_planner_state(race_date="2027-04-19"))
    d_in_wk3 = sample_weeks[2]["days"][3]["date"]
    attach_cycle_races_to_weeks(
        sample_weeks,
        [{"id": "c1", "name": "River 5K", "priority": "C", "distance": "5K", "race_date": d_in_wk3}],
    )
    assert sample_weeks[2]["races"][0]["name"] == "River 5K"
