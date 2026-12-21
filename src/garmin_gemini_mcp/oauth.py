"""OAuth 2.1 + PKCE + RFC 7591 local provider and Auth0 TokenVerifier for MCPServer."""

from __future__ import annotations

import inspect
import secrets
import time
from contextvars import ContextVar
from typing import Any
from urllib.parse import urlencode, urlparse

current_auth_subject: ContextVar[str | None] = ContextVar("current_auth_subject", default=None)

from auth0_api_python import ApiClient, ApiClientOptions
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    TokenVerifier,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyHttpUrl


def build_transport_security(
    *,
    public_url: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> TransportSecuritySettings:
    """Build TransportSecuritySettings from --public-url and --allowed-hosts."""
    hosts: list[str] = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
    origins: list[str] = [
        "http://127.0.0.1:*",
        "http://localhost:*",
        "http://[::1]:*",
    ]

    if public_url:
        parsed = urlparse(public_url)
        if parsed.netloc and parsed.netloc not in hosts:
            hosts.append(parsed.netloc)
        if parsed.scheme and parsed.netloc:
            origin = f"{parsed.scheme}://{parsed.netloc}"
            if origin not in origins:
                origins.append(origin)

    for host in allowed_hosts or []:
        h = host.strip()
        if h and h not in hosts:
            hosts.append(h)

    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
        allowed_origins=origins,
    )


class Auth0TokenVerifier(TokenVerifier):
    """MCP TokenVerifier backed by `auth0-api-python`."""

    def __init__(
        self,
        domain: str,
        audience: str,
        *,
        api_client: ApiClient | None = None,
    ) -> None:
        if not domain or not audience:
            raise ValueError("AUTH0_DOMAIN and AUTH0_AUDIENCE are required for auth0 mode")
        self.domain = domain.removeprefix("https://").removeprefix("http://").rstrip("/")
        self.audience = audience
        self._client = api_client or ApiClient(
            ApiClientOptions(domain=self.domain, audience=self.audience)
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            result = self._client.verify_access_token(access_token=token)
            if inspect.isawaitable(result):
                claims = await result
            else:
                claims = result
        except Exception:
            return None

        if not isinstance(claims, dict):
            return None

        scope_raw = claims.get("scope", "")
        scopes = scope_raw.split() if isinstance(scope_raw, str) else list(scope_raw or [])
        subject = str(claims["sub"]) if claims.get("sub") else None
        client_id = str(claims.get("azp") or subject or "auth0-client")
        exp = claims.get("exp")
        expires_at = int(exp) if exp is not None else None

        return AccessToken(
            token=token,
            client_id=client_id,
            scopes=scopes,
            expires_at=expires_at,
            subject=subject,
            claims=claims,
        )


def build_auth0_settings(
    domain: str,
    public_url: str,
    *,
    required_scopes: list[str] | None = None,
) -> AuthSettings:
    """Create MCP AuthSettings pointing at an Auth0 tenant issuer."""
    clean_domain = domain.removeprefix("https://").removeprefix("http://").rstrip("/")
    return AuthSettings(
        issuer_url=AnyHttpUrl(f"https://{clean_domain}/"),
        resource_server_url=AnyHttpUrl(public_url.rstrip("/")),
        required_scopes=required_scopes or [],
        validate_token_resource=False,
    )


class LocalOAuthProvider(
    OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]
):
    """Built-in OAuth 2.1 + PKCE + RFC 7591 Dynamic Client Registration provider."""

    def __init__(
        self,
        *,
        passphrase: str | None = None,
        token_ttl_seconds: int = 3600,
        store: Any | None = None,
    ) -> None:
        self.passphrase = passphrase
        self.token_ttl_seconds = token_ttl_seconds
        self._store = store
        self._clients: dict[str, OAuthClientInformationFull] = {}
        self._auth_codes: dict[str, AuthorizationCode] = {}
        self._access_tokens: dict[str, AccessToken] = {}
        self._refresh_tokens: dict[str, RefreshToken] = {}

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        if self._store is not None:
            data = self._store.get_oauth_item("client", client_id)
            if data is not None:
                return OAuthClientInformationFull.model_validate(data)
        return self._clients.get(client_id)

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        client_id = client_info.client_id or f"garmin-mcp-{secrets.token_urlsafe(12)}"
        client_info.client_id = client_id
        self._clients[client_id] = client_info
        if self._store is not None:
            self._store.put_oauth_item("client", client_id, client_info.model_dump(mode="json"))

    async def authorize(
        self,
        client: OAuthClientInformationFull,
        params: AuthorizationParams,
    ) -> str:
        code = secrets.token_urlsafe(32)
        expires_at = time.time() + 300
        subject = current_auth_subject.get()
        auth_code = AuthorizationCode(
            code=code,
            scopes=params.scopes or [],
            expires_at=expires_at,
            client_id=client.client_id or "",
            code_challenge=params.code_challenge,
            redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            resource=params.resource,
            subject=subject,
        )
        self._auth_codes[code] = auth_code
        if self._store is not None:
            self._store.put_oauth_item("auth_code", code, auth_code.model_dump(mode="json"))

        query: dict[str, str] = {"code": code}
        if params.state:
            query["state"] = params.state
        sep = "&" if "?" in str(params.redirect_uri) else "?"
        return f"{params.redirect_uri}{sep}{urlencode(query)}"

    async def load_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: str,
    ) -> AuthorizationCode | None:
        code_obj = self._auth_codes.get(authorization_code)
        if code_obj is None and self._store is not None:
            data = self._store.get_oauth_item("auth_code", authorization_code)
            if data is not None:
                code_obj = AuthorizationCode.model_validate(data)
        if code_obj is None:
            return None
        if code_obj.client_id != client.client_id or code_obj.expires_at < time.time():
            self._auth_codes.pop(authorization_code, None)
            if self._store is not None:
                self._store.delete_oauth_item("auth_code", authorization_code)
            return None
        return code_obj

    async def exchange_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: AuthorizationCode,
    ) -> OAuthToken:
        self._auth_codes.pop(authorization_code.code, None)
        if self._store is not None:
            self._store.delete_oauth_item("auth_code", authorization_code.code)
        access_token_str = secrets.token_urlsafe(32)
        refresh_token_str = secrets.token_urlsafe(32)
        expires_at = int(time.time() + self.token_ttl_seconds)

        access_obj = AccessToken(
            token=access_token_str,
            client_id=client.client_id or "",
            scopes=authorization_code.scopes,
            expires_at=expires_at,
            resource=authorization_code.resource,
            subject=authorization_code.subject,
        )
        refresh_obj = RefreshToken(
            token=refresh_token_str,
            client_id=client.client_id or "",
            scopes=authorization_code.scopes,
            expires_at=int(time.time() + 30 * 86400),
            resource=authorization_code.resource,
            subject=authorization_code.subject,
        )
        self._access_tokens[access_token_str] = access_obj
        self._refresh_tokens[refresh_token_str] = refresh_obj
        if self._store is not None:
            self._store.put_oauth_item("access_token", access_token_str, access_obj.model_dump(mode="json"))
            self._store.put_oauth_item("refresh_token", refresh_token_str, refresh_obj.model_dump(mode="json"))
        return OAuthToken(
            access_token=access_token_str,
            token_type="Bearer",
            expires_in=self.token_ttl_seconds,
            scope=" ".join(authorization_code.scopes) if authorization_code.scopes else None,
            refresh_token=refresh_token_str,
        )

    async def load_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: str,
    ) -> RefreshToken | None:
        tok = self._refresh_tokens.get(refresh_token)
        if tok is None and self._store is not None:
            data = self._store.get_oauth_item("refresh_token", refresh_token)
            if data is not None:
                tok = RefreshToken.model_validate(data)
        if tok is None or tok.client_id != client.client_id:
            return None
        if tok.expires_at is not None and tok.expires_at < time.time():
            self._refresh_tokens.pop(refresh_token, None)
            if self._store is not None:
                self._store.delete_oauth_item("refresh_token", refresh_token)
            return None
        return tok

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        self._refresh_tokens.pop(refresh_token.token, None)
        if self._store is not None:
            self._store.delete_oauth_item("refresh_token", refresh_token.token)
        new_access = secrets.token_urlsafe(32)
        new_refresh = secrets.token_urlsafe(32)
        effective_scopes = scopes or refresh_token.scopes
        expires_at = int(time.time() + self.token_ttl_seconds)

        access_obj = AccessToken(
            token=new_access,
            client_id=client.client_id or "",
            scopes=effective_scopes,
            expires_at=expires_at,
            resource=refresh_token.resource,
            subject=refresh_token.subject,
        )
        refresh_obj = RefreshToken(
            token=new_refresh,
            client_id=client.client_id or "",
            scopes=effective_scopes,
            expires_at=int(time.time() + 30 * 86400),
            resource=refresh_token.resource,
            subject=refresh_token.subject,
        )
        self._access_tokens[new_access] = access_obj
        self._refresh_tokens[new_refresh] = refresh_obj
        if self._store is not None:
            self._store.put_oauth_item("access_token", new_access, access_obj.model_dump(mode="json"))
            self._store.put_oauth_item("refresh_token", new_refresh, refresh_obj.model_dump(mode="json"))
        return OAuthToken(
            access_token=new_access,
            token_type="Bearer",
            expires_in=self.token_ttl_seconds,
            scope=" ".join(effective_scopes) if effective_scopes else None,
            refresh_token=new_refresh,
        )

    async def load_access_token(self, token: str) -> AccessToken | None:
        tok = self._access_tokens.get(token)
        if tok is None and self._store is not None:
            data = self._store.get_oauth_item("access_token", token)
            if data is not None:
                tok = AccessToken.model_validate(data)
        if tok is None:
            return None
        if tok.expires_at is not None and tok.expires_at < time.time():
            self._access_tokens.pop(token, None)
            if self._store is not None:
                self._store.delete_oauth_item("access_token", token)
            return None
        return tok

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        if isinstance(token, AccessToken):
            self._access_tokens.pop(token.token, None)
            if self._store is not None:
                self._store.delete_oauth_item("access_token", token.token)
        elif isinstance(token, RefreshToken):
            self._refresh_tokens.pop(token.token, None)
            if self._store is not None:
                self._store.delete_oauth_item("refresh_token", token.token)


def build_local_auth_settings(public_url: str) -> AuthSettings:
    """Create MCP AuthSettings for built-in local OAuth 2.1 + DCR."""
    base = public_url.rstrip("/")
    return AuthSettings(
        issuer_url=AnyHttpUrl(base),
        resource_server_url=AnyHttpUrl(base),
        client_registration_options=ClientRegistrationOptions(
            enabled=True,
            valid_scopes=["garmin:read", "garmin:write"],
            default_scopes=["garmin:read", "garmin:write"],
        ),
        revocation_options=RevocationOptions(enabled=True),
        validate_token_resource=False,
    )
