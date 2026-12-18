"""Unified GarminConnector routing reads via Personal API + Web/SSO fallback and writes via Web/SSO."""

from __future__ import annotations

from typing import Any, Callable

from .config import Settings
from .models import WorkoutSpec
from .personal_api import GarminPersonalAPIClient
from .web_client import GarminWebClient
from .workout_builder import build_garmin_workout


class GarminConnector:
    """Unified facade over Garmin Personal API (reads) and Web/SSO (readiness, calendar, writes)."""

    def __init__(
        self,
        settings: Settings,
        *,
        personal_client: GarminPersonalAPIClient | None = None,
        web_client: GarminWebClient | None = None,
    ) -> None:
        self.settings = settings
        if personal_client is not None:
            self.personal_client: GarminPersonalAPIClient | None = personal_client
        elif settings.garmin_personal_api_key:
            self.personal_client = GarminPersonalAPIClient(settings.garmin_personal_api_key)
        else:
            self.personal_client = None

        self.web_client = web_client or GarminWebClient(
            email=settings.garmin_email,
            tokenstore=settings.tokenstore_path,
        )

    def _wrap_response(self, data: Any, *, source: str) -> dict[str, Any]:
        result: dict[str, Any] = {"source": source, "data": data}
        warning = self.settings.api_key_expiration_warning()
        if warning:
            result["api_key_warning"] = warning
        return result

    def _read_with_fallback(
        self,
        personal_fn: Callable[[GarminPersonalAPIClient], Any],
        web_fn: Callable[[GarminWebClient], Any],
    ) -> dict[str, Any]:
        personal_error: Exception | None = None
        if self.personal_client is not None:
            try:
                data = personal_fn(self.personal_client)
                return self._wrap_response(data, source="personal_api")
            except Exception as exc:
                personal_error = exc

        try:
            data = web_fn(self.web_client)
            resp = self._wrap_response(data, source="web_sso")
            if personal_error is not None:
                resp["fallback_reason"] = str(personal_error)
            return resp
        except Exception as web_exc:
            if personal_error is not None:
                raise RuntimeError(
                    f"Personal API failed ({personal_error}) and Web/SSO fallback failed ({web_exc})"
                ) from web_exc
            raise

    # ------------------------------------------------------------------
    # Read operations (Personal API primary, Web/SSO fallback)
    # ------------------------------------------------------------------

    def get_activities(self, start: int = 0, limit: int = 20) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_activities(start=start, limit=limit),
            lambda c: c.get_activities(start=start, limit=limit),
        )

    def get_daily_summary(self, calendar_date: str) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_daily_summary(calendar_date),
            lambda c: c.get_daily_summary(calendar_date),
        )

    def get_sleep(self, calendar_date: str) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_sleep(calendar_date),
            lambda c: c.get_sleep(calendar_date),
        )

    def get_hrv(self, calendar_date: str) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_hrv(calendar_date),
            lambda c: c.get_hrv(calendar_date),
        )

    def get_body_battery(self, start_date: str, end_date: str | None = None) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_body_battery(start_date, end_date),
            lambda c: c.get_body_battery(start_date, end_date),
        )

    def get_heart_rate_zones(self) -> dict[str, Any]:
        if self.personal_client is None:
            raise RuntimeError("Personal API key is required for heart rate zones")
        data = self.personal_client.get_heart_rate_zones()
        return self._wrap_response(data, source="personal_api")

    def get_vo2_max(self, calendar_date: str) -> dict[str, Any]:
        return self._read_with_fallback(
            lambda c: c.get_vo2_max(calendar_date),
            lambda c: c.get_vo2_max(calendar_date),
        )

    # ------------------------------------------------------------------
    # Web/SSO-only reads (Training Readiness, Training Status, Calendar)
    # ------------------------------------------------------------------

    def get_training_readiness(self, calendar_date: str) -> dict[str, Any]:
        data = self.web_client.get_training_readiness(calendar_date)
        return self._wrap_response(data, source="web_sso")

    def get_training_status(self, calendar_date: str) -> dict[str, Any]:
        data = self.web_client.get_training_status(calendar_date)
        return self._wrap_response(data, source="web_sso")

    def get_calendar_month(self, year: int, month: int) -> dict[str, Any]:
        data = self.web_client.get_calendar_month(year, month)
        return self._wrap_response(data, source="web_sso")

    # ------------------------------------------------------------------
    # Workout write / schedule / delete operations (Web/SSO)
    # ------------------------------------------------------------------

    def list_workouts(self, start: int = 0, limit: int = 20) -> dict[str, Any]:
        data = self.web_client.list_workouts(start=start, limit=limit)
        return self._wrap_response(data, source="web_sso")

    def create_workout(
        self,
        spec: WorkoutSpec,
        *,
        schedule_date: str | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        payload = build_garmin_workout(spec)
        if dry_run:
            return self._wrap_response(
                {
                    "dry_run": True,
                    "payload": payload,
                    "schedule_date": schedule_date,
                },
                source="dry_run",
            )

        created = self.web_client.create_workout(payload)
        scheduled: Any = None
        if schedule_date and isinstance(created, dict) and created.get("workoutId"):
            scheduled = self.web_client.schedule_workout(created["workoutId"], schedule_date)
        return self._wrap_response(
            {"created": created, "scheduled": scheduled},
            source="web_sso",
        )

    def schedule_workout(
        self,
        workout_id: int | str,
        calendar_date: str,
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        if dry_run:
            return self._wrap_response(
                {"dry_run": True, "workout_id": workout_id, "calendar_date": calendar_date},
                source="dry_run",
            )
        data = self.web_client.schedule_workout(workout_id, calendar_date)
        return self._wrap_response(data, source="web_sso")

    def delete_workout(
        self,
        workout_id: int | str,
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        if dry_run:
            return self._wrap_response(
                {"dry_run": True, "workout_id": workout_id, "action": "delete"},
                source="dry_run",
            )
        data = self.web_client.delete_workout(workout_id)
        return self._wrap_response(data, source="web_sso")
