"""Unit tests for config.py."""

from datetime import date

from garmin_gemini_mcp.config import Settings, load_settings


def test_settings_defaults():
    s = Settings()
    assert s.garmin_personal_api_key_warn_days == 30
    assert s.garmin_tokenstore == "~/.garminconnect"
    assert s.gemini_model == "gemini-4-hydrogen"
    assert s.mcp_auth_mode == "none"
    assert s.allowed_hosts_list == []
    assert s.api_key_expiration_warning() is None


def test_settings_from_env_and_allowed_hosts(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "GARMIN_PERSONAL_API_KEY=test-key\n"
        "GARMIN_PERSONAL_API_KEY_EXPIRES_AT=2026-12-25\n"
        "GARMIN_PERSONAL_API_KEY_WARN_DAYS=15\n"
        "MCP_AUTH_MODE=auth0\n"
        "MCP_ALLOWED_HOSTS=example.com, mcp.example.com\n"
        "AUTH0_DOMAIN=tenant.us.auth0.com\n"
        "AUTH0_AUDIENCE=https://garmin-mcp.example.com\n",
        encoding="utf-8",
    )
    for k in (
        "GARMIN_PERSONAL_API_KEY",
        "GARMIN_PERSONAL_API_KEY_EXPIRES_AT",
        "GARMIN_PERSONAL_API_KEY_WARN_DAYS",
        "MCP_AUTH_MODE",
        "MCP_ALLOWED_HOSTS",
        "AUTH0_DOMAIN",
        "AUTH0_AUDIENCE",
    ):
        monkeypatch.delenv(k, raising=False)

    s = load_settings(env_file=env_file)
    assert s.garmin_personal_api_key == "test-key"
    assert s.garmin_personal_api_key_warn_days == 15
    assert s.mcp_auth_mode == "auth0"
    assert s.allowed_hosts_list == ["example.com", "mcp.example.com"]
    assert s.auth0_domain == "tenant.us.auth0.com"
    assert s.auth0_audience == "https://garmin-mcp.example.com"


def test_api_key_expiration_warning():
    s = Settings(
        garmin_personal_api_key_expires_at="2026-12-20",
        garmin_personal_api_key_warn_days=10,
    )
    # Within warning window
    warn = s.api_key_expiration_warning(today=date(2026, 12, 15))
    assert warn is not None and "expires in 5 day(s)" in warn

    # Already expired
    expired = s.api_key_expiration_warning(today=date(2026, 12, 22))
    assert expired is not None and "expired 2 day(s) ago" in expired

    # Far in the future
    ok = s.api_key_expiration_warning(today=date(2026, 11, 1))
    assert ok is None
