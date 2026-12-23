"""Auth0 Universal Login integration for Starlette using `auth0-server-python`."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from types import SimpleNamespace
from typing import Any, Mapping
from urllib.parse import urlsplit, urlunsplit

from auth0_server_python.auth_server.server_client import ServerClient
from auth0_server_python.auth_types import (
    LogoutOptions,
    StartInteractiveLoginOptions,
    StateData,
    TransactionData,
)
from auth0_server_python.store import StateStore, TransactionStore
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

MAX_COOKIE_CHUNK = 3500
TRANSACTION_COOKIE_MAX_AGE = 600
SESSION_COOKIE_MAX_AGE = 7 * 86400
_SAFE_USER_FIELDS = ("sub", "name", "nickname", "email", "picture", "email_verified")
_SAFE_CONNECTION_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")


@dataclass
class CookieMutationBuffer:
    """Collects cookie writes/deletions during an Auth0 SDK call to apply onto a Response."""

    writes: dict[str, tuple[str, int]] = field(default_factory=dict)
    deletes: set[str] = field(default_factory=set)

    def set(self, name: str, value: str, *, max_age: int) -> None:
        self.deletes.discard(name)
        self.writes[name] = (value, max_age)

    def delete(self, name: str) -> None:
        self.writes.pop(name, None)
        self.deletes.add(name)

    def apply(self, response: Response, *, is_https: bool) -> Response:
        for name in self.deletes:
            response.delete_cookie(
                name,
                path="/",
                httponly=True,
                samesite="lax",
                secure=is_https,
            )
        for name, (value, max_age) in self.writes.items():
            response.set_cookie(
                name,
                value,
                max_age=max_age,
                path="/",
                httponly=True,
                samesite="lax",
                secure=is_https,
            )
        return response


def _read_cookie_blob(cookies: Mapping[str, str], identifier: str) -> str | None:
    """Reassemble a single or chunked cookie value."""
    direct = cookies.get(identifier)
    if direct is not None:
        return direct

    chunks: list[tuple[int, str]] = []
    prefix = f"{identifier}."
    for key, val in cookies.items():
        if key.startswith(prefix):
            suffix = key[len(prefix) :]
            if suffix.isdigit():
                chunks.append((int(suffix), val))

    if not chunks:
        return None
    chunks.sort(key=lambda pair: pair[0])
    # Require contiguous chunks starting at 0
    for expected_idx, (actual_idx, _) in enumerate(chunks):
        if actual_idx != expected_idx:
            return None
    return "".join(val for _, val in chunks)


def _write_cookie_blob(
    buffer: CookieMutationBuffer,
    existing_cookies: Mapping[str, str],
    identifier: str,
    encrypted: str,
    *,
    max_age: int,
) -> None:
    """Write an encrypted value into one cookie or contiguous chunks under MAX_COOKIE_CHUNK."""
    prefix = f"{identifier}."
    stale_indices = {
        int(k[len(prefix) :]) for k in existing_cookies if k.startswith(prefix) and k[len(prefix) :].isdigit()
    }

    if len(encrypted) <= MAX_COOKIE_CHUNK:
        buffer.set(identifier, encrypted, max_age=max_age)
        for idx in stale_indices:
            buffer.delete(f"{identifier}.{idx}")
        return

    buffer.delete(identifier)
    parts = [encrypted[i : i + MAX_COOKIE_CHUNK] for i in range(0, len(encrypted), MAX_COOKIE_CHUNK)]
    for idx, part in enumerate(parts):
        buffer.set(f"{identifier}.{idx}", part, max_age=max_age)
        stale_indices.discard(idx)
    for idx in stale_indices:
        buffer.delete(f"{identifier}.{idx}")


def _delete_cookie_blob(
    buffer: CookieMutationBuffer,
    existing_cookies: Mapping[str, str],
    identifier: str,
) -> None:
    """Delete a base cookie and any numbered chunk cookies."""
    buffer.delete(identifier)
    prefix = f"{identifier}."
    chunk_indices = set(range(10))
    for key in existing_cookies:
        if key.startswith(prefix):
            suffix = key[len(prefix) :]
            if suffix.isdigit():
                chunk_indices.add(int(suffix))
    for idx in chunk_indices:
        if idx < 10 or f"{identifier}.{idx}" in existing_cookies:
            buffer.delete(f"{identifier}.{idx}")


def _serialize_state(state: Any) -> dict[str, Any]:
    if hasattr(state, "model_dump"):
        return state.model_dump(mode="json")
    if hasattr(state, "dict"):
        return state.dict()
    return state


def _extract_cookies(options: dict[str, Any] | None) -> Mapping[str, str]:
    if not options:
        return {}
    request = options.get("request")
    if request is not None and hasattr(request, "cookies"):
        return request.cookies
    return {}


class StarletteCookieStateStore(StateStore):
    """Stateless JWE-encrypted cookie-backed StateStore for Starlette."""

    def __init__(self, secret: str) -> None:
        super().__init__({"secret": secret})

    async def set(
        self,
        identifier: str,
        state: Any,
        remove_if_expires: bool = False,
        options: dict[str, Any] | None = None,
    ) -> None:
        del remove_if_expires
        if not options or "cookie_buffer" not in options:
            raise RuntimeError("StarletteCookieStateStore.set requires store_options['cookie_buffer']")
        encrypted = self.encrypt(identifier, _serialize_state(state))
        _write_cookie_blob(
            options["cookie_buffer"],
            _extract_cookies(options),
            identifier,
            encrypted,
            max_age=SESSION_COOKIE_MAX_AGE,
        )

    async def get(
        self,
        identifier: str,
        options: dict[str, Any] | None = None,
    ) -> StateData | None:
        raw = _read_cookie_blob(_extract_cookies(options), identifier)
        if not raw:
            return None
        try:
            decrypted = self.decrypt(identifier, raw)
        except Exception:
            return None
        if isinstance(decrypted, dict):
            try:
                return StateData(**decrypted)
            except Exception:
                return None
        return decrypted

    async def delete(
        self,
        identifier: str,
        options: dict[str, Any] | None = None,
    ) -> None:
        if not options or "cookie_buffer" not in options:
            return
        _delete_cookie_blob(options["cookie_buffer"], _extract_cookies(options), identifier)

    async def delete_by_logout_token(
        self,
        claims: dict[str, Any],
        options: dict[str, Any] | None = None,
    ) -> None:
        # Stateless cookie store cannot query sessions server-side.
        del claims, options


class StarletteCookieTransactionStore(TransactionStore):
    """Stateless JWE-encrypted cookie-backed TransactionStore for Starlette."""

    def __init__(self, secret: str) -> None:
        super().__init__({"secret": secret})

    async def set(
        self,
        identifier: str,
        state: Any,
        remove_if_expires: bool = False,
        options: dict[str, Any] | None = None,
    ) -> None:
        del remove_if_expires
        if not options or "cookie_buffer" not in options:
            raise RuntimeError("StarletteCookieTransactionStore.set requires store_options['cookie_buffer']")
        encrypted = self.encrypt(identifier, _serialize_state(state))
        _write_cookie_blob(
            options["cookie_buffer"],
            _extract_cookies(options),
            identifier,
            encrypted,
            max_age=TRANSACTION_COOKIE_MAX_AGE,
        )

    async def get(
        self,
        identifier: str,
        options: dict[str, Any] | None = None,
    ) -> TransactionData | None:
        raw = _read_cookie_blob(_extract_cookies(options), identifier)
        if not raw:
            return None
        try:
            decrypted = self.decrypt(identifier, raw)
        except Exception:
            return None
        if isinstance(decrypted, dict):
            try:
                return TransactionData(**decrypted)
            except Exception:
                return None
        return decrypted

    async def delete(
        self,
        identifier: str,
        options: dict[str, Any] | None = None,
    ) -> None:
        if not options or "cookie_buffer" not in options:
            return
        _delete_cookie_blob(options["cookie_buffer"], _extract_cookies(options), identifier)


def _is_https(request: Request) -> bool:
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return request.url.scheme == "https" or forwarded_proto == "https"


def _safe_return_to(raw: str | None) -> str:
    if not raw or not isinstance(raw, str):
        return "/"
    candidate = raw.strip()
    if candidate.startswith("/") and not candidate.startswith("//"):
        return candidate
    return "/"


def _sanitize_user(user: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(user, Mapping) or not user.get("sub"):
        return None
    return {k: user[k] for k in _SAFE_USER_FIELDS if k in user}


class Auth0WebAuth:
    """Facade wrapping `auth0-server-python` `ServerClient` for Starlette routes."""

    def __init__(
        self,
        *,
        domain: str,
        client_id: str,
        client_secret: str,
        secret: str,
        redirect_uri: str | None = None,
        public_url: str | None = None,
        client: ServerClient | None = None,
    ) -> None:
        self.domain = domain.removeprefix("https://").removeprefix("http://").rstrip("/")
        self.public_url = public_url.rstrip("/") if public_url else None
        self.redirect_uri = redirect_uri or (f"{self.public_url}/callback" if self.public_url else None)
        self.client = client or ServerClient(
            domain=self.domain,
            client_id=client_id,
            client_secret=client_secret,
            secret=secret,
            redirect_uri=self.redirect_uri,
            state_store=StarletteCookieStateStore(secret=secret),
            transaction_store=StarletteCookieTransactionStore(secret=secret),
            authorization_params={"scope": "openid profile email"},
        )

    def _callback_url(self, request: Request) -> str:
        raw = str(request.url)
        if _is_https(request) and request.url.scheme != "https":
            parts = urlsplit(raw)
            return urlunsplit(("https", parts.netloc, parts.path, parts.query, parts.fragment))
        return raw

    def _default_logout_return_to(self, request: Request) -> str:
        if self.public_url:
            return self.public_url
        scheme = "https" if _is_https(request) else request.url.scheme
        return f"{scheme}://{request.url.netloc}"

    async def start_login(
        self,
        request: Request,
        *,
        screen_hint: str | None = None,
        return_to: str | None = None,
        connection: str | None = None,
    ) -> RedirectResponse:
        buffer = CookieMutationBuffer()
        auth_params: dict[str, Any] = {}
        if screen_hint in ("signup", "login"):
            auth_params["screen_hint"] = screen_hint
        if isinstance(connection, str) and _SAFE_CONNECTION_RE.match(connection.strip()):
            auth_params["connection"] = connection.strip()
        if not self.redirect_uri:
            scheme = "https" if _is_https(request) else request.url.scheme
            auth_params["redirect_uri"] = f"{scheme}://{request.url.netloc}/callback"

        options = StartInteractiveLoginOptions(
            authorization_params=auth_params or None,
            app_state={"return_to": _safe_return_to(return_to)},
        )
        url = await self.client.start_interactive_login(
            options=options,
            store_options={"request": request, "cookie_buffer": buffer},
        )
        response = RedirectResponse(url=url, status_code=302)
        buffer.apply(response, is_https=_is_https(request))
        return response

    async def complete_login_with_user(
        self,
        request: Request,
    ) -> tuple[RedirectResponse, dict[str, Any] | None]:
        buffer = CookieMutationBuffer()
        result = await self.client.complete_interactive_login(
            self._callback_url(request),
            store_options={"request": request, "cookie_buffer": buffer},
        )
        app_state = result.get("app_state") if isinstance(result, Mapping) else None
        raw_return = app_state.get("return_to") if isinstance(app_state, Mapping) else None
        response = RedirectResponse(url=_safe_return_to(raw_return), status_code=302)
        buffer.apply(response, is_https=_is_https(request))

        post_login_cookies = dict(request.cookies)
        for name in buffer.deletes:
            post_login_cookies.pop(name, None)
        for name, (value, _max_age) in buffer.writes.items():
            post_login_cookies[name] = value

        user: dict[str, Any] | None = None
        try:
            raw_user = await self.client.get_user(
                store_options={"request": SimpleNamespace(cookies=post_login_cookies)}
            )
            user = _sanitize_user(raw_user)
        except Exception:
            user = None
        return response, user

    async def complete_login(self, request: Request) -> RedirectResponse:
        response, _user = await self.complete_login_with_user(request)
        return response

    async def get_user(self, request: Request) -> dict[str, Any] | None:
        try:
            user = await self.client.get_user(store_options={"request": request})
        except Exception:
            return None
        return _sanitize_user(user)

    async def logout(self, request: Request) -> RedirectResponse:
        buffer = CookieMutationBuffer()
        url = await self.client.logout(
            options=LogoutOptions(return_to=self._default_logout_return_to(request)),
            store_options={"request": request, "cookie_buffer": buffer},
        )
        response = RedirectResponse(url=url, status_code=302)
        buffer.apply(response, is_https=_is_https(request))
        return response
