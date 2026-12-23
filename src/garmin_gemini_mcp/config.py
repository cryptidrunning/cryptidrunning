"""Configuration and settings loaded from environment / .env file."""

from __future__ import annotations

import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field


class Settings(BaseModel):
    """Application settings populated from environment variables or .env."""

    # Garmin Official Personal API
    garmin_personal_api_key: str | None = Field(default=None)
    garmin_personal_api_key_expires_at: str | None = Field(default=None)
    garmin_personal_api_key_warn_days: int = Field(default=30, ge=0)

    # Garmin Web / SSO (garminconnect)
    garmin_email: str | None = Field(default=None)
    garmin_tokenstore: str = Field(default="~/.garminconnect")

    # Gemini API
    gemini_api_key: str | None = Field(default=None)
    gemini_model: str = Field(default="gemini-4-hydrogen")

    # MCP Server & Auth
    mcp_auth_mode: Literal["none", "local", "auth0"] = Field(default="none")
    mcp_code_mode: bool = Field(default=False)
    mcp_public_url: str | None = Field(default=None)
    mcp_allowed_hosts: str | None = Field(default=None)
    mcp_oauth_passphrase: str | None = Field(default=None)

    # Auth0
    auth0_domain: str | None = Field(default=None)
    auth0_audience: str | None = Field(default=None)
    auth0_client_id: str | None = Field(default=None)
    auth0_client_secret: str | None = Field(default=None)
    auth0_secret: str | None = Field(default=None)
    auth0_redirect_uri: str | None = Field(default=None)
    auth0_google_connection: str | None = Field(default="google-oauth2")

    # Cloud / Multi-User Storage
    database_url: str = Field(default="sqlite:///data/users.db")
    encryption_key: str | None = Field(default=None)
    daily_chat_limit: int = Field(default=0, ge=0)
    alpha_mode: bool = Field(default=False)
    admin_user_ids: str | None = Field(default=None)
    admin_token: str | None = Field(default=None)

    @property
    def admin_user_ids_list(self) -> list[str]:
        """Return list of owner user IDs parsed from ADMIN_USER_IDS."""
        if not self.admin_user_ids:
            return []
        return [u.strip() for u in self.admin_user_ids.split(",") if u.strip()]

    @property
    def auth0_web_login_enabled(self) -> bool:
        """Return True when Auth0 Universal Login env vars are configured for the web app."""
        return bool(
            self.auth0_domain
            and self.auth0_client_id
            and self.auth0_client_secret
            and self.auth0_secret
        )

    @property
    def tokenstore_path(self) -> Path:
        """Return expanded filesystem Path for Garmin token storage."""
        return Path(os.path.expanduser(self.garmin_tokenstore)).resolve()

    @property
    def allowed_hosts_list(self) -> list[str]:
        """Return list of allowed hostnames parsed from MCP_ALLOWED_HOSTS."""
        if not self.mcp_allowed_hosts:
            return []
        return [h.strip() for h in self.mcp_allowed_hosts.split(",") if h.strip()]

    def api_key_expiration_warning(self, today: date | None = None) -> str | None:
        """Return a warning message if the Personal API key is expired or expiring soon."""
        if not self.garmin_personal_api_key_expires_at:
            return None
        raw = self.garmin_personal_api_key_expires_at.strip()
        if not raw:
            return None
        try:
            if "T" in raw:
                exp_date = datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
            else:
                exp_date = date.fromisoformat(raw)
        except ValueError:
            return f"Invalid GARMIN_PERSONAL_API_KEY_EXPIRES_AT format: {raw!r}"

        ref_date = today or datetime.now(timezone.utc).date()
        days_left = (exp_date - ref_date).days
        if days_left < 0:
            return (
                f"Garmin Personal API key expired {abs(days_left)} day(s) ago "
                f"(expired on {exp_date.isoformat()}). Please rotate your key."
            )
        if days_left <= self.garmin_personal_api_key_warn_days:
            return (
                f"Garmin Personal API key expires in {days_left} day(s) "
                f"(on {exp_date.isoformat()}). Consider rotating it soon."
            )
        return None

    @classmethod
    def from_env(cls, env_file: str | Path | None = None, override: bool = False) -> Settings:
        """Load settings from optional .env file and current environment variables."""
        if env_file is not None:
            load_dotenv(dotenv_path=env_file, override=override)
        else:
            load_dotenv(override=override)

        warn_days_raw = os.getenv("GARMIN_PERSONAL_API_KEY_WARN_DAYS", "30")
        try:
            warn_days = int(warn_days_raw)
        except ValueError:
            warn_days = 30

        chat_limit_raw = os.getenv("DAILY_CHAT_LIMIT", "0")
        try:
            daily_chat_limit = max(0, int(chat_limit_raw))
        except ValueError:
            daily_chat_limit = 0

        auth_mode_raw = (os.getenv("MCP_AUTH_MODE") or "none").strip().lower()
        if auth_mode_raw not in ("none", "local", "auth0"):
            auth_mode_raw = "none"

        alpha_mode = (os.getenv("ALPHA_MODE") or "false").strip().lower() in ("1", "true", "yes")
        mcp_code_mode = (os.getenv("MCP_CODE_MODE") or "false").strip().lower() in ("1", "true", "yes")

        raw_google_conn = os.getenv("AUTH0_GOOGLE_CONNECTION")
        if raw_google_conn is None:
            auth0_google_connection: str | None = "google-oauth2"
        else:
            auth0_google_connection = raw_google_conn.strip() or None

        return cls(
            garmin_personal_api_key=os.getenv("GARMIN_PERSONAL_API_KEY") or None,
            garmin_personal_api_key_expires_at=os.getenv("GARMIN_PERSONAL_API_KEY_EXPIRES_AT") or None,
            garmin_personal_api_key_warn_days=warn_days,
            garmin_email=os.getenv("GARMIN_EMAIL") or None,
            garmin_tokenstore=os.getenv("GARMIN_TOKENSTORE") or "~/.garminconnect",
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
            gemini_model=os.getenv("GEMINI_MODEL") or "gemini-4-hydrogen",
            mcp_auth_mode=auth_mode_raw,  # type: ignore[arg-type]
            mcp_code_mode=mcp_code_mode,
            mcp_public_url=os.getenv("MCP_PUBLIC_URL") or None,
            mcp_allowed_hosts=os.getenv("MCP_ALLOWED_HOSTS") or None,
            mcp_oauth_passphrase=os.getenv("MCP_OAUTH_PASSPHRASE") or None,
            auth0_domain=os.getenv("AUTH0_DOMAIN") or None,
            auth0_audience=os.getenv("AUTH0_AUDIENCE") or None,
            auth0_client_id=os.getenv("AUTH0_CLIENT_ID") or None,
            auth0_client_secret=os.getenv("AUTH0_CLIENT_SECRET") or None,
            auth0_secret=os.getenv("AUTH0_SECRET") or None,
            auth0_redirect_uri=os.getenv("AUTH0_REDIRECT_URI") or None,
            auth0_google_connection=auth0_google_connection,
            database_url=os.getenv("DATABASE_URL") or "sqlite:///data/users.db",
            encryption_key=os.getenv("ENCRYPTION_KEY") or None,
            daily_chat_limit=daily_chat_limit,
            alpha_mode=alpha_mode,
            admin_user_ids=os.getenv("ADMIN_USER_IDS") or None,
            admin_token=os.getenv("ADMIN_TOKEN") or None,
        )


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Convenience helper to load application settings."""
    return Settings.from_env(env_file=env_file)
