"""Unit tests for Global Tools/hooks/session-guard.py (0-token PreInvocation hook)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

HOOK_PATH = Path(__file__).resolve().parents[1] / "hooks" / "session-guard.py"


def _load_hook():
    spec = importlib.util.spec_from_file_location("session_guard", HOOK_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_transcript(path: Path, size_bytes: int) -> str:
    path.write_bytes(b"x" * size_bytes)
    return str(path)


def test_small_chat_allows(tmp_path: Path):
    sg = _load_hook()
    transcript = _make_transcript(tmp_path / "t.jsonl", 10_000)
    res = sg.evaluate_payload(
        {
            "conversationId": "c1",
            "transcriptPath": transcript,
            "modelName": "gemini-flash",
            "lastUserInput": "Fix this typo",
            "invocationNum": 0,
            "initialNumSteps": 5,
            "artifactDirectoryPath": str(tmp_path),
        },
        state_path=tmp_path / "state.json",
    )
    assert res == {}


def test_broken_compact_terminates_at_zero_tokens(tmp_path: Path):
    sg = _load_hook()
    res = sg.evaluate_payload(
        {
            "conversationId": "c2",
            "lastUserInput": "/compact & read brain.md",
            "invocationNum": 0,
            "initialNumSteps": 3,
        },
        state_path=tmp_path / "state.json",
    )
    assert res["terminationBehavior"] == "terminate"
    msg = res["injectSteps"][0]["errorMessage"]["userMessage"]
    assert "/compact" in msg
    assert "by itself" in msg
    assert "WHY-STOPPED.md" in msg
    assert sg.WHY_STOPPED_PATH.is_file()


def test_pure_compact_alone_allows(tmp_path: Path):
    sg = _load_hook()
    res = sg.evaluate_payload(
        {
            "conversationId": "c3",
            "lastUserInput": "  /compact   ",
            "invocationNum": 0,
            "initialNumSteps": 50,
            "modelName": "claude-opus-4.5",
        },
        state_path=tmp_path / "state.json",
    )
    assert res == {}


def test_heavy_chat_plus_heavy_model_terminates(tmp_path: Path):
    sg = _load_hook()
    transcript = _make_transcript(tmp_path / "heavy.jsonl", 220_000)
    res = sg.evaluate_payload(
        {
            "conversationId": "c4",
            "transcriptPath": transcript,
            "modelName": "claude-opus-4.5",
            "lastUserInput": "Let's refactor the router",
            "invocationNum": 0,
            "initialNumSteps": 45,
        },
        state_path=tmp_path / "state.json",
    )
    assert res["terminationBehavior"] == "terminate"
    msg = res["injectSteps"][0]["errorMessage"]["userMessage"]
    assert "handoff" in msg
    assert "override-guard" in msg
    assert "WHY-STOPPED.md" in msg


def test_heavy_chat_plus_heavy_model_with_override_allows(tmp_path: Path):
    sg = _load_hook()
    transcript = _make_transcript(tmp_path / "heavy.jsonl", 220_000)
    res = sg.evaluate_payload(
        {
            "conversationId": "c5",
            "transcriptPath": transcript,
            "modelName": "claude-opus-4.5",
            "lastUserInput": "Please continue override-guard",
            "invocationNum": 0,
            "initialNumSteps": 45,
        },
        state_path=tmp_path / "state.json",
    )
    assert res.get("terminationBehavior") != "terminate"


def test_yellow_threshold_nudge_debounces_per_bucket(tmp_path: Path):
    sg = _load_hook()
    state_path = tmp_path / "state.json"
    t170 = _make_transcript(tmp_path / "t170.jsonl", 170_000)

    first = sg.evaluate_payload(
        {
            "conversationId": "c6",
            "transcriptPath": t170,
            "modelName": "gemini-flash",
            "lastUserInput": "Continue working",
            "invocationNum": 0,
            "initialNumSteps": 20,
        },
        state_path=state_path,
    )
    assert "injectSteps" in first
    assert "user_markdown" in first["injectSteps"][0]["systemMessage"]["metadata"]

    # Same bucket should be debounced
    second = sg.evaluate_payload(
        {
            "conversationId": "c6",
            "transcriptPath": t170,
            "modelName": "gemini-flash",
            "lastUserInput": "Next step",
            "invocationNum": 0,
            "initialNumSteps": 22,
        },
        state_path=state_path,
    )
    assert second == {}

    # Crossing into bucket 2 (>=250 KB) should nudge once more
    t260 = _make_transcript(tmp_path / "t260.jsonl", 260_000)
    third = sg.evaluate_payload(
        {
            "conversationId": "c6",
            "transcriptPath": t260,
            "modelName": "gemini-flash",
            "lastUserInput": "One more tweak",
            "invocationNum": 0,
            "initialNumSteps": 25,
        },
        state_path=state_path,
    )
    assert "injectSteps" in third
    assert "handoff" in third["injectSteps"][0]["systemMessage"]["metadata"]["user_markdown"]


def test_nonzero_invocation_num_is_ignored(tmp_path: Path):
    sg = _load_hook()
    res = sg.evaluate_payload(
        {
            "conversationId": "c7",
            "lastUserInput": "/compact & read brain.md",
            "invocationNum": 1,
            "initialNumSteps": 99,
            "modelName": "claude-opus-4.5",
        },
        state_path=tmp_path / "state.json",
    )
    assert res == {}


def test_hook_opportunity_nudge_caps_at_two(tmp_path: Path):
    sg = _load_hook()
    state_path = tmp_path / "state.json"

    for i in range(2):
        res = sg.evaluate_payload(
            {
                "conversationId": "c8",
                "modelName": "gemini-flash",
                "lastUserInput": f"always remember to run pytest (#{i})",
                "invocationNum": 0,
                "initialNumSteps": 4,
            },
            state_path=state_path,
        )
        assert "injectSteps" in res
        assert "Hook Nudge" in res["injectSteps"][0]["systemMessage"]["systemMessage"]

    third = sg.evaluate_payload(
        {
            "conversationId": "c8",
            "modelName": "gemini-flash",
            "lastUserInput": "don't forget to run pytest again",
            "invocationNum": 0,
            "initialNumSteps": 6,
        },
        state_path=state_path,
    )
    assert third == {}


def _make_jsonl_transcript(path: Path, last_entry: dict, pad_bytes: int = 220_000) -> str:
    import json

    filler = json.dumps({"step_index": 0, "type": "GENERIC", "content": "p" * pad_bytes})
    path.write_text(filler + "\n" + json.dumps(last_entry) + "\n", encoding="utf-8")
    return str(path)


def test_reactive_wakeup_after_planner_response_allows(tmp_path: Path):
    sg = _load_hook()
    transcript = _make_jsonl_transcript(
        tmp_path / "wakeup.jsonl",
        {"step_index": 71, "type": "PLANNER_RESPONSE", "source": "MODEL"},
    )
    res = sg.evaluate_payload(
        {
            "conversationId": "c9",
            "transcriptPath": transcript,
            "modelName": "gemini-helium-high",
            "lastUserInput": "go",
            "invocationNum": 0,
            "initialNumSteps": 72,
        },
        state_path=tmp_path / "state.json",
    )
    assert res == {}


def test_prior_session_guard_error_in_transcript_never_loops(tmp_path: Path):
    sg = _load_hook()
    transcript = _make_jsonl_transcript(
        tmp_path / "error.jsonl",
        {
            "step_index": 72,
            "type": "ERROR_MESSAGE",
            "error": "Session Guard stopped this turn...",
        },
    )
    res = sg.evaluate_payload(
        {
            "conversationId": "c10",
            "transcriptPath": transcript,
            "modelName": "gemini-helium-high",
            "lastUserInput": "go",
            "invocationNum": 0,
            "initialNumSteps": 73,
        },
        state_path=tmp_path / "state.json",
    )
    assert res == {}


def test_same_user_step_index_never_terminates_twice(tmp_path: Path):
    sg = _load_hook()
    state_path = tmp_path / "state.json"
    tpath = tmp_path / "user_step.jsonl"
    transcript = _make_jsonl_transcript(
        tpath,
        {"step_index": 45, "type": "USER_INPUT", "source": "USER_EXPLICIT"},
    )
    payload = {
        "conversationId": "c11",
        "transcriptPath": transcript,
        "modelName": "gemini-helium-high",
        "lastUserInput": "do the thing",
        "invocationNum": 0,
        "initialNumSteps": 46,
    }
    first = sg.evaluate_payload(payload, state_path=state_path, now=1000.0)
    assert first.get("terminationBehavior") == "terminate"

    # Retry of the same USER_INPUT step index must fail open even after cooldown.
    second = sg.evaluate_payload(payload, state_path=state_path, now=1030.0)
    assert second == {}

    # A brand new USER_INPUT step index should be gated normally again.
    import json

    with tpath.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"step_index": 47, "type": "USER_INPUT", "source": "USER_EXPLICIT"}) + "\n")
    third = sg.evaluate_payload(payload, state_path=state_path, now=1030.0)
    assert third.get("terminationBehavior") == "terminate"


def test_rapid_retry_without_jsonl_breaks_loop(tmp_path: Path):
    sg = _load_hook()
    state_path = tmp_path / "state.json"
    transcript = _make_transcript(tmp_path / "synthetic.jsonl", 220_000)
    payload = {
        "conversationId": "c12",
        "transcriptPath": transcript,
        "modelName": "claude-opus-4.5",
        "lastUserInput": "refactor everything",
        "invocationNum": 0,
        "initialNumSteps": 45,
    }
    first = sg.evaluate_payload(payload, state_path=state_path, now=2000.0)
    assert first.get("terminationBehavior") == "terminate"

    rapid_retry = sg.evaluate_payload(payload, state_path=state_path, now=2001.0)
    assert rapid_retry == {}

    later = sg.evaluate_payload(payload, state_path=state_path, now=2015.0)
    assert later.get("terminationBehavior") == "terminate"
