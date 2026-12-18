"""Console script entrypoints: garmin-mcp, garmin-auth, garmin-coach, garmin-web, garmin-tunnel."""

from __future__ import annotations

import argparse
import getpass
import json
import subprocess
import sys
from typing import Sequence

import uvicorn
from google import genai

from .analytics import analyze_running_history
from .cloud_app import create_cloud_app
from .config import load_settings
from .connector import GarminConnector
from .importer import import_running_history
from .server import create_mcp_server
from .web_app import create_web_app


def main_mcp(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-mcp`."""
    parser = argparse.ArgumentParser(prog="garmin-mcp", description="Run the Garmin Connect MCP server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="MCP transport protocol",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host for HTTP transport")
    parser.add_argument("--port", type=int, default=8000, help="Bind port for HTTP transport")
    parser.add_argument(
        "--auth-mode",
        choices=["none", "local", "auth0"],
        default=None,
        help="Override MCP_AUTH_MODE",
    )
    parser.add_argument("--public-url", default=None, help="Override MCP_PUBLIC_URL")
    parser.add_argument(
        "--allowed-hosts",
        default=None,
        help="Comma-separated list of allowed hosts for DNS rebinding protection",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    allowed_hosts = (
        [h.strip() for h in args.allowed_hosts.split(",") if h.strip()]
        if args.allowed_hosts
        else None
    )
    mcp, transport_security = create_mcp_server(
        settings,
        auth_mode=args.auth_mode,
        public_url=args.public_url,
        allowed_hosts=allowed_hosts,
    )

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        app = mcp.streamable_http_app(
            stateless_http=True,
            transport_security=transport_security,
            host=args.host,
        )
        uvicorn.run(app, host=args.host, port=args.port)
    return 0


def main_auth(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-auth` (interactive Garmin Web/SSO + MFA login)."""
    parser = argparse.ArgumentParser(prog="garmin-auth", description="Authenticate with Garmin Connect")
    parser.add_argument("--email", default=None, help="Garmin Connect email")
    parser.add_argument("--tokenstore", default=None, help="Path to tokenstore directory")
    parser.add_argument(
        "--force-login",
        action="store_true",
        help="Force a fresh Garmin Connect SSO login even if cached tokens exist",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    connector = GarminConnector(settings)
    if args.tokenstore:
        from pathlib import Path

        connector.web_client.tokenstore = Path(args.tokenstore).expanduser().resolve()

    if not args.force_login and connector.web_client.load_cached_session():
        print(json.dumps({"status": "authenticated", "cached": True, "tokenstore": str(connector.web_client.tokens_file)}, indent=2))
        return 0

    email = args.email or settings.garmin_email or input("Garmin Connect email: ").strip()
    password = getpass.getpass("Garmin Connect password: ")

    result = connector.web_client.login_interactive(
        email=email,
        password=password,
        mfa_callback=lambda: input("Enter Garmin MFA code: "),
    )
    print(json.dumps(result, indent=2))
    return 0


def main_coach(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-coach` (history import, analytics, and Gemini CLI coaching)."""
    parser = argparse.ArgumentParser(prog="garmin-coach", description="Garmin running analytics & Gemini coach")
    parser.add_argument("--import-history", action="store_true", help="Import running history to JSON")
    parser.add_argument("--years", type=int, default=4, help="Years of history to import (default: 4)")
    parser.add_argument("--output", default="data/running_history.json", help="Output path for history JSON")
    parser.add_argument("--analyze", action="store_true", help="Print running analytics summary")
    parser.add_argument("--prompt", default=None, help="Ask Gemini Coach a question")
    args = parser.parse_args(argv)

    settings = load_settings()
    connector = GarminConnector(settings)

    if args.import_history:
        history = import_running_history(connector, years=args.years, output_path=args.output)
        print(f"Imported {history['run_count']} runs to {args.output}")
        if args.analyze:
            print(json.dumps(analyze_running_history(history["activities"]), indent=2))
        return 0

    if args.analyze:
        acts = connector.get_activities(start=0, limit=100)
        print(json.dumps(analyze_running_history(acts.get("data") or []), indent=2))
        return 0

    if args.prompt:
        if not settings.gemini_api_key:
            print("Error: GEMINI_API_KEY is not set in environment or .env", file=sys.stderr)
            return 1
        client = genai.Client(api_key=settings.gemini_api_key)
        resp = client.models.generate_content(model=settings.gemini_model, contents=args.prompt)
        print(getattr(resp, "text", str(resp)))
        return 0

    parser.print_help()
    return 0


def main_web(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-web` (local Starlette browser UI)."""
    parser = argparse.ArgumentParser(prog="garmin-web", description="Launch Garmin Coach local web UI")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host")
    parser.add_argument("--port", type=int, default=8080, help="Bind port")
    args = parser.parse_args(argv)

    settings = load_settings()
    app = create_web_app(settings)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def main_tunnel(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-tunnel` (expose local MCP HTTP server via cloudflared)."""
    parser = argparse.ArgumentParser(prog="garmin-tunnel", description="Expose local Garmin MCP server")
    parser.add_argument("--port", type=int, default=8000, help="Local port to tunnel")
    parser.add_argument("--provider", choices=["cloudflared"], default="cloudflared")
    parser.add_argument(
        "--auth-mode",
        choices=["none", "local", "auth0"],
        default=None,
        help="Auth mode hint when running alongside garmin-mcp",
    )
    args = parser.parse_args(argv)

    cmd = ["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{args.port}"]
    print(f"Starting tunnel: {' '.join(cmd)}")
    if args.auth_mode:
        print(f"Configured auth mode: {args.auth_mode}")
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


def main_cloud(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for `garmin-cloud` (combined Web UI + `/mcp` server for Render/Docker)."""
    import os

    parser = argparse.ArgumentParser(prog="garmin-cloud", description="Run combined Garmin Web + MCP server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")), help="Bind port")
    parser.add_argument("--auth-mode", choices=["none", "local", "auth0"], default=None)
    parser.add_argument("--public-url", default=None)
    args = parser.parse_args(argv)

    settings = load_settings()
    app = create_cloud_app(
        settings,
        auth_mode=args.auth_mode,
        public_url=args.public_url,
    )
    uvicorn.run(app, host=args.host, port=args.port)
    return 0
