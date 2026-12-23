#!/usr/bin/env python3
"""0-token Antigravity PreInvocation hook: Session Guard & Hook Nudge.

Pure Python 3 stdlib only. Strictly emits Antigravity PreInvocationHookResult
protojson (top-level keys: `injectSteps`, `terminationBehavior`, or `{}`).
Fails open on any unexpected error so a hook bug never blocks the IDE.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

BROKEN_COMPACT_RE = re.compile(r"^\s*/compact\s+\S+", re.IGNORECASE)
PURE_COMPACT_RE = re.compile(r"^\s*/compact\s*$", re.IGNORECASE)
HEAVY_MODEL_RE = re.compile(r"(opus|claude|gpt|\bpro\b|xhigh|\bhigh\b)", re.IGNORECASE)
FLASH_MODEL_RE = re.compile(r"flash", re.IGNORECASE)
ESCAPE_RE = re.compile(r"\b(handoff|override-guard)\b", re.IGNORECASE)
HANDOFF_WORD_RE = re.compile(r"\bhandoff\b", re.IGNORECASE)
HOOK_NUDGE_RE = re.compile(
    r"\b(always remember|don't forget|dont forget|every time|stop doing|"
    r"remind me|make sure you always|need a nudge)\b",
    re.IGNORECASE,
)

YELLOW_BYTES = 160_000
YELLOW_STEPS = 32
HEAVY_BYTES = 200_000
HEAVY_STEPS = 40
BUCKET2_BYTES = 250_000
BUCKET2_STEPS = 50
MAX_HOOK_NUDGES = 2
TAIL_READ_BYTES = 16_384
TERMINATE_COOLDOWN_SECONDS = 10.0
WHY_STOPPED_PATH = Path(__file__).resolve().with_name("WHY-STOPPED.md")
WHY_STOPPED_URI = WHY_STOPPED_PATH.as_uri()


def _get_transcript_bytes(transcript_path: str) -> int:
    if not transcript_path:
        return 0
    try:
        p = Path(transcript_path)
        if p.is_file():
            return p.stat().st_size
    except OSError:
        pass
    return 0


def _inspect_transcript_tail(transcript_path: str) -> dict[str, Any] | None:
    """Return the parsed JSON object from the last non-empty JSONL line, or None."""
    if not transcript_path:
        return None
    try:
        p = Path(transcript_path)
        if not p.is_file():
            return None
        size = p.stat().st_size
        if size <= 0:
            return None
        with p.open("rb") as fh:
            fh.seek(max(0, size - TAIL_READ_BYTES))
            chunk = fh.read()
        for raw_line in reversed(chunk.decode("utf-8", errors="replace").splitlines()):
            line = raw_line.strip()
            if not line:
                continue
            obj = json.loads(line)
            return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None
    return None


def _resolve_state_path(artifact_dir: str, state_path: Path | None) -> Path | None:
    if state_path is not None:
        return state_path
    if not artifact_dir:
        return None
    return Path(artifact_dir) / "scratch" / ".session_guard_state.json"


def _load_state(path: Path | None) -> dict[str, Any]:
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(path: Path | None, state: dict[str, Any]) -> None:
    if path is None:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except OSError:
        pass


def evaluate_payload(
    payload: dict[str, Any],
    state_path: Path | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Evaluate a PreInvocation payload and return a strict hook result dict."""
    if not isinstance(payload, dict):
        return {}

    invocation_num = payload.get("invocationNum", 0)
    try:
        if int(invocation_num) != 0:
            return {}
    except (TypeError, ValueError):
        return {}

    last_user_input = str(payload.get("lastUserInput") or "")
    model_name = str(payload.get("modelName") or "")
    transcript_path = str(payload.get("transcriptPath") or "")
    artifact_dir = str(payload.get("artifactDirectoryPath") or "")
    conversation_id = str(payload.get("conversationId") or "default")

    try:
        initial_num_steps = int(payload.get("initialNumSteps") or 0)
    except (TypeError, ValueError):
        initial_num_steps = 0

    # Layer 1: Only gate fresh USER_INPUT turns. Background-task wakeups,
    # subagent replies, plan->execute handoffs, and post-error retries are skipped.
    tail = _inspect_transcript_tail(transcript_path)
    if isinstance(tail, dict) and "type" in tail and tail.get("type") != "USER_INPUT":
        return {}

    transcript_bytes = _get_transcript_bytes(transcript_path)
    kb = round(transcript_bytes / 1024)

    resolved_state_path = _resolve_state_path(artifact_dir, state_path)
    state = _load_state(resolved_state_path)
    conv_state = state.get(conversation_id)
    if not isinstance(conv_state, dict):
        conv_state = {}

    current_now = time.time() if now is None else float(now)
    user_step_index: int | None = None
    if (
        isinstance(tail, dict)
        and tail.get("type") == "USER_INPUT"
        and isinstance(tail.get("step_index"), int)
    ):
        user_step_index = tail["step_index"]

    def _should_skip_terminate() -> bool:
        # Layer 2: Same USER_INPUT step index can only be terminated once.
        if (
            user_step_index is not None
            and conv_state.get("last_blocked_user_step") == user_step_index
        ):
            return True
        # Layer 3: Rapid-retry cooldown fallback when no JSONL step index is present.
        last_ts = conv_state.get("last_terminate_ts")
        if (
            conv_state.get("last_terminate_input") == last_user_input
            and last_ts is not None
        ):
            try:
                elapsed = current_now - float(last_ts)
                if 0.0 <= elapsed < TERMINATE_COOLDOWN_SECONDS:
                    return True
            except (TypeError, ValueError):
                pass
        return False

    def _record_terminate() -> None:
        conv_state["last_terminate_input"] = last_user_input
        conv_state["last_terminate_ts"] = current_now
        if user_step_index is not None:
            conv_state["last_blocked_user_step"] = user_step_index
        state[conversation_id] = conv_state
        _save_state(resolved_state_path, state)

    # Rule A — Broken /compact Guard (Hard-Stop at 0 tokens)
    if BROKEN_COMPACT_RE.match(last_user_input):
        if _should_skip_terminate():
            return {}
        _record_terminate()
        return {
            "injectSteps": [
                {
                    "errorMessage": {
                        "userMessage": (
                            "Session Guard stopped this turn before spending quota: "
                            "send `/compact` by itself (no extra words) so Antigravity "
                            "actually compresses the chat. "
                            f"Why? See Global Tools/hooks/WHY-STOPPED.md ({WHY_STOPPED_URI})."
                        )
                    }
                }
            ],
            "terminationBehavior": "terminate",
        }

    # Pure /compact alone is always allowed (even on heavy chats/models).
    if PURE_COMPACT_RE.match(last_user_input):
        return {}

    # Rule B — Heavy Chat + Heavy Model Guard (Hard-Stop at 0 tokens)
    is_heavy_chat = (transcript_bytes >= HEAVY_BYTES) or (initial_num_steps >= HEAVY_STEPS)
    is_heavy_model = bool(HEAVY_MODEL_RE.search(model_name)) and not bool(
        FLASH_MODEL_RE.search(model_name)
    )
    is_escape = bool(ESCAPE_RE.search(last_user_input))

    if is_heavy_chat and is_heavy_model and not is_escape:
        if _should_skip_terminate():
            return {}
        _record_terminate()
        return {
            "injectSteps": [
                {
                    "errorMessage": {
                        "userMessage": (
                            f"Session Guard stopped this turn before spending quota: "
                            f"this chat is heavy ({kb} KB, {initial_num_steps} steps) and "
                            f"running `{model_name}` here can drain your quota in 1 turn. "
                            f"Send `/compact` alone, reply `handoff` to move to a fresh chat "
                            f"automatically, or include `override-guard` to proceed anyway. "
                            f"Why? See Global Tools/hooks/WHY-STOPPED.md ({WHY_STOPPED_URI})."
                        )
                    }
                }
            ],
            "terminationBehavior": "terminate",
        }

    inject_steps: list[dict[str, Any]] = []
    handoff_bucket = int(conv_state.get("handoff_bucket", 0) or 0)
    hook_nudge_count = int(conv_state.get("hook_nudge_count", 0) or 0)
    state_dirty = False

    # Rule C — Auto-Handoff Nudge (Debounced per conversation + threshold bucket)
    is_yellow = (transcript_bytes >= YELLOW_BYTES) or (initial_num_steps >= YELLOW_STEPS)
    skip_yellow = bool(HANDOFF_WORD_RE.search(last_user_input)) or bool(
        PURE_COMPACT_RE.match(last_user_input)
    )
    if is_yellow and not skip_yellow:
        if (transcript_bytes >= BUCKET2_BYTES) or (initial_num_steps >= BUCKET2_STEPS):
            bucket = 2
        else:
            bucket = 1
        if handoff_bucket < bucket:
            conv_state["handoff_bucket"] = bucket
            state_dirty = True
            inject_steps.append(
                {
                    "systemMessage": {
                        "systemMessage": (
                            "Session Guard: This conversation is getting long. At the end of "
                            "your reply, include a 1-line offer: 'Reply `handoff` and I will "
                            "automatically pack everything up and move us to a fresh chat.'"
                        ),
                        "metadata": {
                            "user_markdown": (
                                f"> **Session Guard:** This chat is getting long "
                                f"(~{kb} KB, {initial_num_steps} steps). Reply **`handoff`** "
                                f"when ready and I'll move us to a fresh chat automatically."
                            )
                        },
                    }
                }
            )

    # Rule D — Recurring-Friction "Hook Opportunity" Nudge (Max 2 per conversation)
    if HOOK_NUDGE_RE.search(last_user_input) and hook_nudge_count < MAX_HOOK_NUDGES:
        conv_state["hook_nudge_count"] = hook_nudge_count + 1
        state_dirty = True
        inject_steps.append(
            {
                "systemMessage": {
                    "systemMessage": (
                        "Hook Nudge: The user just expressed a recurring rule or workflow "
                        "friction. After addressing their request, add a concise 1-line "
                        "**Hook Nudge** recommending whether this should become a 0-token "
                        "deterministic hook in `hooks.json` (naming the event: PreInvocation "
                        "/ PreToolUse / PostToolUse / SessionStart) and offer to wire it up."
                    )
                }
            }
        )

    if state_dirty:
        state[conversation_id] = conv_state
        _save_state(resolved_state_path, state)

    if not inject_steps:
        return {}
    return {"injectSteps": inject_steps}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        result = evaluate_payload(payload)
        sys.stdout.write(json.dumps(result))
    except Exception:
        # Fail open so a hook issue never locks the user out of their chat.
        sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
