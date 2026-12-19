"""Combined cloud ASGI app mounting the multi-user web dashboard at `/` and MCP at `/mcp`."""

from __future__ import annotations

from typing import Any

from starlette.applications import Starlette
from starlette.routing import Mount

from .config import Settings
from .connector import GarminConnector
from .server import create_mcp_server
from .user_store import EncryptedUserStore
from .web_app import create_web_app


def create_cloud_app(
    settings: Settings,
    *,
    connector: GarminConnector | None = None,
    user_store: EncryptedUserStore | None = None,
    auth_mode: str | None = None,
    public_url: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> Starlette:
    """Create a unified Starlette app serving both the Web UI and Streamable HTTP MCP server.

    - Web UI & REST API: `/`, `/api/*`
    - MCP Streamable HTTP + OAuth metadata: mounted from `MCPServer.streamable_http_app`
    """
    store = user_store or EncryptedUserStore(
        database_url=settings.database_url,
        encryption_key=settings.encryption_key,
    )
    conn = connector or GarminConnector(settings)
    mcp, transport_security = create_mcp_server(
        settings,
        connector=conn,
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
    web_app = create_web_app(settings, connector=conn, user_store=store)

    # Combine routes: web UI routes first, then MCP/OAuth routes, preserving both middlewares
    combined_routes: list[Any] = list(web_app.routes) + list(mcp_app.routes)
    combined_middleware = list(web_app.user_middleware) + list(mcp_app.user_middleware)
    return Starlette(
        routes=combined_routes,
        middleware=combined_middleware,
        lifespan=mcp_app.router.lifespan_context,
    )
