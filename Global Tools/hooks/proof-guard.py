#!/usr/bin/env python3
"""0-token Antigravity PreToolUse hook: Proof-Receipt Gate for `git push`.

Pure Python 3 stdlib only. Strictly emits Antigravity PreToolUseHookResult
protojson (`{}` to allow, or `{"decision": "deny", "reason": "..."}` to block).
Blocks `git push` unless `<repo_root>/.proof-receipt.json` exists, has
`status == "PASS"`, is within MAX_AGE_SECONDS, and matches the current repo
content hash (or `git_head` if `content_hash` is absent).
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TARGET_TOOL = "run_command"
RECEIPT_FILENAME = ".proof-receipt.json"
DEFAULT_MAX_AGE_SECONDS = 1800  # 30 minutes

IGNORED_HASH_PATHS = {
    ".proof-receipt.json",
}
IGNORED_HASH_PREFIXES = (
    "Orren/toolbox/.smoke/",
    ".smoke/",
)
IGNORED_WALK_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "data",
    ".smoke",
}

GIT_FLAGS_WITH_VALUE = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--exec-path",
    "--super-prefix",
    "--config-env",
}


def _strip_quotes(token: str) -> str:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in {"'", '"'}:
        return token[1:-1]
    return token


def _split_command_segments(cmd: str) -> list[str]:
    """Split shell command into segments on unquoted ; && || | and newlines."""
    segments: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote is not None:
            buf.append(ch)
            if ch == quote and (i == 0 or cmd[i - 1] != "`"):
                quote = None
            i += 1
            continue
        if ch in {"'", '"'}:
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch in {";", "\n", "\r"}:
            seg = "".join(buf).strip()
            if seg:
                segments.append(seg)
            buf = []
            i += 1
            continue
        if ch in {"&", "|"}:
            if i + 1 < n and cmd[i + 1] == ch:
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 2
                continue
            if ch == "|":
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 1
                continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        segments.append(tail)
    return segments


def _tokenize(segment: str) -> list[str]:
    try:
        tokens = shlex.split(segment, posix=False)
    except ValueError:
        tokens = segment.split()
    return [_strip_quotes(t) for t in tokens if t]


def _extract_git_push_dir(cmd: str, default_cwd: Path) -> Path | None:
    """Return target repo directory if `cmd` runs a real `git push`, else None."""
    current_dir = default_cwd
    for segment in _split_command_segments(cmd):
        tokens = _tokenize(segment)
        if not tokens:
            continue

        cmd_head = Path(tokens[0]).name.lower()
        if cmd_head in {"cd", "set-location", "sl", "pushd"} and len(tokens) >= 2:
            target = tokens[1]
            if not target.startswith("-"):
                candidate = Path(target)
                current_dir = candidate if candidate.is_absolute() else (current_dir / candidate)
            continue

        # Skip leading env var assignments like FOO=bar
        idx = 0
        while idx < len(tokens) and "=" in tokens[idx] and not tokens[idx].startswith("-"):
            idx += 1
        if idx >= len(tokens):
            continue

        exe_name = Path(tokens[idx]).name.lower()
        if exe_name not in {"git", "git.exe"}:
            continue

        # Parse git global flags before subcommand
        j = idx + 1
        git_dir_override: Path | None = None
        subcommand: str | None = None
        sub_args: list[str] = []
        while j < len(tokens):
            tok = tokens[j]
            if tok == "-C" and j + 1 < len(tokens):
                c_path = Path(tokens[j + 1])
                git_dir_override = c_path if c_path.is_absolute() else (current_dir / c_path)
                j += 2
                continue
            if tok.startswith("-C") and len(tok) > 2:
                c_path = Path(tok[2:])
                git_dir_override = c_path if c_path.is_absolute() else (current_dir / c_path)
                j += 1
                continue
            if tok in GIT_FLAGS_WITH_VALUE:
                j += 2
                continue
            if any(tok.startswith(f"{flag}=") for flag in GIT_FLAGS_WITH_VALUE):
                j += 1
                continue
            if tok.startswith("-"):
                j += 1
                continue
            subcommand = tok.lower()
            sub_args = tokens[j + 1 :]
            break

        if subcommand == "push":
            lowered = {a.lower() for a in sub_args}
            if lowered & {"--dry-run", "-n", "--help", "-h"}:
                continue
            return (git_dir_override or current_dir).resolve()

    return None


def _find_repo_root(start_dir: Path) -> Path | None:
    cur = start_dir.resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def _is_ignored_relpath(rel_posix: str) -> bool:
    if rel_posix in IGNORED_HASH_PATHS:
        return True
    return any(rel_posix.startswith(prefix) for prefix in IGNORED_HASH_PREFIXES)


def compute_repo_content_hash(repo_root: Path) -> str:
    """Compute a deterministic SHA-256 fingerprint of tracked + non-ignored repo files."""
    rel_paths: list[str] = []
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            raw_items = [p.decode("utf-8", errors="replace") for p in proc.stdout.split(b"\x00") if p]
            rel_paths = sorted({p.replace("\\", "/") for p in raw_items if not _is_ignored_relpath(p.replace("\\", "/"))})
    except Exception:
        rel_paths = []

    if not rel_paths:
        for root, dirs, files in os.walk(repo_root):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_WALK_DIRS)
            for fname in sorted(files):
                fpath = Path(root) / fname
                rel = fpath.relative_to(repo_root).as_posix()
                if not _is_ignored_relpath(rel):
                    rel_paths.append(rel)
        rel_paths.sort()

    h = hashlib.sha256()
    for rel in rel_paths:
        fpath = repo_root / rel
        if not fpath.is_file():
            continue
        try:
            data = fpath.read_bytes()
        except OSError:
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(str(len(data)).encode("ascii"))
        h.update(b"\x00")
        h.update(data)
    return h.hexdigest()


def _current_git_head(repo_root: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip() or None
    except Exception:
        pass
    return None


def _parse_receipt_epoch(receipt: dict[str, Any]) -> float | None:
    epoch = receipt.get("epoch")
    if isinstance(epoch, (int, float)):
        return float(epoch)
    ts = receipt.get("timestamp")
    if isinstance(ts, str) and ts.strip():
        try:
            dt = datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except ValueError:
            return None
    return None


def validate_receipt(
    repo_root: Path,
    *,
    now: float | None = None,
    max_age_seconds: int | None = None,
) -> tuple[bool, str]:
    """Validate `<repo_root>/.proof-receipt.json`. Returns (ok, reason)."""
    receipt_path = repo_root / RECEIPT_FILENAME
    if not receipt_path.is_file():
        return (
            False,
            f"Proof Guard blocked git push: missing {RECEIPT_FILENAME} at {repo_root}. "
            "Run your verification suite (e.g. Orren/toolbox/verify-all.ps1) first.",
        )

    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return (False, f"Proof Guard blocked git push: invalid {RECEIPT_FILENAME} ({exc}). Re-run verification.")

    if not isinstance(receipt, dict):
        return (False, f"Proof Guard blocked git push: {RECEIPT_FILENAME} must be a JSON object.")

    status = str(receipt.get("status") or "").strip().upper()
    if status != "PASS":
        return (
            False,
            f"Proof Guard blocked git push: {RECEIPT_FILENAME} status is {status or 'MISSING'!r} (expected 'PASS').",
        )

    current_time = time.time() if now is None else float(now)
    max_age = max_age_seconds
    if max_age is None:
        try:
            max_age = int(os.environ.get("PROOF_MAX_AGE_SECONDS", DEFAULT_MAX_AGE_SECONDS))
        except ValueError:
            max_age = DEFAULT_MAX_AGE_SECONDS

    receipt_epoch = _parse_receipt_epoch(receipt)
    if receipt_epoch is None:
        return (
            False,
            f"Proof Guard blocked git push: {RECEIPT_FILENAME} missing valid epoch/timestamp. Re-run verification.",
        )

    age = current_time - receipt_epoch
    if age > max_age:
        mins = max(1, round(age / 60))
        return (
            False,
            f"Proof Guard blocked git push: {RECEIPT_FILENAME} is stale ({mins}m old, max {max_age // 60}m). "
            "Re-run verification before pushing.",
        )

    expected_hash = receipt.get("content_hash")
    if isinstance(expected_hash, str) and expected_hash.strip():
        actual_hash = compute_repo_content_hash(repo_root)
        if actual_hash != expected_hash.strip():
            return (
                False,
                f"Proof Guard blocked git push: repository files changed since {RECEIPT_FILENAME} was generated. "
                "Re-run verification before pushing.",
            )
    else:
        expected_head = receipt.get("git_head")
        actual_head = _current_git_head(repo_root)
        if isinstance(expected_head, str) and expected_head.strip() and actual_head:
            if actual_head != expected_head.strip():
                return (
                    False,
                    f"Proof Guard blocked git push: HEAD ({actual_head[:7]}) != receipt git_head "
                    f"({expected_head.strip()[:7]}). Re-run verification before pushing.",
                )

    return (True, "ok")


def evaluate_payload(
    payload: dict[str, Any],
    *,
    cwd: Path | None = None,
    now: float | None = None,
    max_age_seconds: int | None = None,
) -> dict[str, Any]:
    """Evaluate a PreToolUse payload and return a strict hook result dict."""
    if not isinstance(payload, dict):
        return {}

    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {}

    tool_name = str(tool_call.get("name") or "").strip().lower()
    if tool_name != TARGET_TOOL:
        return {}

    args = tool_call.get("args")
    if not isinstance(args, dict):
        return {}

    cmd = str(args.get("CommandLine") or "")
    if not cmd.strip():
        return {}

    base_dir = cwd or Path(str(payload.get("workspacePath") or payload.get("cwd") or os.getcwd()))
    push_dir = _extract_git_push_dir(cmd, base_dir)
    if push_dir is None:
        return {}

    repo_root = _find_repo_root(push_dir)
    if repo_root is None:
        return {}

    ok, reason = validate_receipt(repo_root, now=now, max_age_seconds=max_age_seconds)
    if ok:
        return {}
    return {"decision": "deny", "reason": reason}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) >= 2 and args[0] == "--compute-hash":
        repo_root = Path(args[1]).resolve()
        sys.stdout.write(compute_repo_content_hash(repo_root))
        return 0

    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        result = evaluate_payload(payload)
        sys.stdout.write(json.dumps(result))
    except Exception:
        # Fail open so a hook bug never locks the user out of their IDE.
        sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
