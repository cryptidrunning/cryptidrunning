"""Garmin Connect Web/SSO wrapper using `garminconnect` with MFA & token caching."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

try:
    from garminconnect import Garmin
except ImportError:  # pragma: no cover
    Garmin = None  # type: ignore[assignment]


class GarminWebClientError(RuntimeError):
    """Raised when a Garmin Web/SSO operation fails."""


class GarminWebClient:
    """Wrapper around `garminconnect.Garmin` for SSO auth, MFA, calendar, and workout writes."""

    def __init__(
        self,
        email: str | None = None,
        password: str | None = None,
        tokenstore: str | Path = "~/.garminconnect",
        *,
        persist_to_disk: bool = True,
        garmin_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.email = email
        self.password = password
        self.tokenstore = Path(os.path.expanduser(str(tokenstore))).resolve()
        self.persist_to_disk = persist_to_disk
        self._garmin_factory = garmin_factory or Garmin
        self._client: Any | None = None
        self._pending_mfa_state: Any | None = None
        self._pending_mfa_email: str | None = None

    @property
    def tokens_file(self) -> Path:
        """Path to the cached `garmin_tokens.json` file."""
        return self.tokenstore / "garmin_tokens.json"

    @property
    def is_authenticated(self) -> bool:
        return self._client is not None

    def _ensure_factory(self) -> Callable[..., Any]:
        if self._garmin_factory is None:
            raise GarminWebClientError("garminconnect package is not installed")
        return self._garmin_factory

    def dump_session_tokens(self) -> str | None:
        """Serialize the active Garmin Web/SSO session to a JSON string for encrypted DB storage."""
        if self._client is None:
            return None
        if hasattr(self._client, "garth") and hasattr(self._client.garth, "dumps"):
            serialized = self._client.garth.dumps()
            return str(serialized) if serialized else None
        return None

    def load_session_tokens(self, tokens_json: str) -> bool:
        """Restore a Garmin Web/SSO session directly from an in-memory JSON string (no disk I/O)."""
        if not tokens_json or not tokens_json.strip():
            return False
        factory = self._ensure_factory()
        client = factory()
        try:
            if hasattr(client, "garth") and hasattr(client.garth, "loads"):
                client.garth.loads(tokens_json)
                self._client = client
                return True
            return False
        except Exception:
            return False

    def _save_tokens(self, client: Any) -> None:
        """Persist Garmin session tokens to `garmin_tokens.json` when disk caching is enabled."""
        if not self.persist_to_disk:
            return
        self.tokenstore.mkdir(parents=True, exist_ok=True)
        if hasattr(client, "garth") and hasattr(client.garth, "dumps"):
            serialized = client.garth.dumps()
            self.tokens_file.write_text(serialized, encoding="utf-8")
        elif hasattr(client, "garth") and hasattr(client.garth, "dump"):
            client.garth.dump(str(self.tokenstore))

    def load_cached_session(self) -> bool:
        """Attempt to restore a cached Garmin session from `GARMIN_TOKENSTORE`."""
        factory = self._ensure_factory()
        if not self.tokens_file.exists() and not (self.tokenstore / "oauth1_token.json").exists():
            return False

        client = factory()
        try:
            if self.tokens_file.exists() and hasattr(client, "garth") and hasattr(client.garth, "loads"):
                raw = self.tokens_file.read_text(encoding="utf-8")
                client.garth.loads(raw)
                # Verify / hydrate profile if available
                if hasattr(client, "login"):
                    try:
                        client.login(str(self.tokenstore))
                    except TypeError:
                        pass
            else:
                client.login(str(self.tokenstore))
            self._client = client
            return True
        except Exception:
            return False

    def login_interactive(
        self,
        email: str | None = None,
        password: str | None = None,
        mfa_callback: Callable[[], str] | None = None,
    ) -> dict[str, Any]:
        """Log in interactively (CLI) with optional MFA callback."""
        factory = self._ensure_factory()
        user_email = email or self.email
        user_password = password or self.password
        if not user_email or not user_password:
            raise GarminWebClientError("Garmin email and password are required for SSO login")

        client = factory(user_email, user_password, return_on_mfa=True)
        result = client.login()

        if isinstance(result, tuple) and len(result) == 2 and result[0] == "needs_mfa":
            mfa_state = result[1]
            if mfa_callback is None:
                self._client = client
                self._pending_mfa_state = mfa_state
                self._pending_mfa_email = user_email
                return {"status": "mfa_required", "message": "MFA code required to complete login"}
            code = mfa_callback().strip()
            client.resume_login(mfa_state, code)

        self._client = client
        self._pending_mfa_state = None
        self._pending_mfa_email = None
        self._save_tokens(client)
        return {"status": "authenticated", "tokenstore": str(self.tokens_file)}

    def start_browser_login(self, email: str, password: str) -> dict[str, Any]:
        """Begin login for a web/browser UI, returning `mfa_required` if MFA is triggered."""
        return self.login_interactive(email=email, password=password, mfa_callback=None)

    def complete_mfa(self, mfa_code: str) -> dict[str, Any]:
        """Complete a pending MFA login using `resume_login`."""
        if self._client is None or self._pending_mfa_state is None:
            raise GarminWebClientError("No pending MFA session to complete")
        self._client.resume_login(self._pending_mfa_state, mfa_code.strip())
        self._pending_mfa_state = None
        self._save_tokens(self._client)
        return {"status": "authenticated", "tokenstore": str(self.tokens_file)}

    def ensure_client(self) -> Any:
        """Return an authenticated `garminconnect.Garmin` client or raise."""
        if self._client is None:
            if not self.load_cached_session():
                raise GarminWebClientError(
                    f"No active Garmin Web/SSO session found in {self.tokenstore}. "
                    "Run `garmin-auth` to authenticate."
                )
        return self._client

    # ------------------------------------------------------------------
    # Read endpoints (including Training Readiness/Status & Calendar)
    # ------------------------------------------------------------------

    def get_training_readiness(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_training_readiness(calendar_date)

    def get_training_status(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_training_status(calendar_date)

    def get_calendar_month(self, year: int, month: int) -> Any:
        """Query Garmin's 0-indexed calendar service (`/calendar-service/year/{year}/month/{month - 1}`)."""
        if not 1 <= month <= 12:
            raise ValueError(f"month must be between 1 and 12, got {month}")
        client = self.ensure_client()
        path = f"/calendar-service/year/{year}/month/{month - 1}"
        return client.connectapi(path)

    def get_activities(self, start: int = 0, limit: int = 20) -> list[dict[str, Any]]:
        client = self.ensure_client()
        return client.get_activities(start, limit)

    def get_daily_summary(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_stats(calendar_date)

    def get_sleep(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_sleep_data(calendar_date)

    def get_hrv(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_hrv_data(calendar_date)

    def get_body_battery(self, start_date: str, end_date: str | None = None) -> Any:
        client = self.ensure_client()
        return client.get_body_battery(start_date, end_date or start_date)

    def get_vo2_max(self, calendar_date: str) -> Any:
        client = self.ensure_client()
        return client.get_max_metrics(calendar_date)

    # ------------------------------------------------------------------
    # Workout write / schedule / delete endpoints
    # ------------------------------------------------------------------

    def list_workouts(self, start: int = 0, limit: int = 20) -> Any:
        client = self.ensure_client()
        if hasattr(client, "get_workouts"):
            return client.get_workouts(start, limit)
        return client.connectapi("/workout-service/workouts", params={"start": start, "limit": limit})

    def create_workout(self, workout_payload: dict[str, Any]) -> Any:
        """Create a structured workout on Garmin Connect."""
        client = self.ensure_client()
        if hasattr(client, "upload_workout"):
            return client.upload_workout(workout_payload)
        return client.connectapi(
            "/workout-service/workout",
            method="POST",
            json=workout_payload,
        )

    def schedule_workout(self, workout_id: int | str, calendar_date: str) -> Any:
        """Schedule an existing Garmin workout on a specific YYYY-MM-DD date."""
        client = self.ensure_client()
        return client.connectapi(
            f"/workout-service/schedule/{workout_id}",
            method="POST",
            json={"date": calendar_date},
        )

    def delete_workout(self, workout_id: int | str) -> Any:
        """Delete a structured workout from Garmin Connect."""
        client = self.ensure_client()
        return client.connectapi(
            f"/workout-service/workout/{workout_id}",
            method="DELETE",
        )
