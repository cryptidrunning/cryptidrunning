"""Official Garmin Connect Personal API client with automatic JWT exchange & refresh."""

from __future__ import annotations

import base64
import json
import ssl
import threading
import time
import hashlib
from typing import Any, Callable

import certifi
import httpx

try:
    import truststore
except ImportError:  # pragma: no cover
    truststore = None  # type: ignore[assignment]

BASE_URL = "https://personal.connectapi.garmin.com"
TOKEN_ENDPOINT = "/personalapitoken-service/personal-api/personal-api-key/token"
DEFAULT_TTL_SECONDS = 23 * 3600

# Process-wide JWT cache keyed by SHA-256 hash of the Personal API key so every
# short-lived GarminPersonalAPIClient instance reuses the 24-hour JWT instead of
# hitting Garmin's token endpoint on every HTTP request (which triggers HTTP 429).
_JWT_CACHE: dict[str, tuple[str, float]] = {}
_TOKEN_COOLDOWN: dict[str, float] = {}
_JWT_CACHE_LOCK = threading.Lock()
DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS = 120.0
MAX_RATE_LIMIT_COOLDOWN_SECONDS = 1800.0


def _cache_key_for_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def _parse_retry_after(header_value: str | None, default: float = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS) -> float:
    """Parse HTTP Retry-After seconds header, clamped to a safe range."""
    if not header_value:
        return default
    try:
        secs = float(header_value.strip())
    except (ValueError, TypeError):
        return default
    if secs <= 0:
        return default
    return min(secs, MAX_RATE_LIMIT_COOLDOWN_SECONDS)


def clear_jwt_cache() -> None:
    """Clear the process-wide Garmin Personal API JWT and cooldown caches (primarily for tests)."""
    with _JWT_CACHE_LOCK:
        _JWT_CACHE.clear()
        _TOKEN_COOLDOWN.clear()


def _build_ssl_context() -> ssl.SSLContext:
    """Build an SSL context preferring system truststore, falling back to certifi."""
    if truststore is not None:
        try:
            return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception:
            pass
    return ssl.create_default_context(cafile=certifi.where())


def _extract_jwt_exp(token: str) -> float | None:
    """Decode JWT payload without verification to read the `exp` claim."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    payload_b64 = parts[1]
    padding = "=" * (-len(payload_b64) % 4)
    try:
        raw = base64.urlsafe_b64decode(payload_b64 + padding)
        data = json.loads(raw.decode("utf-8"))
        exp = data.get("exp")
        return float(exp) if exp is not None else None
    except Exception:
        return None


class GarminPersonalAPIError(RuntimeError):
    """Raised when a Garmin Personal API request fails."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


class GarminPersonalAPIClient:
    """Client for the official Garmin Connect Personal API (`personal.connectapi.garmin.com`)."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = BASE_URL,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
        jwt_loader: Callable[[str], tuple[str, float] | None] | None = None,
        jwt_saver: Callable[[str, str, float], None] | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("GARMIN_PERSONAL_API_KEY is required")
        self._api_key = api_key.strip()
        self._cache_key = _cache_key_for_api_key(self._api_key)
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._owns_client = client is None
        self._jwt_loader = jwt_loader
        self._jwt_saver = jwt_saver
        self._client = client or httpx.Client(
            base_url=self._base_url,
            timeout=self._timeout,
            verify=_build_ssl_context(),
        )
        self._jwt_token: str | None = None
        self._jwt_expires_at: float = 0.0
        with _JWT_CACHE_LOCK:
            cached = _JWT_CACHE.get(self._cache_key)
            if cached and time.time() < (cached[1] - 60):
                self._jwt_token, self._jwt_expires_at = cached

    def close(self) -> None:
        """Close the underlying HTTP client if owned by this instance."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> GarminPersonalAPIClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _is_token_valid(self) -> bool:
        return bool(self._jwt_token) and time.time() < (self._jwt_expires_at - 60)

    def refresh_token(self, *, force: bool = False) -> str:
        """Exchange the Personal API key for a 24-hour JWT bearer token (cached per key)."""
        with _JWT_CACHE_LOCK:
            now = time.time()
            if not force:
                cached = _JWT_CACHE.get(self._cache_key)
                if cached and now < (cached[1] - 60):
                    self._jwt_token, self._jwt_expires_at = cached
                    return cached[0]
                if self._jwt_loader is not None:
                    try:
                        persisted = self._jwt_loader(self._cache_key)
                    except Exception:
                        persisted = None
                    if persisted and persisted[0] and now < (persisted[1] - 60):
                        self._jwt_token, self._jwt_expires_at = persisted
                        _JWT_CACHE[self._cache_key] = persisted
                        return persisted[0]

            cooldown_until = _TOKEN_COOLDOWN.get(self._cache_key, 0.0)
            if now < cooldown_until:
                wait_secs = max(1, int(cooldown_until - now))
                raise GarminPersonalAPIError(
                    f"Garmin Personal API token endpoint is cooling down after HTTP 429; retry in {wait_secs}s.",
                    status_code=429,
                    retry_after=float(wait_secs),
                )

            resp = self._client.post(
                TOKEN_ENDPOINT,
                headers={"Authorization": f"ApiKey {self._api_key}"},
            )
            if resp.status_code == 429:
                retry_after = _parse_retry_after(resp.headers.get("retry-after"))
                _TOKEN_COOLDOWN[self._cache_key] = time.time() + retry_after
                raise GarminPersonalAPIError(
                    f"Failed to exchange Personal API key for JWT: HTTP 429 - {resp.text}",
                    status_code=429,
                    retry_after=retry_after,
                )
            if resp.status_code >= 400:
                raise GarminPersonalAPIError(
                    f"Failed to exchange Personal API key for JWT: HTTP {resp.status_code} - {resp.text}",
                    status_code=resp.status_code,
                )

            token: str
            content_type = resp.headers.get("content-type", "")
            text = resp.text.strip()
            if "application/json" in content_type or text.startswith("{") or text.startswith('"'):
                parsed = resp.json()
                if isinstance(parsed, str):
                    token = parsed.strip()
                elif isinstance(parsed, dict):
                    token = str(parsed.get("access_token") or parsed.get("token") or "").strip()
                else:
                    token = text.strip('"')
            else:
                token = text.strip('"')

            if not token:
                raise GarminPersonalAPIError("Empty JWT returned by Garmin Personal API token endpoint")

            self._jwt_token = token
            jwt_exp = _extract_jwt_exp(token)
            self._jwt_expires_at = jwt_exp if jwt_exp is not None else (time.time() + DEFAULT_TTL_SECONDS)
            _JWT_CACHE[self._cache_key] = (self._jwt_token, self._jwt_expires_at)
            _TOKEN_COOLDOWN.pop(self._cache_key, None)
            if self._jwt_saver is not None:
                try:
                    self._jwt_saver(self._cache_key, self._jwt_token, self._jwt_expires_at)
                except Exception:
                    pass
            return token

    def _get_token(self) -> str:
        if not self._is_token_valid():
            return self.refresh_token()
        assert self._jwt_token is not None
        return self._jwt_token

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Execute an authenticated request, auto-refreshing the JWT once on HTTP 401."""
        token = self._get_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        resp = self._client.request(method, path, params=params, headers=headers)

        if resp.status_code == 401:
            token = self.refresh_token(force=True)
            headers["Authorization"] = f"Bearer {token}"
            resp = self._client.request(method, path, params=params, headers=headers)

        if resp.status_code >= 400:
            retry_after = (
                _parse_retry_after(resp.headers.get("retry-after"))
                if resp.status_code == 429
                else None
            )
            raise GarminPersonalAPIError(
                f"Garmin Personal API error on {method} {path}: HTTP {resp.status_code} - {resp.text}",
                status_code=resp.status_code,
                retry_after=retry_after,
            )
        if not resp.content:
            return None
        return resp.json()

    # ------------------------------------------------------------------
    # Data read endpoints
    # ------------------------------------------------------------------

    def get_user_settings(self) -> dict[str, Any]:
        return self.request("GET", "/userprofile-service/userprofile/settings")

    def get_activities(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        activity_type: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"start": start, "limit": limit}
        if activity_type:
            params["activityType"] = activity_type
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date
        result = self.request("GET", "/activitylist-service/activities/search/activities", params=params)
        return result if isinstance(result, list) else []

    def get_activity(self, activity_id: int | str) -> dict[str, Any]:
        return self.request("GET", f"/activity-service/activity/{activity_id}")

    def get_daily_summary(self, calendar_date: str) -> dict[str, Any]:
        return self.request(
            "GET",
            "/usersummary-service/usersummary/daily",
            params={"calendarDate": calendar_date},
        )

    def get_sleep(self, calendar_date: str) -> dict[str, Any]:
        return self.request(
            "GET",
            "/sleep-service/sleep/dailySleep",
            params={"date": calendar_date},
        )

    def get_hrv(self, calendar_date: str) -> dict[str, Any]:
        return self.request("GET", f"/hrv-service/hrv/{calendar_date}")

    def get_hrv_range(self, from_date: str, to_date: str) -> dict[str, Any]:
        return self.request("GET", f"/hrv-service/hrv/daily/{from_date}/{to_date}")

    def get_body_battery(self, start_date: str, end_date: str | None = None) -> Any:
        end = end_date or start_date
        return self.request(
            "GET",
            "/wellness-service/wellness/bodyBattery/reports/daily",
            params={"startDate": start_date, "endDate": end},
        )

    def get_heart_rate_zones(self) -> Any:
        return self.request("GET", "/biometric-service/heartRateZones/v2")

    def get_vo2_max(self, calendar_date: str) -> Any:
        return self.request(
            "GET",
            f"/metrics-service/metrics/maxmet/daily/{calendar_date}/{calendar_date}",
        )
