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
