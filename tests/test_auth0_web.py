"""Unit tests for Auth0 Universal Login integration (auth0_web.py + web_app.py + cloud_app.py)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from auth0_server_python.auth_types import StateData, TransactionData
from starlette.testclient import TestClient

from garmin_gemini_mcp.auth0_web import (
    Auth0WebAuth,
    CookieMutationBuffer,
    MAX_COOKIE_CHUNK,
    StarletteCookieStateStore,
    StarletteCookieTransactionStore,
)
from garmin_gemini_mcp.cloud_app import create_cloud_app
from garmin_gemini_mcp.config import Settings
from garmin_gemini_mcp.user_store import EncryptedUserStore
from garmin_gemini_mcp.web_app import create_web_app

_TEST_SECRET = "a" * 64


@pytest.mark.asyncio
async def test_cookie_state_store_roundtrip_and_chunking():
    store = StarletteCookieStateStore(secret=_TEST_SECRET)
    long_token = "x" * (MAX_COOKIE_CHUNK + 1200)
    state = StateData(
        user={"sub": "auth0|runner-1", "name": "Chris", "email": "chris@example.com"},
        id_token=long_token,
        internal={"sid": "sid-123", "created_at": 1000},
    )

    buf = CookieMutationBuffer()
    await store.set("_a0_session", state, options={"request": SimpleNamespace(cookies={}), "cookie_buffer": buf})

    # Large payload must be chunked across _a0_session.0, _a0_session.1, ...
    assert "_a0_session" in buf.deletes
    chunk_cookies = {k: v for k, (v, _) in buf.writes.items()}
    assert "_a0_session.0" in chunk_cookies
    assert "_a0_session.1" in chunk_cookies

    loaded = await store.get("_a0_session", options={"request": SimpleNamespace(cookies=chunk_cookies)})
    assert isinstance(loaded, StateData)
    assert loaded.user is not None
    assert loaded.user.sub == "auth0|runner-1"
    assert loaded.id_token == long_token

    # Corrupted cookie must gracefully return None
    bad = await store.get("_a0_session", options={"request": SimpleNamespace(cookies={"_a0_session": "tampered"})})
    assert bad is None

    # Delete removes base cookie and chunk cookies
    del_buf = CookieMutationBuffer()
    await store.delete("_a0_session", options={"request": SimpleNamespace(cookies=chunk_cookies), "cookie_buffer": del_buf})
    assert "_a0_session" in del_buf.deletes
    assert "_a0_session.0" in del_buf.deletes
    assert "_a0_session.1" in del_buf.deletes


@pytest.mark.asyncio
async def test_cookie_transaction_store_roundtrip():
    store = StarletteCookieTransactionStore(secret=_TEST_SECRET)
    tx = TransactionData(
        code_verifier="verifier-123",
        state="state-456",
        nonce="nonce-789",
        redirect_uri="https://cryptidrunning.onrender.com/callback",
        app_state={"return_to": "/profile"},
    )
    buf = CookieMutationBuffer()
    await store.set("_a0_tx", tx, options={"request": SimpleNamespace(cookies={}), "cookie_buffer": buf})
    cookies = {k: v for k, (v, _) in buf.writes.items()}

    loaded = await store.get("_a0_tx", options={"request": SimpleNamespace(cookies=cookies)})
    assert isinstance(loaded, TransactionData)
    assert loaded.state == "state-456"
    assert loaded.app_state == {"return_to": "/profile"}

    corrupt = await store.get("_a0_tx", options={"request": SimpleNamespace(cookies={"_a0_tx": "bad"})})
    assert corrupt is None


def test_auth0_web_routes_login_callback_profile_logout_and_isolation(tmp_path):
    settings = Settings(
        auth0_domain="example.us.auth0.com",
        auth0_client_id="client-id-123",
        auth0_client_secret="client-secret-456",
        auth0_secret=_TEST_SECRET,
        mcp_public_url="https://cryptidrunning.onrender.com",
        database_url=f"sqlite:///{tmp_path / 'auth0.db'}",
        alpha_mode=True,
    )
    store = EncryptedUserStore(database_url=settings.database_url, encryption_key="enc-key")

    active_user: dict[str, object] | None = None

    fake_sdk = MagicMock()

    async def fake_start_login(options=None, store_options=None):
        assert options is not None
        store_options["cookie_buffer"].set("_a0_tx", "tx-encrypted", max_age=600)
        hint = (options.authorization_params or {}).get("screen_hint", "")
        return f"https://example.us.auth0.com/authorize?screen_hint={hint}"

    async def fake_complete_login(url, store_options=None):
        nonlocal active_user
        if "error=access_denied" in url:
            raise ValueError("access_denied")
        assert url.startswith("https://")
        store_options["cookie_buffer"].delete("_a0_tx")
        store_options["cookie_buffer"].set("_a0_session", "sess-encrypted", max_age=86400)
        active_user = {
            "sub": "auth0|alice-123",
            "name": "Alice Runner",
            "email": "alice@example.com",
            "picture": "https://example.com/alice.png",
            "email_verified": True,
        }
        return {"app_state": {"return_to": "//evil.example.com" if "evil=1" in url else "/profile"}}

    async def fake_get_user(store_options=None):
        return active_user

    async def fake_logout(options=None, store_options=None):
        nonlocal active_user
        assert options is not None
        assert options.return_to == "https://cryptidrunning.onrender.com"
        store_options["cookie_buffer"].delete("_a0_session")
        active_user = None
        return "https://example.us.auth0.com/v2/logout?returnTo=https://cryptidrunning.onrender.com"

    fake_sdk.start_interactive_login = AsyncMock(side_effect=fake_start_login)
    fake_sdk.complete_interactive_login = AsyncMock(side_effect=fake_complete_login)
    fake_sdk.get_user = AsyncMock(side_effect=fake_get_user)
    fake_sdk.logout = AsyncMock(side_effect=fake_logout)

    auth0_web = Auth0WebAuth(
        domain="example.us.auth0.com",
        client_id="client-id-123",
        client_secret="client-secret-456",
        secret=_TEST_SECRET,
        public_url="https://cryptidrunning.onrender.com",
        client=fake_sdk,
    )

    app = create_web_app(settings, user_store=store, auth0_web=auth0_web)
    client = TestClient(app, follow_redirects=False)

    # Unauthenticated /api/me and /api/health
    r_me = client.get("/api/me")
    assert r_me.status_code == 200
    assert r_me.json() == {"auth0_web_enabled": True, "authenticated": False, "user": None}

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["auth0_web_login_enabled"] is True
    assert r_health.json()["auth0_authenticated"] is False

    # Protected /profile redirects unauthenticated users to /login
    r_prof_unauth = client.get("/profile")
    assert r_prof_unauth.status_code == 302
    assert r_prof_unauth.headers["location"] == "/login?return_to=/profile"

    # /login redirects to Auth0 and sets HttpOnly; SameSite=Lax; Secure cookie behind TLS proxy
    r_login = client.get(
        "/login?screen_hint=signup",
        headers={"X-Forwarded-Proto": "https"},
    )
    assert r_login.status_code == 302
    assert r_login.headers["location"].startswith("https://example.us.auth0.com/authorize")
    assert "screen_hint=signup" in r_login.headers["location"]
    set_cookie = r_login.headers.get("set-cookie", "").lower()
    assert "_a0_tx=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "secure" in set_cookie

    # /callback failure returns clean 400 HTML
    r_cb_err = client.get("/callback?error=access_denied", headers={"X-Forwarded-Proto": "https"})
    assert r_cb_err.status_code == 400
    assert "Try signing in again" in r_cb_err.text

    # /callback blocks open redirect //evil.example.com -> /
    r_cb_evil = client.get("/callback?code=ok&state=s&evil=1", headers={"X-Forwarded-Proto": "https"})
    assert r_cb_evil.status_code == 302
    assert r_cb_evil.headers["location"] == "/"

    # /callback success sets session cookie and redirects to safe /profile
    r_cb = client.get("/callback?code=ok&state=s", headers={"X-Forwarded-Proto": "https"})
    assert r_cb.status_code == 302
    assert r_cb.headers["location"] == "/profile"
    assert "_a0_session=" in r_cb.headers.get("set-cookie", "")

    # Authenticated /profile renders HTML and JSON
    r_prof = client.get("/profile")
    assert r_prof.status_code == 200
    assert "Alice Runner" in r_prof.text
    assert "alice@example.com" in r_prof.text

    r_prof_json = client.get("/profile", headers={"Accept": "application/json"})
    assert r_prof_json.status_code == 200
    assert r_prof_json.json()["user"]["sub"] == "auth0|alice-123"

    # Authenticated credentials save is scoped to Auth0 sub
    r_cred = client.post("/api/credentials", json={"garmin_email": "alice@garmin.test"})
    assert r_cred.status_code == 200
    assert r_cred.json()["user_id"] == "auth0|alice-123"
    saved = store.get("auth0|alice-123")
    assert saved is not None
    assert saved.garmin_email == "alice@garmin.test"

    # /logout clears session and redirects to Auth0 logout URL
    r_logout = client.get("/logout", headers={"X-Forwarded-Proto": "https"})
    assert r_logout.status_code == 302
    assert r_logout.headers["location"].startswith("https://example.us.auth0.com/v2/logout")
    assert client.get("/api/me").json()["authenticated"] is False


def test_auth0_routes_unconfigured_graceful(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'no_auth0.db'}")
    app = create_web_app(settings)
    client = TestClient(app, follow_redirects=False)

    assert client.get("/login").status_code == 503
    assert client.get("/callback").status_code == 503
    assert client.get("/logout").status_code == 302
    assert client.get("/profile").status_code == 302
    me = client.get("/api/me").json()
    assert me == {"auth0_web_enabled": False, "authenticated": False, "user": None}


def test_cloud_app_mounts_auth0_routes_alongside_mcp(tmp_path, monkeypatch):
    from auth0_server_python.auth_server.server_client import ServerClient

    async def fake_metadata(self, domain):
        return {
            "issuer": f"https://{domain}/",
            "authorization_endpoint": f"https://{domain}/authorize",
            "token_endpoint": f"https://{domain}/oauth/token",
            "end_session_endpoint": f"https://{domain}/v2/logout",
            "jwks_uri": f"https://{domain}/.well-known/jwks.json",
        }

    monkeypatch.setattr(ServerClient, "_get_oidc_metadata_cached", fake_metadata)

    settings = Settings(
        mcp_auth_mode="local",
        mcp_public_url="https://cryptidrunning.onrender.com",
        auth0_domain="cryptidrunning-test.us.auth0.com",
        auth0_client_id="client-id",
        auth0_client_secret="client-secret",
        auth0_secret=_TEST_SECRET,
        database_url=f"sqlite:///{tmp_path / 'cloud_auth0.db'}",
    )
    app = create_cloud_app(settings)
    with TestClient(app, follow_redirects=False) as client:
        assert client.get("/api/me").json()["auth0_web_enabled"] is True
        r_login = client.get("/login")
        assert r_login.status_code == 302
        assert "cryptidrunning-test.us.auth0.com/authorize" in r_login.headers["location"]
        assert client.get("/.well-known/oauth-authorization-server").status_code == 200


@pytest.mark.asyncio
async def test_local_oauth_persistence_across_restart_and_subject_binding(tmp_path):
    from mcp.server.auth.provider import AuthorizationParams
    from mcp.shared.auth import OAuthClientInformationFull
    from pydantic import AnyUrl

    from garmin_gemini_mcp.oauth import LocalOAuthProvider, current_auth_subject

    db_url = f"sqlite:///{tmp_path / 'oauth_persist.db'}"
    store1 = EncryptedUserStore(database_url=db_url, encryption_key="enc-key-123")
    provider1 = LocalOAuthProvider(store=store1)

    client_info = OAuthClientInformationFull(
        client_id="gemini-client-1",
        redirect_uris=[AnyUrl("https://gemini.google.com/oauth/callback")],
        client_name="Gemini",
    )
    await provider1.register_client(client_info)

    tok_ctx = current_auth_subject.set("auth0|alice-99")
    try:
        redir = await provider1.authorize(
            client_info,
            AuthorizationParams(
                state="st-1",
                scopes=["garmin:read"],
                code_challenge="chal-1",
                redirect_uri=AnyUrl("https://gemini.google.com/oauth/callback"),
                redirect_uri_provided_explicitly=True,
            ),
        )
    finally:
        current_auth_subject.reset(tok_ctx)

    code_str = redir.split("code=")[1].split("&")[0]
    auth_code = await provider1.load_authorization_code(client_info, code_str)
    assert auth_code is not None and auth_code.subject == "auth0|alice-99"

    issued = await provider1.exchange_authorization_code(client_info, auth_code)

    # Simulate Render restart: fresh EncryptedUserStore + fresh LocalOAuthProvider
    store2 = EncryptedUserStore(database_url=db_url, encryption_key="enc-key-123")
    provider2 = LocalOAuthProvider(store=store2)

    loaded_client = await provider2.get_client("gemini-client-1")
    assert loaded_client is not None
    loaded_access = await provider2.load_access_token(issued.access_token)
    assert loaded_access is not None
    assert loaded_access.subject == "auth0|alice-99"

    loaded_refresh = await provider2.load_refresh_token(loaded_client, issued.refresh_token or "")
    assert loaded_refresh is not None
    assert loaded_refresh.subject == "auth0|alice-99"

    rotated = await provider2.exchange_refresh_token(loaded_client, loaded_refresh, ["garmin:read"])
    rotated_access = await provider2.load_access_token(rotated.access_token)
    assert rotated_access is not None and rotated_access.subject == "auth0|alice-99"


@pytest.mark.asyncio
async def test_mcp_server_per_user_isolation_and_clean_errors(tmp_path, monkeypatch):
    from mcp.server.auth.middleware.auth_context import auth_context_var
    from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
    from mcp.server.auth.provider import AccessToken

    from garmin_gemini_mcp.personal_api import GarminPersonalAPIClient
    from garmin_gemini_mcp.server import create_mcp_server
    from garmin_gemini_mcp.user_store import UserCredentials

    store = EncryptedUserStore(database_url=f"sqlite:///{tmp_path / 'mcp_multi.db'}", encryption_key="k")
    store.save(UserCredentials(user_id="auth0|alice", garmin_personal_api_key="GCDC_ALICE_KEY"))

    seen_keys: list[str] = []

    def fake_get_activities(self, start=0, limit=20):
        seen_keys.append(self._api_key)
        return [{"activityName": f"Run for {self._api_key}", "distance": 5000.0}]

    monkeypatch.setattr(GarminPersonalAPIClient, "get_activities", fake_get_activities)

    settings = Settings(
        garmin_personal_api_key="OWNER_ENV_KEY_MUST_NOT_LEAK",
        mcp_auth_mode="local",
        mcp_public_url="https://cryptidrunning.onrender.com",
        alpha_mode=True,
    )
    mcp, _ = create_mcp_server(settings, user_store=store)

    # User A (Alice) -> gets Alice's key from Supabase/SQLite
    t_alice = auth_context_var.set(
        AuthenticatedUser(AccessToken(token="t1", client_id="gem", scopes=[], subject="auth0|alice"))
    )
    try:
        res_alice = str(await mcp.call_tool("get_activities", {"limit": 5}))
        assert "GCDC_ALICE_KEY" in res_alice
        assert "OWNER_ENV_KEY_MUST_NOT_LEAK" not in res_alice
        # Web/SSO-only endpoint returns structured web_sso_required message instead of crashing
        res_tr = str(await mcp.call_tool("get_training_readiness", {"calendar_date": "2026-12-20"}))
        assert "web_sso_required" in res_tr
    finally:
        auth_context_var.reset(t_alice)

    # User B (Bob, no Garmin key saved) -> gets clean garmin_not_connected message, NEVER owner's or Alice's key
    t_bob = auth_context_var.set(
        AuthenticatedUser(AccessToken(token="t2", client_id="gem", scopes=[], subject="auth0|bob"))
    )
    try:
        res_bob = str(await mcp.call_tool("get_activities", {"limit": 5}))
        assert "garmin_not_connected" in res_bob
        assert "OWNER_ENV_KEY_MUST_NOT_LEAK" not in res_bob
        assert "GCDC_ALICE_KEY" not in res_bob
    finally:
        auth_context_var.reset(t_bob)

    assert seen_keys == ["GCDC_ALICE_KEY"]


def test_cloud_app_authorize_redirects_unauthenticated_to_auth0_login(tmp_path):
    settings = Settings(
        mcp_auth_mode="local",
        mcp_public_url="https://cryptidrunning.onrender.com",
        database_url=f"sqlite:///{tmp_path / 'cloud_gate.db'}",
        encryption_key="enc",
        alpha_mode=True,
    )
    fake_sdk = MagicMock()
    fake_sdk.get_user = AsyncMock(return_value=None)
    auth0_web = Auth0WebAuth(
        domain="example.us.auth0.com",
        client_id="cid",
        client_secret="csec",
        secret=_TEST_SECRET,
        public_url="https://cryptidrunning.onrender.com",
        client=fake_sdk,
    )

    app = create_cloud_app(settings, auth0_web=auth0_web)
    with TestClient(app, follow_redirects=False) as client:
        r = client.get("/authorize?client_id=c1&response_type=code")
        assert r.status_code == 302
        assert r.headers["location"].startswith("/login?return_to=%2Fauthorize%3F")
