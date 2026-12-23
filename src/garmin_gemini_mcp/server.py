"""MCPServer ('Coach Orren') wiring per-user GarminConnector tools with Auth0 / Local OAuth 2.1 and Code Mode."""

from __future__ import annotations

import json
from typing import Any, Callable

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from .analytics import analyze_running_history
from .codemode import execute_batch, search_operations
from .config import Settings
from .connector import GarminConnector
from .models import WorkoutSpec
from .oauth import (
    Auth0TokenVerifier,
    LocalOAuthProvider,
    build_auth0_settings,
    build_local_auth_settings,
    build_transport_security,
)
from .personal_api import GarminPersonalAPIClient
from .skills import get_skill, list_skills
from .user_store import EncryptedUserStore
from .web_client import GarminWebClient


def create_mcp_server(
    settings: Settings,
    connector: GarminConnector | None = None,
    *,
    user_store: EncryptedUserStore | None = None,
    auth_mode: str | None = None,
    code_mode: bool | None = None,
    public_url: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> tuple[MCPServer, TransportSecuritySettings]:
    """Build and configure the `Coach Orren` MCPServer and its TransportSecuritySettings.

    When `code_mode=True` (or `MCP_CODE_MODE=true`), exposes only 2 compact Code Mode tools
    (`search_garmin_tools` and `execute_garmin_batch`) to cut schema tokens ~85% and batch
    up to 15 Garmin calls into a single round-trip.
    """
    default_conn = connector or GarminConnector(settings)
    effective_mode = (auth_mode or settings.mcp_auth_mode or "none").lower()
    effective_code_mode = settings.mcp_code_mode if code_mode is None else bool(code_mode)
    effective_public_url = (public_url or settings.mcp_public_url or "http://127.0.0.1:8000").rstrip("/")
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
            store=user_store,
        )
        server_kwargs["auth"] = build_local_auth_settings(public_url=effective_public_url)

    mcp = MCPServer("Coach Orren", **server_kwargs)

    def _current_user_id() -> str | None:
        tok = get_access_token()
        if tok is None:
            return None
        if getattr(tok, "subject", None):
            return str(tok.subject)
        return None

    def _connector_for_request() -> GarminConnector:
        user_id = _current_user_id()
        if user_store is not None and user_id:
            stored = user_store.get(user_id)
            user_settings = settings.model_copy(
                update={
                    "garmin_personal_api_key": stored.garmin_personal_api_key if stored else None,
                    "garmin_personal_api_key_expires_at": (
                        stored.garmin_personal_api_key_expires_at if stored else None
                    ),
                    "garmin_email": stored.garmin_email if stored else None,
                }
            )
            jwt_loader, jwt_saver = user_store.garmin_jwt_callbacks()
            personal = (
                GarminPersonalAPIClient(
                    user_settings.garmin_personal_api_key,
                    jwt_loader=jwt_loader,
                    jwt_saver=jwt_saver,
                )
                if user_settings.garmin_personal_api_key
                else None
            )
            web = GarminWebClient(email=user_settings.garmin_email, persist_to_disk=False)
            if stored and stored.garmin_sso_tokens_json:
                web.load_session_tokens(stored.garmin_sso_tokens_json)
            return GarminConnector(
                user_settings,
                personal_client=personal,
                web_client=web,
            )

        # In multi-user alpha_mode with a user_store, never leak owner .env credentials to anonymous/unbound calls
        if settings.alpha_mode and user_store is not None and connector is None:
            empty_settings = settings.model_copy(
                update={
                    "garmin_personal_api_key": None,
                    "garmin_personal_api_key_expires_at": None,
                    "garmin_email": None,
                }
            )
            return GarminConnector(
                empty_settings,
                personal_client=None,
                web_client=GarminWebClient(email=None),
            )
        return default_conn

    def _run_op(fn: Callable[[GarminConnector], Any], *, requires_web_sso: bool = False) -> Any:
        conn = _connector_for_request()
        user_id = _current_user_id()
        if not requires_web_sso and conn.personal_client is None and not conn.web_client.is_authenticated:
            if user_store is not None and not user_id and settings.alpha_mode:
                return {
                    "error": "auth_required",
                    "message": (
                        f"Your MCP connection is not linked to an Orren account yet. "
                        f"Reconnect {effective_public_url}/mcp and sign in with Auth0, then save your "
                        f"Garmin Personal API Key in Account & Setup at {effective_public_url}."
                    ),
                    "setup_url": effective_public_url,
                }
            return {
                "error": "garmin_not_connected",
                "message": (
                    f"No Garmin Personal API Key is saved for your account yet. "
                    f"Open {effective_public_url}, sign in, and paste your Garmin Personal API Key "
                    f"in Account & Setup."
                ),
                "setup_url": effective_public_url,
            }
        try:
            return fn(conn)
        except Exception as exc:
            if requires_web_sso and not conn.web_client.is_authenticated:
                return {
                    "error": "web_sso_required",
                    "message": (
                        "This Garmin endpoint (Training Readiness/Status, Calendar, or Workouts) requires "
                        "Garmin Web/SSO sign-in, which is not active for this account. Personal API tools "
                        "(activities, daily summary, sleep, HRV, body battery, VO2 max) work with just "
                        "your Garmin Personal API Key."
                    ),
                    "detail": str(exc),
                }
            return {
                "error": "garmin_tool_error",
                "message": str(exc),
            }

    # ------------------------------------------------------------------
    # Core Garmin operation implementations (used by both Code Mode & classic tools)
    # ------------------------------------------------------------------

    def _op_get_activities(start: int = 0, limit: int = 20) -> Any:
        return _run_op(lambda conn: conn.get_activities(start=start, limit=limit))

    def _op_get_daily_summary(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_daily_summary(calendar_date))

    def _op_get_sleep(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_sleep(calendar_date))

    def _op_get_hrv(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_hrv(calendar_date))

    def _op_get_body_battery(start_date: str, end_date: str | None = None) -> Any:
        return _run_op(lambda conn: conn.get_body_battery(start_date, end_date))

    def _op_get_heart_rate_zones() -> Any:
        return _run_op(lambda conn: conn.get_heart_rate_zones())

    def _op_get_vo2_max(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_vo2_max(calendar_date))

    def _op_get_training_readiness(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_training_readiness(calendar_date), requires_web_sso=True)

    def _op_get_training_status(calendar_date: str) -> Any:
        return _run_op(lambda conn: conn.get_training_status(calendar_date), requires_web_sso=True)

    def _op_get_calendar_month(year: int, month: int) -> Any:
        return _run_op(lambda conn: conn.get_calendar_month(year, month), requires_web_sso=True)

    def _op_list_workouts(start: int = 0, limit: int = 20) -> Any:
        return _run_op(lambda conn: conn.list_workouts(start=start, limit=limit), requires_web_sso=True)

    def _op_create_workout(
        workout: dict[str, Any],
        schedule_date: str | None = None,
        dry_run: bool = False,
    ) -> Any:
        spec = WorkoutSpec.model_validate(workout)
        return _run_op(
            lambda conn: conn.create_workout(spec, schedule_date=schedule_date, dry_run=dry_run),
            requires_web_sso=not dry_run,
        )

    def _op_schedule_workout(
        workout_id: int,
        calendar_date: str,
        dry_run: bool = False,
    ) -> Any:
        return _run_op(
            lambda conn: conn.schedule_workout(workout_id, calendar_date, dry_run=dry_run),
            requires_web_sso=not dry_run,
        )

    def _op_delete_workout(workout_id: int, dry_run: bool = False) -> Any:
        return _run_op(
            lambda conn: conn.delete_workout(workout_id, dry_run=dry_run),
            requires_web_sso=not dry_run,
        )

    def _op_analyze_recent_runs(limit: int = 50) -> Any:
        def _analyze(conn: GarminConnector) -> dict[str, Any]:
            resp = conn.get_activities(start=0, limit=limit)
            activities = resp.get("data") or []
            return analyze_running_history(activities)

        return _run_op(_analyze)

    def _op_get_morning_report_block(calendar_date: str | None = None) -> dict[str, Any]:
        from datetime import datetime, timezone

        conn = _connector_for_request()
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

        cal_desc = (
            ", ".join(str(i["title"]) for i in block["calendar_items_today"] if i.get("title"))
            or "No scheduled Garmin workout"
        )
        lw = block["last_workout"]
        lw_desc = f"{lw['distance_mi']} mi @ {lw['avg_hr']} bpm" if lw else "No recent activity"
        block["summary"] = f"Today: {cal_desc}. Last run: {lw_desc}."
        return block

    def _op_list_coaching_skills() -> list[dict[str, Any]]:
        return list_skills()

    def _op_get_coaching_skill(skill_id: str) -> dict[str, Any]:
        skill = get_skill(skill_id)
        if skill is None:
            return {"error": f"Unknown skill_id: {skill_id}", "available": [s["id"] for s in list_skills()]}
        return skill.model_dump()

    op_handlers: dict[str, Callable[..., Any]] = {
        "get_activities": _op_get_activities,
        "get_daily_summary": _op_get_daily_summary,
        "get_sleep": _op_get_sleep,
        "get_hrv": _op_get_hrv,
        "get_body_battery": _op_get_body_battery,
        "get_heart_rate_zones": _op_get_heart_rate_zones,
        "get_vo2_max": _op_get_vo2_max,
        "get_training_readiness": _op_get_training_readiness,
        "get_training_status": _op_get_training_status,
        "get_calendar_month": _op_get_calendar_month,
        "list_workouts": _op_list_workouts,
        "create_workout": _op_create_workout,
        "schedule_workout": _op_schedule_workout,
        "delete_workout": _op_delete_workout,
        "analyze_recent_runs": _op_analyze_recent_runs,
        "get_morning_report_block": _op_get_morning_report_block,
        "list_coaching_skills": _op_list_coaching_skills,
        "get_coaching_skill": _op_get_coaching_skill,
    }

    # ------------------------------------------------------------------
    # Code Mode tools (always available; ONLY tools exposed when MCP_CODE_MODE=true)
    # ------------------------------------------------------------------

    @mcp.tool()
    def search_garmin_tools(query: str = "") -> str:
        """Discover available Garmin Connect & Coach Orren operations and their argument schemas.

        Pass a keyword (e.g. 'sleep', 'hrv', 'activities', 'workout', 'morning', 'skills') or
        leave empty to list all 18 operations. Then pass chosen ops to `execute_garmin_batch`.
        """
        return json.dumps(search_operations(query), indent=2)

    @mcp.tool()
    def execute_garmin_batch(
        calls: list[dict[str, Any]],
        summary_only: bool = True,
    ) -> str:
        """Execute 1-15 Garmin Connect / Coach Orren operations in a single batched round-trip.

        Each item in `calls` is `{"id": "optional_label", "op": "<operation_name>", "args": {...},
        "fields": ["optional", "projected", "keys"], "limit_items": 10}`.
        Set `summary_only=True` (default) to compact verbose Garmin JSON and save tokens.
        """
        return json.dumps(
            execute_batch(calls, op_handlers, summary_only=summary_only),
            indent=2,
        )

    if effective_code_mode:
        return mcp, transport_security

    # ------------------------------------------------------------------
    # Classic discrete MCP tools (when MCP_CODE_MODE=false)
    # ------------------------------------------------------------------

    @mcp.tool()
    def get_activities(start: int = 0, limit: int = 20) -> str:
        """List recent Garmin Connect activities."""
        return json.dumps(_op_get_activities(start=start, limit=limit), indent=2)

    @mcp.tool()
    def get_daily_summary(calendar_date: str) -> str:
        """Get Garmin daily health summary (steps, calories, distance) for YYYY-MM-DD."""
        return json.dumps(_op_get_daily_summary(calendar_date), indent=2)

    @mcp.tool()
    def get_sleep(calendar_date: str) -> str:
        """Get Garmin daily sleep data for YYYY-MM-DD."""
        return json.dumps(_op_get_sleep(calendar_date), indent=2)

    @mcp.tool()
    def get_hrv(calendar_date: str) -> str:
        """Get Garmin Heart Rate Variability (HRV) data for YYYY-MM-DD."""
        return json.dumps(_op_get_hrv(calendar_date), indent=2)

    @mcp.tool()
    def get_body_battery(start_date: str, end_date: str | None = None) -> str:
        """Get Garmin Body Battery report for a date or date range (YYYY-MM-DD)."""
        return json.dumps(_op_get_body_battery(start_date, end_date), indent=2)

    @mcp.tool()
    def get_heart_rate_zones() -> str:
        """Get user's configured Garmin heart rate zones."""
        return json.dumps(_op_get_heart_rate_zones(), indent=2)

    @mcp.tool()
    def get_vo2_max(calendar_date: str) -> str:
        """Get Garmin VO2 max (maxmet) metrics for YYYY-MM-DD."""
        return json.dumps(_op_get_vo2_max(calendar_date), indent=2)

    @mcp.tool()
    def get_training_readiness(calendar_date: str) -> str:
        """Get Garmin Training Readiness score and factors for YYYY-MM-DD."""
        return json.dumps(_op_get_training_readiness(calendar_date), indent=2)

    @mcp.tool()
    def get_training_status(calendar_date: str) -> str:
        """Get Garmin Training Status and load balance for YYYY-MM-DD."""
        return json.dumps(_op_get_training_status(calendar_date), indent=2)

    @mcp.tool()
    def get_calendar_month(year: int, month: int) -> str:
        """Get Garmin Connect calendar items for a given year and 1-indexed month (1-12)."""
        return json.dumps(_op_get_calendar_month(year, month), indent=2)

    @mcp.tool()
    def list_workouts(start: int = 0, limit: int = 20) -> str:
        """List structured workouts saved in Garmin Connect."""
        return json.dumps(_op_list_workouts(start=start, limit=limit), indent=2)

    @mcp.tool()
    def create_workout(
        workout: dict[str, Any],
        schedule_date: str | None = None,
        dry_run: bool = False,
    ) -> str:
        """Compile a WorkoutSpec dict to Garmin JSON and create (optionally schedule) it."""
        return json.dumps(_op_create_workout(workout, schedule_date=schedule_date, dry_run=dry_run), indent=2)

    @mcp.tool()
    def schedule_workout(
        workout_id: int,
        calendar_date: str,
        dry_run: bool = False,
    ) -> str:
        """Schedule an existing Garmin workout ID on YYYY-MM-DD."""
        return json.dumps(_op_schedule_workout(workout_id, calendar_date, dry_run=dry_run), indent=2)

    @mcp.tool()
    def delete_workout(workout_id: int, dry_run: bool = False) -> str:
        """Delete a Garmin structured workout by ID."""
        return json.dumps(_op_delete_workout(workout_id, dry_run=dry_run), indent=2)

    @mcp.tool()
    def analyze_recent_runs(limit: int = 50) -> str:
        """Fetch recent activities and return running analytics (rollups, efficiency, best efforts)."""
        return json.dumps(_op_analyze_recent_runs(limit=limit), indent=2)

    @mcp.tool()
    def get_morning_report_block(calendar_date: str | None = None) -> str:
        """Return a single compact Garmin block for Gemini's native Morning Report."""
        return json.dumps(_op_get_morning_report_block(calendar_date=calendar_date), indent=2)

    @mcp.tool()
    def list_coaching_skills() -> str:
        """List available running coaching skills (baseline_audit, plan_architect, weekly_checkin, workout_pusher)."""
        return json.dumps(_op_list_coaching_skills(), indent=2)

    @mcp.tool()
    def get_coaching_skill(skill_id: str) -> str:
        """Get the full coaching playbook instructions for a specific skill ID."""
        return json.dumps(_op_get_coaching_skill(skill_id), indent=2)

    return mcp, transport_security
