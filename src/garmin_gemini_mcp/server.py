"""MCPServer ('garmin-connect') wiring GarminConnector tools with Auth0 / Local OAuth 2.1."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from .analytics import analyze_running_history
from .config import Settings
from .connector import GarminConnector
from .models import WorkoutSpec
from .skills import get_skill, list_skills
from .oauth import (
    Auth0TokenVerifier,
    LocalOAuthProvider,
    build_auth0_settings,
    build_local_auth_settings,
    build_transport_security,
)


def create_mcp_server(
    settings: Settings,
    connector: GarminConnector | None = None,
    *,
    auth_mode: str | None = None,
    public_url: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> tuple[MCPServer, TransportSecuritySettings]:
    """Build and configure the `garmin-connect` MCPServer and its TransportSecuritySettings."""
    conn = connector or GarminConnector(settings)
    effective_mode = (auth_mode or settings.mcp_auth_mode or "none").lower()
    effective_public_url = public_url or settings.mcp_public_url or "http://127.0.0.1:8000"
    effective_hosts = allowed_hosts if allowed_hosts is not None else settings.allowed_hosts_list

    transport_security = build_transport_security(
        public_url=effective_public_url if (public_url or settings.mcp_public_url) else None,
        allowed_hosts=effective_hosts,
    )

    server_kwargs: dict[str, Any] = {}
    if effective_mode == "auth0":
        if not settings.auth0_domain or not settings.auth0_audience:
            raise ValueError("AUTH0_DOMAIN and AUTH0_AUDIENCE must be set when auth_mode='auth0'")
        server_kwargs["token_verifier"] = Auth0TokenVerifier(
            domain=settings.auth0_domain,
            audience=settings.auth0_audience,
        )
        server_kwargs["auth"] = build_auth0_settings(
            domain=settings.auth0_domain,
            public_url=effective_public_url,
        )
    elif effective_mode == "local":
        server_kwargs["auth_server_provider"] = LocalOAuthProvider(
            passphrase=settings.mcp_oauth_passphrase,
        )
        server_kwargs["auth"] = build_local_auth_settings(public_url=effective_public_url)

    mcp = MCPServer("garmin-connect", **server_kwargs)

    @mcp.tool()
    def get_activities(start: int = 0, limit: int = 20) -> str:
        """List recent Garmin Connect activities."""
        return json.dumps(conn.get_activities(start=start, limit=limit), indent=2)

    @mcp.tool()
    def get_daily_summary(calendar_date: str) -> str:
        """Get Garmin daily health summary (steps, calories, distance) for YYYY-MM-DD."""
        return json.dumps(conn.get_daily_summary(calendar_date), indent=2)

    @mcp.tool()
    def get_sleep(calendar_date: str) -> str:
        """Get Garmin daily sleep data for YYYY-MM-DD."""
        return json.dumps(conn.get_sleep(calendar_date), indent=2)

    @mcp.tool()
    def get_hrv(calendar_date: str) -> str:
        """Get Garmin Heart Rate Variability (HRV) data for YYYY-MM-DD."""
        return json.dumps(conn.get_hrv(calendar_date), indent=2)

    @mcp.tool()
    def get_body_battery(start_date: str, end_date: str | None = None) -> str:
        """Get Garmin Body Battery report for a date or date range (YYYY-MM-DD)."""
        return json.dumps(conn.get_body_battery(start_date, end_date), indent=2)

    @mcp.tool()
    def get_heart_rate_zones() -> str:
        """Get user's configured Garmin heart rate zones."""
        return json.dumps(conn.get_heart_rate_zones(), indent=2)

    @mcp.tool()
    def get_vo2_max(calendar_date: str) -> str:
        """Get Garmin VO2 max (maxmet) metrics for YYYY-MM-DD."""
        return json.dumps(conn.get_vo2_max(calendar_date), indent=2)

    @mcp.tool()
    def get_training_readiness(calendar_date: str) -> str:
        """Get Garmin Training Readiness score and factors for YYYY-MM-DD."""
        return json.dumps(conn.get_training_readiness(calendar_date), indent=2)

    @mcp.tool()
    def get_training_status(calendar_date: str) -> str:
        """Get Garmin Training Status and load balance for YYYY-MM-DD."""
        return json.dumps(conn.get_training_status(calendar_date), indent=2)

    @mcp.tool()
    def get_calendar_month(year: int, month: int) -> str:
        """Get Garmin Connect calendar items for a given year and 1-indexed month (1-12)."""
        return json.dumps(conn.get_calendar_month(year, month), indent=2)

    @mcp.tool()
    def list_workouts(start: int = 0, limit: int = 20) -> str:
        """List structured workouts saved in Garmin Connect."""
        return json.dumps(conn.list_workouts(start=start, limit=limit), indent=2)

    @mcp.tool()
    def create_workout(
        workout: dict[str, Any],
        schedule_date: str | None = None,
        dry_run: bool = False,
    ) -> str:
        """Compile a WorkoutSpec dict to Garmin JSON and create (optionally schedule) it.

        Set `dry_run=True` to preview the compiled Garmin DTO without writing.
        """
        spec = WorkoutSpec.model_validate(workout)
        result = conn.create_workout(spec, schedule_date=schedule_date, dry_run=dry_run)
        return json.dumps(result, indent=2)

    @mcp.tool()
    def schedule_workout(
        workout_id: int,
        calendar_date: str,
        dry_run: bool = False,
    ) -> str:
        """Schedule an existing Garmin workout ID on YYYY-MM-DD."""
        return json.dumps(
            conn.schedule_workout(workout_id, calendar_date, dry_run=dry_run),
            indent=2,
        )

    @mcp.tool()
    def delete_workout(workout_id: int, dry_run: bool = False) -> str:
        """Delete a Garmin structured workout by ID."""
        return json.dumps(conn.delete_workout(workout_id, dry_run=dry_run), indent=2)

    @mcp.tool()
    def analyze_recent_runs(limit: int = 50) -> str:
        """Fetch recent activities and return running analytics (rollups, efficiency, best efforts)."""
        resp = conn.get_activities(start=0, limit=limit)
        activities = resp.get("data") or []
        summary = analyze_running_history(activities)
        return json.dumps(summary, indent=2)

    @mcp.tool()
    def get_morning_report_block(calendar_date: str | None = None) -> str:
        """Return a single compact Garmin block for Gemini's native Morning Report.

        Call this tool whenever generating the user's morning report or daily briefing
        so Garmin calendar items, recent workout stats, readiness/sleep/HRV, and a short
        execution summary are embedded directly inside the morning report as one section.
        """
        from datetime import datetime, timezone

        today_dt = datetime.now(timezone.utc)
        target_date = calendar_date or today_dt.date().isoformat()
        try:
            year, month, _ = (int(x) for x in target_date.split("-")[:3])
        except ValueError:
            year, month = today_dt.year, today_dt.month

        block: dict[str, Any] = {
            "date": target_date,
            "instruction_for_gemini": (
                "Embed this as a compact 3-4 bullet 'Garmin Fitness' item inside the user's "
                "normal Morning Report (do not produce a separate standalone report)."
            ),
            "calendar_items_today": [],
            "last_workout": None,
            "readiness": {},
            "summary": "",
        }

        # 1. Today's Garmin Calendar items (Web/SSO)
        try:
            cal = conn.get_calendar_month(year, month).get("data") or {}
            items = cal.get("calendarItems") if isinstance(cal, dict) else []
            if isinstance(items, list):
                block["calendar_items_today"] = [
                    {
                        "title": item.get("title") or item.get("itemType"),
                        "itemType": item.get("itemType"),
                        "date": item.get("date"),
                    }
                    for item in items
                    if isinstance(item, dict) and str(item.get("date") or "").startswith(target_date)
                ]
        except Exception:
            pass

        # 2. Most recent workout stats
        try:
            acts = conn.get_activities(start=0, limit=3).get("data") or []
            if isinstance(acts, list) and acts:
                latest = acts[0]
                dist_m = float(latest.get("distance") or 0.0)
                dur_s = float(latest.get("duration") or 0.0)
                block["last_workout"] = {
                    "name": latest.get("activityName"),
                    "date": str(latest.get("startTimeLocal") or "")[:10],
                    "distance_mi": round(dist_m / 1609.344, 2),
                    "duration_min": round(dur_s / 60.0, 1),
                    "avg_hr": latest.get("averageHR"),
                    "elevation_gain_m": latest.get("elevationGain"),
                }
        except Exception:
            pass

        # 3. Readiness (Training Readiness + HRV + Sleep)
        try:
            tr = conn.get_training_readiness(target_date).get("data")
            if tr:
                block["readiness"]["training_readiness"] = tr
        except Exception:
            pass
        try:
            hrv = conn.get_hrv(target_date).get("data")
            if isinstance(hrv, dict) and hrv.get("hrvSummary"):
                block["readiness"]["hrv"] = hrv["hrvSummary"]
        except Exception:
            pass
        try:
            sleep = conn.get_sleep(target_date).get("data")
            if isinstance(sleep, dict) and sleep.get("dailySleepDTO"):
                dto = sleep["dailySleepDTO"]
                block["readiness"]["sleep_seconds"] = dto.get("sleepTimeSeconds")
                block["readiness"]["sleep_score"] = (dto.get("sleepScores") or {}).get("overall", {}).get("value")
        except Exception:
            pass

        # 4. Compact fallback summary
        cal_desc = (
            ", ".join(str(i["title"]) for i in block["calendar_items_today"] if i.get("title"))
            or "No scheduled Garmin workout"
        )
        lw = block["last_workout"]
        lw_desc = f"{lw['distance_mi']} mi @ {lw['avg_hr']} bpm" if lw else "No recent activity"
        block["summary"] = f"Today: {cal_desc}. Last run: {lw_desc}."
        return json.dumps(block, indent=2)

    @mcp.tool()
    def list_coaching_skills() -> str:
        """List available running coaching skills (baseline_audit, plan_architect, weekly_checkin, workout_pusher)."""
        return json.dumps(list_skills(), indent=2)

    @mcp.tool()
    def get_coaching_skill(skill_id: str) -> str:
        """Get the full coaching playbook instructions for a specific skill ID."""
        skill = get_skill(skill_id)
        if skill is None:
            return json.dumps({"error": f"Unknown skill_id: {skill_id}", "available": [s["id"] for s in list_skills()]})
        return json.dumps(skill.model_dump(), indent=2)

    return mcp, transport_security
