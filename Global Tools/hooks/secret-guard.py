#!/usr/bin/env python3
"""0-token Antigravity PreToolUse hook: Secret-Leak Blocker.

Pure Python 3 stdlib only. Strictly emits Antigravity PreToolUseHookResult
protojson (`{}` to allow, or `{"decision": "deny", "reason": "..."}` to block).
Fails open on any unexpected error so a hook bug never blocks the IDE.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

TARGET_TOOLS = {"edit_file", "write_file", "run_command"}

PLACEHOLDER_WORDS = (
    "fake",
    "dummy",
    "test",
    "example",
    "placeholder",
    "your_",
    "changeme",
    "redacted",
    "sample",
    "mock",
    "xxxx",
    "replace_me",
    "insert_",
)

EXACT_PLACEHOLDERS = {"password", "secret", "token", "apikey", "password123", "password1234"}

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Google/Gemini API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("API secret key", re.compile(r"\bsk-(?:proj-|ant-api\d+-|live-|test-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("PEM private key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
)

DB_URL_RE = re.compile(r"\bpostgres(?:ql)?://[^/\s:@]+:([^/\s@]{8,})@", re.IGNORECASE)

ASSIGNMENT_RE = re.compile(
    r"\b([A-Z0-9_]*(?:API_KEY|CLIENT_SECRET|SECRET_KEY|ENCRYPTION_KEY|PRIVATE_KEY|"
    r"AUTH_TOKEN|ACCESS_TOKEN|PASSWORD))\s*[:=]\s*([\"']?)([A-Za-z0-9+/=._-]{16,})\2",
    re.IGNORECASE,
)
CODE_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*$")


def _is_local_env_file(path_str: str) -> bool:
    """Return True for local .env files (excluding .example/.sample/.template)."""
    if not path_str:
        return False
    name = Path(path_str).name.lower()
    if name.endswith((".example", ".sample", ".template")):
        return False
    return name == ".env" or name.startswith(".env.")


def _is_placeholder(value: str) -> bool:
    """Return True if a candidate secret value looks like a placeholder or env ref."""
    if not value:
        return True
    stripped = value.strip()
    if stripped.startswith(("${", "<", "$")):
        return True
    low = stripped.lower()
    if low in EXACT_PLACEHOLDERS:
        return True
    if any(word in low for word in PLACEHOLDER_WORDS):
        return True
    # Single repeated character (e.g., "AAAAAAAAAAAAAAAA" or "****************")
    if len(set(stripped)) <= 2:
        return True
    return False


def _redacted_prefix(value: str) -> str:
    """Return a safe 4-character redacted preview of a matched secret."""
    if len(value) <= 4:
        return "****"
    return f"{value[:4]}..."


def _scan_text(text: str) -> tuple[str, str] | None:
    """Scan text for potential secrets. Returns (kind, redacted_prefix) or None."""
    if not text:
        return None

    for kind, pattern in SECRET_PATTERNS:
        match = pattern.search(text)
        if match:
            secret = match.group(0)
            if kind == "PEM private key":
                return (kind, "----...")
            if not _is_placeholder(secret):
                return (kind, _redacted_prefix(secret))

    for match in DB_URL_RE.finditer(text):
        password = match.group(1)
        if not _is_placeholder(password):
            return ("database URL with embedded password", _redacted_prefix(password))

    for match in ASSIGNMENT_RE.finditer(text):
        var_name = match.group(1)
        quote = match.group(2)
        value = match.group(3)
        if not quote and not value.startswith("eyJ") and CODE_IDENT_RE.match(value):
            continue
        if not _is_placeholder(value):
            return (f"hardcoded {var_name}", _redacted_prefix(value))

    return None


def _collect_texts(tool_name: str, args: dict[str, Any]) -> list[str]:
    """Extract scannable string fields from supported tool call arguments."""
    if tool_name == "write_file":
        path_str = str(args.get("Path") or "")
        if _is_local_env_file(path_str):
            return []
        content = args.get("Content")
        return [str(content)] if content is not None else []

    if tool_name == "edit_file":
        path_str = str(args.get("Path") or "")
        if _is_local_env_file(path_str):
            return []
        texts: list[str] = []
        if args.get("Replacement") is not None:
            texts.append(str(args["Replacement"]))
        edits = args.get("Edits")
        if isinstance(edits, list):
            for item in edits:
                if isinstance(item, dict) and item.get("Replacement") is not None:
                    texts.append(str(item["Replacement"]))
        return texts

    if tool_name == "run_command":
        cmd = args.get("CommandLine")
        return [str(cmd)] if cmd is not None else []

    return []


def evaluate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a PreToolUse payload and return a strict hook result dict."""
    if not isinstance(payload, dict):
        return {}

    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {}

    tool_name = str(tool_call.get("name") or "").strip().lower()
    if tool_name not in TARGET_TOOLS:
        return {}

    args = tool_call.get("args")
    if not isinstance(args, dict):
        return {}

    for text in _collect_texts(tool_name, args):
        finding = _scan_text(text)
        if finding is not None:
            kind, preview = finding
            return {
                "decision": "deny",
                "reason": (
                    f"Secret Guard blocked {tool_name}: detected potential {kind} "
                    f"({preview}). Move secrets to .env or environment variables instead."
                ),
            }

    return {}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        result = evaluate_payload(payload)
        sys.stdout.write(json.dumps(result))
    except Exception:
        # Fail open so a hook issue never locks the user out of their IDE.
        sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
