"""Unit tests for Garmin MCP Code Mode (search_garmin_tools + execute_garmin_batch)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from garmin_gemini_mcp.codemode import MAX_BATCH_CALLS, search_operations
from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.server import create_mcp_server


def _extract_json(call_result) -> dict:
    # MCPServer.call_tool returns CallToolResult(content=[TextContent(text=...)]) or tuple
    content = getattr(call_result, "content", None)
    if content is None and isinstance(call_result, tuple):
        content = call_result[0]
    text = content[0].text
    return json.loads(text)


def test_search_operations_filters_catalog():
    all_ops = search_operations("")
    assert all_ops["total_available"] == 18
    assert all_ops["matched"] == 18

    rec = search_operations("sleep hrv")
    names = {op["op"] for op in rec["operations"]}
    assert "get_sleep" in names
    assert "get_hrv" in names
    assert "delete_workout" not in names


@pytest.mark.asyncio
async def test_code_mode_exposes_only_two_tools_and_batches_safely():
    connector = MagicMock()
    connector.personal_client = MagicMock()
    connector.web_client.is_authenticated = False
    connector.get_activities.return_value = {
        "source": "personal_api",
        "data": [
            {
                "activityId": 101,
                "activityName": "Tempo Run",
                "startTimeLocal": "2026-12-20 07:00:00",
                "distance": 10000.0,
                "duration": 2400.0,
                "averageHR": 162,
                "hugeUnusedBlob": "x" * 5000,
            },
            {
                "activityId": 102,
                "activityName": "Easy Jog",
                "startTimeLocal": "2026-12-19 07:00:00",
                "distance": 5000.0,
                "duration": 1500.0,
                "averageHR": 132,
                "hugeUnusedBlob": "y" * 5000,
            },
        ],
    }
    connector.get_hrv.return_value = {
        "source": "personal_api",
        "data": {
            "hrvSummary": {"lastNightAvg": 58, "status": "BALANCED"},
            "hrvReadings": [{"hrvValue": 55}] * 100,
        },
    }
    connector.get_training_readiness.side_effect = RuntimeError("Web SSO required")

    mcp, _ = create_mcp_server(Settings(mcp_auth_mode="none", mcp_code_mode=True), connector=connector)
    tools = await mcp.list_tools()
    assert {t.name for t in tools} == {"search_garmin_tools", "execute_garmin_batch"}

    # Search works
    search_res = _extract_json(await mcp.call_tool("search_garmin_tools", {"query": "activities"}))
    assert any(op["op"] == "get_activities" for op in search_res["operations"])

    # Batched execute: 1 compacted activities call + 1 projected activities call + 1 HRV + 1 failing Web/SSO op + 1 unknown op
    batch_res = _extract_json(
        await mcp.call_tool(
            "execute_garmin_batch",
            {
                "summary_only": True,
                "calls": [
                    {"id": "runs_summary", "op": "get_activities", "args": {"limit": 5}},
                    {
                        "id": "runs_projected",
                        "op": "get_activities",
                        "args": {"limit": 5},
                        "fields": ["activityName", "distance"],
                        "limit_items": 1,
                    },
                    {"id": "hrv", "op": "get_hrv", "args": {"calendar_date": "2026-12-20"}},
                    {"id": "readiness", "op": "get_training_readiness", "args": {"calendar_date": "2026-12-20"}},
                    {"id": "bad_op", "op": "exec_shell", "args": {}},
                ],
            },
        )
    )

    assert batch_res["ok"] == 3
    assert batch_res["errors"] == 2

    # Summary compaction strips hugeUnusedBlob
    runs_summary = batch_res["results"]["runs_summary"]["data"]
    assert len(runs_summary) == 2
    assert "hugeUnusedBlob" not in runs_summary[0]
    assert runs_summary[0]["activityName"] == "Tempo Run"

    # Explicit field projection + limit_items
    runs_proj = batch_res["results"]["runs_projected"]["data"]
    assert runs_proj == [{"activityName": "Tempo Run", "distance": 10000.0}]

    # HRV summary compaction strips verbose hrvReadings array
    assert batch_res["results"]["hrv"]["data"] == {"lastNightAvg": 58, "status": "BALANCED"}

    # Failing Web/SSO op isolated cleanly
    assert batch_res["results"]["readiness"]["error"] == "web_sso_required"
    # Unknown/disallowed op rejected cleanly (zero RCE)
    assert batch_res["results"]["bad_op"]["error"] == "unknown_operation"

    # Over-limit batch rejected cleanly
    too_many = [{"op": "list_coaching_skills"} for _ in range(MAX_BATCH_CALLS + 1)]
    limit_res = _extract_json(await mcp.call_tool("execute_garmin_batch", {"calls": too_many}))
    assert limit_res["error"] == "batch_too_large"
