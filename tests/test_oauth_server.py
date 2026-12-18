"""Unit tests for oauth.py and server.py."""

from unittest.mock import MagicMock

import pytest
from mcp.server.auth.provider import AuthorizationParams
from mcp.shared.auth import OAuthClientInformationFull
from pydantic import AnyUrl

from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.oauth import (
    Auth0TokenVerifier,
    LocalOAuthProvider,
    build_transport_security,
)
from garmin_gemini_mcp.server import create_mcp_server


def test_transport_security_hosts():
    ts = build_transport_security(
        public_url="https://garmin.example.com",
        allowed_hosts=["extra.example.com"],
    )
    assert ts.enable_dns_rebinding_protection is True
    assert "garmin.example.com" in ts.allowed_hosts
    assert "extra.example.com" in ts.allowed_hosts
    assert "https://garmin.example.com" in ts.allowed_origins


@pytest.mark.asyncio
async def test_auth0_token_verifier():
    fake_api = MagicMock()
    fake_api.verify_access_token.return_value = {
        "sub": "auth0|user123",
        "scope": "garmin:read garmin:write",
        "exp": 1893456000,
    }
    verifier = Auth0TokenVerifier(
        domain="example.us.auth0.com",
        audience="https://garmin-mcp.example.com",
        api_client=fake_api,
    )
    tok = await verifier.verify_token("valid-jwt")
    assert tok is not None
    assert tok.client_id == "auth0|user123"
    assert tok.scopes == ["garmin:read", "garmin:write"]

    fake_api.verify_access_token.side_effect = RuntimeError("bad token")
    assert await verifier.verify_token("invalid-jwt") is None


@pytest.mark.asyncio
async def test_local_oauth_provider_dcr_and_token_flow():
    provider = LocalOAuthProvider(passphrase="secret")
    client = OAuthClientInformationFull(
        client_id="test-client-1",
        redirect_uris=[AnyUrl("http://localhost:9999/callback")],
        client_name="Test Client",
    )
    await provider.register_client(client)
    assert client.client_id is not None
    loaded = await provider.get_client(client.client_id)
    assert loaded is not None

    redirect_url = await provider.authorize(
        client,
        AuthorizationParams(
            state="xyz",
            scopes=["garmin:read"],
            code_challenge="challenge123",
            redirect_uri=AnyUrl("http://localhost:9999/callback"),
            redirect_uri_provided_explicitly=True,
        ),
    )
    assert "code=" in redirect_url and "state=xyz" in redirect_url
    code_str = redirect_url.split("code=")[1].split("&")[0]

    auth_code = await provider.load_authorization_code(client, code_str)
    assert auth_code is not None
    oauth_token = await provider.exchange_authorization_code(client, auth_code)
    assert oauth_token.access_token
    assert oauth_token.refresh_token

    access = await provider.load_access_token(oauth_token.access_token)
    assert access is not None and access.scopes == ["garmin:read"]

    await provider.revoke_token(access)
    assert await provider.load_access_token(oauth_token.access_token) is None


def test_create_mcp_server_modes():
    connector = MagicMock()
    settings_local = Settings(mcp_auth_mode="local", mcp_public_url="https://mcp.example.com")
    mcp_local, ts_local = create_mcp_server(settings_local, connector=connector)
    assert mcp_local.name == "garmin-connect"
    assert "mcp.example.com" in ts_local.allowed_hosts

    settings_auth0 = Settings(
        mcp_auth_mode="auth0",
        mcp_public_url="https://mcp.example.com",
        auth0_domain="tenant.us.auth0.com",
        auth0_audience="https://mcp.example.com",
    )
    mcp_auth0, _ = create_mcp_server(settings_auth0, connector=connector)
    assert mcp_auth0.name == "garmin-connect"


@pytest.mark.asyncio
async def test_morning_report_mcp_tool_registered():
    connector = MagicMock()
    connector.get_calendar_month.return_value = {
        "data": {"calendarItems": [{"title": "Threshold 3x6min", "itemType": "workout", "date": "2026-12-18"}]}
    }
    connector.get_activities.return_value = {
        "data": [{"activityName": "Easy 5mi", "startTimeLocal": "2026-12-17 07:00:00", "distance": 8046.7, "duration": 2400, "averageHR": 135}]
    }
    connector.get_training_readiness.return_value = {"data": {"score": 84}}
    connector.get_hrv.return_value = {"data": {"hrvSummary": {"lastNightAvg": 52, "status": "BALANCED"}}}
    connector.get_sleep.return_value = {"data": {"dailySleepDTO": {"sleepTimeSeconds": 28800, "sleepScores": {"overall": {"value": 88}}}}}

    mcp, _ = create_mcp_server(Settings(mcp_auth_mode="none"), connector=connector)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert "get_morning_report_block" in names
    result = await mcp.call_tool("get_morning_report_block", {"calendar_date": "2026-12-18"})
    text = str(result)
    assert "Threshold 3x6min" in text
    assert "Easy 5mi" in text
