"""Safe Code Mode ('search' + 'execute' batch) engine for the Garmin MCP server.

Collapses 18 discrete MCP tools into 2 compact tools (`search_garmin_tools` and
`execute_garmin_batch`) to cut schema token overhead (~85%), batch multi-step
Garmin queries into a single round-trip, and project/compact payloads server-side
without using `eval`/`exec` (zero RCE risk in multi-user cloud deployments).
"""

from __future__ import annotations

from typing import Any, Callable

MAX_BATCH_CALLS = 15

ACTIVITY_SUMMARY_FIELDS = (
    "activityId",
    "activityName",
    "startTimeLocal",
    "distance",
    "duration",
    "averageHR",
    "maxHR",
    "elevationGain",
    "vO2MaxValue",
)

GARMIN_OPERATION_CATALOG: list[dict[str, Any]] = [
    {
        "op": "get_activities",
        "category": "read",
        "auth": "personal_api",
        "args": {"start": "int=0", "limit": "int=20"},
        "desc": "List recent Garmin Connect activities.",
    },
    {
        "op": "analyze_recent_runs",
        "category": "analytics",
        "auth": "personal_api",
        "args": {"limit": "int=50"},
        "desc": "Weekly/yearly rollups, aerobic efficiency, VO2 max, and best efforts.",
    },
    {
        "op": "get_daily_summary",
        "category": "read",
        "auth": "personal_api",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "Daily steps, calories, and distance summary.",
    },
    {
        "op": "get_sleep",
        "category": "recovery",
        "auth": "personal_api",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "Daily sleep duration, stages, and sleep score.",
    },
    {
        "op": "get_hrv",
        "category": "recovery",
        "auth": "personal_api",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "Daily Heart Rate Variability (HRV) summary and status.",
    },
    {
        "op": "get_body_battery",
        "category": "recovery",
        "auth": "personal_api",
        "args": {"start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD (optional)"},
        "desc": "Body Battery charged/drained report for a date or range.",
    },
    {
        "op": "get_heart_rate_zones",
        "category": "read",
        "auth": "personal_api",
        "args": {},
        "desc": "User's configured Garmin heart rate zones.",
    },
    {
        "op": "get_vo2_max",
        "category": "analytics",
        "auth": "personal_api",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "VO2 max (maxmet) metrics for a date.",
    },
    {
        "op": "get_morning_report_block",
        "category": "briefing",
        "auth": "personal_api",
        "args": {"calendar_date": "YYYY-MM-DD (optional)"},
        "desc": "Compact 3-4 bullet block for Gemini's native Morning Report.",
    },
    {
        "op": "get_training_readiness",
        "category": "recovery",
        "auth": "web_sso",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "Training Readiness score and factors (requires Web/SSO).",
    },
    {
        "op": "get_training_status",
        "category": "analytics",
        "auth": "web_sso",
        "args": {"calendar_date": "YYYY-MM-DD"},
        "desc": "Training Status and load balance (requires Web/SSO).",
    },
    {
        "op": "get_calendar_month",
        "category": "calendar",
        "auth": "web_sso",
        "args": {"year": "int", "month": "int (1-12)"},
        "desc": "Garmin Connect calendar items for a year and month (requires Web/SSO).",
    },
    {
        "op": "list_workouts",
        "category": "workouts",
        "auth": "web_sso",
        "args": {"start": "int=0", "limit": "int=20"},
        "desc": "List saved structured workouts (requires Web/SSO).",
    },
    {
        "op": "create_workout",
        "category": "workouts",
        "auth": "web_sso",
        "args": {"workout": "WorkoutSpec dict", "schedule_date": "YYYY-MM-DD (optional)", "dry_run": "bool=False"},
        "desc": "Compile and create (optionally schedule) a structured workout.",
    },
    {
        "op": "schedule_workout",
        "category": "workouts",
        "auth": "web_sso",
        "args": {"workout_id": "int", "calendar_date": "YYYY-MM-DD", "dry_run": "bool=False"},
        "desc": "Schedule an existing workout ID on a date.",
    },
    {
        "op": "delete_workout",
        "category": "workouts",
        "auth": "web_sso",
        "args": {"workout_id": "int", "dry_run": "bool=False"},
        "desc": "Delete a structured workout by ID.",
    },
    {
        "op": "list_coaching_skills",
        "category": "coaching",
        "auth": "none",
        "args": {},
        "desc": "List available Coach Orren coaching playbooks.",
    },
    {
        "op": "get_coaching_skill",
        "category": "coaching",
        "auth": "none",
        "args": {"skill_id": "str"},
        "desc": "Get full coaching playbook instructions by skill_id.",
    },
]


def search_operations(query: str = "") -> dict[str, Any]:
    """Filter the compact Garmin operation catalog by keyword(s)."""
    q = (query or "").strip().lower()
    if not q:
        matches = GARMIN_OPERATION_CATALOG
    else:
        tokens = [t for t in q.replace(",", " ").split() if t]
        matches = []
        for entry in GARMIN_OPERATION_CATALOG:
            haystack = " ".join(
                [
                    entry["op"],
                    entry["category"],
                    entry["auth"],
                    entry["desc"],
                    " ".join(entry["args"].keys()),
                ]
            ).lower()
            if any(tok in haystack for tok in tokens):
                matches.append(entry)

    return {
        "total_available": len(GARMIN_OPERATION_CATALOG),
        "matched": len(matches),
        "operations": matches,
        "usage": (
            "Pass matching `op` names to `execute_garmin_batch(calls=[{\"id\": \"...\", \"op\": \"...\", "
            "\"args\": {...}, \"fields\": [...]}], summary_only=True)` to run up to 15 calls in one round-trip."
        ),
    }


def _project_value(value: Any, fields: list[str] | None, limit_items: int | None) -> Any:
    if isinstance(value, list):
        items = value[:limit_items] if (limit_items is not None and limit_items >= 0) else value
        if fields:
            return [{k: item[k] for k in fields if k in item} if isinstance(item, dict) else item for item in items]
        return items
    if isinstance(value, dict) and fields:
        return {k: value[k] for k in fields if k in value}
    return value


def _compact_op_data(op: str, data: Any) -> Any:
    """Trim verbose Garmin API payloads when `summary_only=True`."""
    if op == "get_activities" and isinstance(data, list):
        compact = []
        for act in data:
            if not isinstance(act, dict):
                compact.append(act)
                continue
            row = {k: act[k] for k in ACTIVITY_SUMMARY_FIELDS if k in act}
            if isinstance(act.get("activityType"), dict) and act["activityType"].get("typeKey"):
                row["type"] = act["activityType"]["typeKey"]
            compact.append(row)
        return compact
    if op == "get_sleep" and isinstance(data, dict) and isinstance(data.get("dailySleepDTO"), dict):
        dto = data["dailySleepDTO"]
        return {
            "calendarDate": dto.get("calendarDate"),
            "sleepTimeSeconds": dto.get("sleepTimeSeconds"),
            "deepSleepSeconds": dto.get("deepSleepSeconds"),
            "remSleepSeconds": dto.get("remSleepSeconds"),
            "sleepScore": (dto.get("sleepScores") or {}).get("overall", {}).get("value"),
        }
    if op == "get_hrv" and isinstance(data, dict) and isinstance(data.get("hrvSummary"), dict):
        return data["hrvSummary"]
    return data


def _apply_projection(
    op: str,
    payload: Any,
    *,
    fields: list[str] | None,
    limit_items: int | None,
    summary_only: bool,
) -> Any:
    # Connector responses wrap payloads as {"source": ..., "data": ...}
    if isinstance(payload, dict) and "data" in payload and "error" not in payload:
        inner = payload["data"]
        if summary_only and not fields:
            inner = _compact_op_data(op, inner)
        inner = _project_value(inner, fields, limit_items)
        out = dict(payload)
        out["data"] = inner
        return out
    if summary_only and not fields:
        payload = _compact_op_data(op, payload)
    return _project_value(payload, fields, limit_items)


def execute_batch(
    calls: list[dict[str, Any]],
    handlers: dict[str, Callable[..., Any]],
    *,
    summary_only: bool = False,
) -> dict[str, Any]:
    """Execute a validated batch of allowlisted Garmin operations with per-call error isolation."""
    if not isinstance(calls, list) or not calls:
        return {"error": "invalid_batch", "message": "`calls` must be a non-empty list of operation objects."}
    if len(calls) > MAX_BATCH_CALLS:
        return {
            "error": "batch_too_large",
            "message": f"At most {MAX_BATCH_CALLS} operations may be executed in a single batch (got {len(calls)}).",
        }

    results: dict[str, Any] = {}
    ok_count = 0
    err_count = 0

    for idx, spec in enumerate(calls):
        if not isinstance(spec, dict):
            results[f"call_{idx}"] = {"error": "invalid_call", "message": "Each call entry must be a JSON object."}
            err_count += 1
            continue

        op = str(spec.get("op") or "").strip()
        call_id = str(spec.get("id") or op or f"call_{idx}")
        if call_id in results:
            call_id = f"{call_id}_{idx}"

        handler = handlers.get(op)
        if handler is None:
            results[call_id] = {
                "error": "unknown_operation",
                "message": f"Unknown operation {op!r}. Call `search_garmin_tools` to discover valid `op` names.",
            }
            err_count += 1
            continue

        raw_args = spec.get("args") or {}
        if not isinstance(raw_args, dict):
            results[call_id] = {"error": "invalid_args", "message": "`args` must be a JSON object."}
            err_count += 1
            continue

        fields = spec.get("fields")
        if fields is not None and (not isinstance(fields, list) or not all(isinstance(f, str) for f in fields)):
            fields = None
        limit_items = spec.get("limit_items")
        if not isinstance(limit_items, int):
            limit_items = None

        try:
            raw_result = handler(**raw_args)
            projected = _apply_projection(
                op,
                raw_result,
                fields=fields,
                limit_items=limit_items,
                summary_only=summary_only,
            )
            results[call_id] = projected
            if isinstance(projected, dict) and "error" in projected:
                err_count += 1
            else:
                ok_count += 1
        except TypeError as exc:
            results[call_id] = {"error": "invalid_args", "message": str(exc)}
            err_count += 1
        except Exception as exc:
            results[call_id] = {"error": "execution_error", "message": str(exc)}
            err_count += 1

    return {
        "ok": ok_count,
        "errors": err_count,
        "results": results,
    }
