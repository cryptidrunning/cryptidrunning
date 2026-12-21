"""Combined cloud ASGI app mounting the multi-user web dashboard at `/` and MCP at `/mcp`."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse

from .auth0_web import Auth0WebAuth
from .config import Settings
from .connector import GarminConnector
from .oauth import current_auth_subject
from .server import create_mcp_server
from .user_store import EncryptedUserStore
from .web_app import create_web_app


def create_cloud_app(
    settings: Settings,
    *,
    connector: GarminConnector | None = None,
    user_store: EncryptedUserStore | None = None,
    auth0_web: Auth0WebAuth | None = None,
    auth_mode: str | None = None,
    public_url: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> Starlette:
    """Create a unified Starlette app serving both the Web UI and Streamable HTTP MCP server.

    - Web UI & REST API: `/`, `/login`, `/callback`, `/logout`, `/profile`, `/api/*`
    - MCP Streamable HTTP + OAuth 2.1 metadata: mounted from `MCPServer.streamable_http_app`
    - When Auth0 web login is configured, `/authorize` requires an Auth0 session and binds
      issued MCP OAuth tokens to the signed-in user's Auth0 `sub`.
    """
    store = user_store or EncryptedUserStore(
        database_url=settings.database_url,
        encryption_key=settings.encryption_key,
    )
    conn = connector or GarminConnector(settings)
    auth0_web_client = auth0_web
    if auth0_web_client is None and settings.auth0_web_login_enabled:
        assert (
            settings.auth0_domain
            and settings.auth0_client_id
            and settings.auth0_client_secret
            and settings.auth0_secret
        )
        auth0_web_client = Auth0WebAuth(
            domain=settings.auth0_domain,
            client_id=settings.auth0_client_id,
            client_secret=settings.auth0_client_secret,
            secret=settings.auth0_secret,
            redirect_uri=settings.auth0_redirect_uri,
            public_url=public_url or settings.mcp_public_url,
        )

    mcp, transport_security = create_mcp_server(
        settings,
        connector=connector,
        user_store=store,
        auth_mode=auth_mode,
        public_url=public_url,
        allowed_hosts=allowed_hosts,
    )
    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        transport_security=transport_security,
        host="0.0.0.0",
    )
    web_app = create_web_app(
        settings,
        connector=conn,
        user_store=store,
        auth0_web=auth0_web_client,
    )

    combined_routes: list[Any] = list(web_app.routes) + list(mcp_app.routes)
    combined_middleware: list[Any] = list(web_app.user_middleware) + list(mcp_app.user_middleware)

    if auth0_web_client is not None:

        class McpAuthorizeAuth0Middleware(BaseHTTPMiddleware):
            async def dispatch(self, request: Request, call_next: Any) -> Any:
                if request.url.path == "/authorize" and request.method.upper() == "GET":
                    user = await auth0_web_client.get_user(request)
                    if user is None or not user.get("sub"):
                        return_to = request.url.path
                        if request.url.query:
                            return_to = f"{return_to}?{request.url.query}"
                        return RedirectResponse(
                            url=f"/login?return_to={quote(return_to, safe='')}",
                            status_code=302,
                        )
                    token = current_auth_subject.set(str(user["sub"]))
                    try:
                        return await call_next(request)
                    finally:
                        current_auth_subject.reset(token)
                return await call_next(request)

        combined_middleware.insert(0, Middleware(McpAuthorizeAuth0Middleware))

    return Starlette(
        routes=combined_routes,
        middleware=combined_middleware,
        lifespan=mcp_app.router.lifespan_context,
    )
