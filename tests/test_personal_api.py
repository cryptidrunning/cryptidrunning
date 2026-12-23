"""Unit tests for personal_api.py."""

import httpx
import pytest

from garmin_gemini_mcp.personal_api import (
    GarminPersonalAPIClient,
    GarminPersonalAPIError,
    TOKEN_ENDPOINT,
    clear_jwt_cache,
)


def test_personal_api_token_exchange_and_401_refresh():
    clear_jwt_cache()
    calls = {"token": 0, "activities": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == TOKEN_ENDPOINT:
            assert request.headers["Authorization"] == "ApiKey my-secret-key"
            calls["token"] += 1
            return httpx.Response(200, json=f"jwt-token-{calls['token']}")

        if request.url.path == "/activitylist-service/activities/search/activities":
            calls["activities"] += 1
            if calls["activities"] == 1:
                # Simulate expired token on first request
                return httpx.Response(401, text="Unauthorized")
            assert request.headers["Authorization"] == "Bearer jwt-token-2"
            return httpx.Response(200, json=[{"activityId": 123, "activityName": "Morning Run"}])

        if request.url.path == "/metrics-service/metrics/maxmet/daily/2026-10-21/2026-10-21":
            return httpx.Response(200, json={"generic": {"vo2MaxPreciseValue": 54.2}})

        return httpx.Response(404, text="Not Found")

    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    api = GarminPersonalAPIClient("my-secret-key", client=http_client)

    acts = api.get_activities(start=0, limit=5)
    assert len(acts) == 1
    assert acts[0]["activityId"] == 123
    assert calls["token"] == 2
    assert calls["activities"] == 2

    vo2 = api.get_vo2_max("2026-10-21")
    assert vo2["generic"]["vo2MaxPreciseValue"] == 54.2


def test_personal_api_token_exchange_error():
    clear_jwt_cache()
    transport = httpx.MockTransport(lambda _req: httpx.Response(403, text="Forbidden"))
    http_client = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    api = GarminPersonalAPIClient("bad-key", client=http_client)

    with pytest.raises(GarminPersonalAPIError) as exc_info:
        api.get_daily_summary("2026-10-21")
    assert exc_info.value.status_code == 403


def test_personal_api_reuses_cached_jwt_across_instances():
    clear_jwt_cache()
    calls = {"token": 0, "activities": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == TOKEN_ENDPOINT:
            calls["token"] += 1
            return httpx.Response(200, json=f"cached-jwt-{calls['token']}")
        if request.url.path == "/activitylist-service/activities/search/activities":
            calls["activities"] += 1
            assert request.headers["Authorization"] == "Bearer cached-jwt-1"
            return httpx.Response(200, json=[{"activityId": 999}])
        return httpx.Response(404, text="Not Found")

    transport = httpx.MockTransport(handler)
    http1 = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    http2 = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)

    api1 = GarminPersonalAPIClient("shared-api-key", client=http1)
    assert api1.get_activities(start=0, limit=5) == [{"activityId": 999}]

    api2 = GarminPersonalAPIClient("shared-api-key", client=http2)
    assert api2.get_activities(start=0, limit=5) == [{"activityId": 999}]

    assert calls["token"] == 1
    assert calls["activities"] == 2


def test_personal_api_persisted_jwt_survives_cold_start():
    clear_jwt_cache()
    persisted: dict[str, tuple[str, float]] = {}
    calls = {"token": 0, "activities": 0}

    def loader(key_hash: str):
        return persisted.get(key_hash)

    def saver(key_hash: str, token: str, exp: float):
        persisted[key_hash] = (token, exp)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == TOKEN_ENDPOINT:
            calls["token"] += 1
            return httpx.Response(200, json="persisted-jwt-1")
        if request.url.path == "/activitylist-service/activities/search/activities":
            calls["activities"] += 1
            assert request.headers["Authorization"] == "Bearer persisted-jwt-1"
            return httpx.Response(200, json=[{"activityId": 7}])
        return httpx.Response(404, text="Not Found")

    transport = httpx.MockTransport(handler)
    http1 = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    api1 = GarminPersonalAPIClient("cold-start-key", client=http1, jwt_loader=loader, jwt_saver=saver)
    assert api1.get_activities(start=0, limit=5) == [{"activityId": 7}]

    # Simulate Render restart wiping in-memory cache
    clear_jwt_cache()
    http2 = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    api2 = GarminPersonalAPIClient("cold-start-key", client=http2, jwt_loader=loader, jwt_saver=saver)
    assert api2.get_activities(start=0, limit=5) == [{"activityId": 7}]

    assert calls["token"] == 1
    assert calls["activities"] == 2


def test_personal_api_429_token_cooldown_prevents_retry_storm():
    clear_jwt_cache()
    calls = {"token": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == TOKEN_ENDPOINT:
            calls["token"] += 1
            return httpx.Response(429, text="Too Many Requests", headers={"Retry-After": "90"})
        return httpx.Response(404, text="Not Found")

    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(base_url="https://personal.connectapi.garmin.com", transport=transport)
    api = GarminPersonalAPIClient("rate-limited-key", client=http_client)

    with pytest.raises(GarminPersonalAPIError) as exc1:
        api.get_activities(start=0, limit=5)
    assert exc1.value.status_code == 429
    assert exc1.value.retry_after == 90.0

    # Immediate second call must fail locally from cooldown without hitting /token again
    with pytest.raises(GarminPersonalAPIError) as exc2:
        api.get_activities(start=0, limit=5)
    assert exc2.value.status_code == 429
    assert "cooling down" in str(exc2.value)
    assert calls["token"] == 1
