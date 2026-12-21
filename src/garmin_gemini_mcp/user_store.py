"""Encrypted multi-user credential store (SQLite locally, Postgres/Supabase in cloud)."""

from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, Field


class UserCredentials(BaseModel):
    """Per-user Garmin credentials and metadata stored encrypted at rest."""

    user_id: str
    garmin_personal_api_key: str | None = None
    garmin_personal_api_key_expires_at: str | None = None
    garmin_email: str | None = None
    garmin_display_name: str | None = None
    garmin_sso_tokens_json: str | None = None
    gemini_api_key: str | None = None
    athlete_profile: str | None = None
    training_cycles_json: str | None = None
    last_rpe_json: str | None = None
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def public_summary(self) -> dict[str, Any]:
        """Return non-secret connection status for UI display."""
        return {
            "user_id": self.user_id,
            "has_personal_api_key": bool(self.garmin_personal_api_key),
            "personal_api_key_expires_at": self.garmin_personal_api_key_expires_at,
            "garmin_email": self.garmin_email,
            "has_web_sso_tokens": bool(self.garmin_sso_tokens_json),
            "has_gemini_api_key": bool(self.gemini_api_key),
            "has_athlete_profile": bool(self.athlete_profile),
            "updated_at": self.updated_at,
        }


def _derive_fernet_key(secret: str | None) -> bytes:
    """Derive a valid 32-byte url-safe base64 Fernet key from an arbitrary string or key."""
    if not secret:
        # Fallback ephemeral/dev key when ENCRYPTION_KEY is not set
        digest = hashlib.sha256(b"garmin-gemini-mcp-dev-key").digest()
        return base64.urlsafe_b64encode(digest)
    raw = secret.strip().encode("utf-8")
    try:
        Fernet(raw)
        return raw
    except Exception:
        digest = hashlib.sha256(raw).digest()
        return base64.urlsafe_b64encode(digest)


class EncryptedUserStore:
    """Stores per-user Garmin credentials encrypted with Fernet in SQLite or Postgres."""

    def __init__(
        self,
        database_url: str = "sqlite:///data/users.db",
        encryption_key: str | None = None,
    ) -> None:
        self.database_url = database_url
        self._fernet = Fernet(_derive_fernet_key(encryption_key))
        self._is_postgres = database_url.startswith(("postgres://", "postgresql://"))
        self._sqlite_path: Path | None = None

        if not self._is_postgres:
            path_str = database_url.removeprefix("sqlite:///")
            self._sqlite_path = Path(path_str)
            if str(self._sqlite_path) != ":memory:":
                self._sqlite_path.parent.mkdir(parents=True, exist_ok=True)

        self._init_schema()

    def _connect_sqlite(self) -> sqlite3.Connection:
        assert self._sqlite_path is not None
        return sqlite3.connect(str(self._sqlite_path))

    def _connect_postgres(self) -> Any:
        try:
            import psycopg
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "psycopg is required for PostgreSQL DATABASE_URL. "
                "Install with `pip install garmin-gemini-mcp[cloud]`."
            ) from exc
        return psycopg.connect(self.database_url, connect_timeout=10)

    def _init_schema(self) -> None:
        if self._is_postgres:
            ddl = """
            CREATE TABLE IF NOT EXISTS public.user_credentials (
                user_id TEXT PRIMARY KEY,
                encrypted_payload TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
            oauth_ddl = """
            CREATE TABLE IF NOT EXISTS public.oauth_kv (
                kind TEXT NOT NULL,
                item_key TEXT NOT NULL,
                encrypted_payload TEXT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (kind, item_key)
            )
            """
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(ddl)
                    cur.execute(
                        "CREATE INDEX IF NOT EXISTS idx_user_credentials_updated_at "
                        "ON public.user_credentials (updated_at DESC)"
                    )
                    cur.execute(oauth_ddl)
                    cur.execute("ALTER TABLE public.oauth_kv ENABLE ROW LEVEL SECURITY")
                conn.commit()
        else:
            ddl = """
            CREATE TABLE IF NOT EXISTS user_credentials (
                user_id TEXT PRIMARY KEY,
                encrypted_payload TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
            oauth_ddl = """
            CREATE TABLE IF NOT EXISTS oauth_kv (
                kind TEXT NOT NULL,
                item_key TEXT NOT NULL,
                encrypted_payload TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (kind, item_key)
            )
            """
            with self._connect_sqlite() as conn:
                conn.execute(ddl)
                conn.execute(oauth_ddl)
                conn.commit()

    def _encrypt(self, creds: UserCredentials) -> str:
        payload = creds.model_dump_json().encode("utf-8")
        return self._fernet.encrypt(payload).decode("utf-8")

    def _decrypt(self, token: str) -> UserCredentials:
        try:
            raw = self._fernet.decrypt(token.encode("utf-8"))
        except InvalidToken as exc:
            raise ValueError("Failed to decrypt stored user credentials (invalid ENCRYPTION_KEY)") from exc
        return UserCredentials.model_validate(json.loads(raw.decode("utf-8")))

    def save(self, creds: UserCredentials) -> UserCredentials:
        """Encrypt and upsert a user's Garmin credentials."""
        creds.updated_at = datetime.now(timezone.utc).isoformat()
        encrypted = self._encrypt(creds)

        if self._is_postgres:
            sql = """
            INSERT INTO user_credentials (user_id, encrypted_payload, updated_at)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE
            SET encrypted_payload = EXCLUDED.encrypted_payload,
                updated_at = EXCLUDED.updated_at
            """
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (creds.user_id, encrypted, creds.updated_at))
                conn.commit()
        else:
            sql = """
            INSERT INTO user_credentials (user_id, encrypted_payload, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE
            SET encrypted_payload = excluded.encrypted_payload,
                updated_at = excluded.updated_at
            """
            with self._connect_sqlite() as conn:
                conn.execute(sql, (creds.user_id, encrypted, creds.updated_at))
                conn.commit()
        return creds

    def get(self, user_id: str) -> UserCredentials | None:
        """Retrieve and decrypt a user's Garmin credentials, or None if not found."""
        if self._is_postgres:
            sql = "SELECT encrypted_payload FROM user_credentials WHERE user_id = %s"
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (user_id,))
                    row = cur.fetchone()
        else:
            sql = "SELECT encrypted_payload FROM user_credentials WHERE user_id = ?"
            with self._connect_sqlite() as conn:
                cur = conn.execute(sql, (user_id,))
                row = cur.fetchone()

        if not row:
            return None
        return self._decrypt(row[0])

    def delete(self, user_id: str) -> bool:
        """Delete a user's stored credentials."""
        if self._is_postgres:
            sql = "DELETE FROM user_credentials WHERE user_id = %s"
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (user_id,))
                    deleted = cur.rowcount > 0
                conn.commit()
                return deleted
        else:
            sql = "DELETE FROM user_credentials WHERE user_id = ?"
            with self._connect_sqlite() as conn:
                cur = conn.execute(sql, (user_id,))
                conn.commit()
                return cur.rowcount > 0

    def put_oauth_item(self, kind: str, item_key: str, payload: dict[str, Any]) -> None:
        """Encrypt and persist an OAuth client/code/token record."""
        now = datetime.now(timezone.utc).isoformat()
        encrypted = self._fernet.encrypt(json.dumps(payload).encode("utf-8")).decode("utf-8")
        if self._is_postgres:
            sql = """
            INSERT INTO public.oauth_kv (kind, item_key, encrypted_payload, updated_at)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (kind, item_key) DO UPDATE
            SET encrypted_payload = EXCLUDED.encrypted_payload,
                updated_at = EXCLUDED.updated_at
            """
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (kind, item_key, encrypted, now))
                conn.commit()
        else:
            sql = """
            INSERT INTO oauth_kv (kind, item_key, encrypted_payload, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(kind, item_key) DO UPDATE
            SET encrypted_payload = excluded.encrypted_payload,
                updated_at = excluded.updated_at
            """
            with self._connect_sqlite() as conn:
                conn.execute(sql, (kind, item_key, encrypted, now))
                conn.commit()

    def get_oauth_item(self, kind: str, item_key: str) -> dict[str, Any] | None:
        """Load and decrypt an OAuth client/code/token record, or None if missing/corrupt."""
        if self._is_postgres:
            sql = "SELECT encrypted_payload FROM public.oauth_kv WHERE kind = %s AND item_key = %s"
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (kind, item_key))
                    row = cur.fetchone()
        else:
            sql = "SELECT encrypted_payload FROM oauth_kv WHERE kind = ? AND item_key = ?"
            with self._connect_sqlite() as conn:
                cur = conn.execute(sql, (kind, item_key))
                row = cur.fetchone()
        if not row:
            return None
        try:
            raw = self._fernet.decrypt(row[0].encode("utf-8"))
            parsed = json.loads(raw.decode("utf-8"))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    def delete_oauth_item(self, kind: str, item_key: str) -> None:
        """Delete a persisted OAuth client/code/token record."""
        if self._is_postgres:
            sql = "DELETE FROM public.oauth_kv WHERE kind = %s AND item_key = %s"
            with self._connect_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, (kind, item_key))
                conn.commit()
        else:
            sql = "DELETE FROM oauth_kv WHERE kind = ? AND item_key = ?"
            with self._connect_sqlite() as conn:
                conn.execute(sql, (kind, item_key))
                conn.commit()
