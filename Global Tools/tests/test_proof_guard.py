"""Unit tests for Global Tools/hooks/proof-guard.py (0-token PreToolUse git push gate)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import time
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "hooks" / "proof-guard.py"
SPEC = importlib.util.spec_from_file_location("proof_guard", MODULE_PATH)
assert SPEC and SPEC.loader
pg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pg)


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test User"], check=True, capture_output=True)
    (repo / "app.py").write_text("print('ok')\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "app.py"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    return repo


def _call(cmd: str, *, cwd: Path, now: float | None = None) -> dict:
    return pg.evaluate_payload(
        {"toolCall": {"id": "t1", "name": "run_command", "args": {"CommandLine": cmd}}},
        cwd=cwd,
        now=now,
    )


def _write_receipt(repo: Path, **overrides) -> None:
    now = time.time()
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    data = {
        "schema_version": 1,
        "status": "PASS",
        "epoch": now,
        "timestamp": "2026-12-23T18:00:00Z",
        "git_head": head,
        "content_hash": pg.compute_repo_content_hash(repo),
    }
    data.update(overrides)
    (repo / ".proof-receipt.json").write_text(json.dumps(data), encoding="utf-8")


def test_allows_non_push_and_dry_run(tmp_path: Path):
    repo = _init_repo(tmp_path)
    for cmd in [
        "git status",
        'git commit -m "never git push blindly"',
        'echo "git push origin main"',
        "git push --dry-run origin main",
    ]:
        assert _call(cmd, cwd=repo) == {}, cmd

    # Other tools are ignored
    assert (
        pg.evaluate_payload(
            {"toolCall": {"id": "t2", "name": "write_file", "args": {"Path": "a.py", "Content": "git push"}}},
            cwd=repo,
        )
        == {}
    )


def test_blocks_git_push_when_receipt_missing_or_failed(tmp_path: Path):
    repo = _init_repo(tmp_path)
    res_missing = _call("git push origin main", cwd=repo)
    assert res_missing.get("decision") == "deny"
    assert "missing .proof-receipt.json" in res_missing.get("reason", "")

    _write_receipt(repo, status="FAIL")
    res_fail = _call("git add .; git push", cwd=repo)
    assert res_fail.get("decision") == "deny"
    assert "FAIL" in res_fail.get("reason", "")


def test_blocks_stale_receipt(tmp_path: Path):
    repo = _init_repo(tmp_path)
    now = time.time()
    _write_receipt(repo, epoch=now - 3600)
    res = _call("git push", cwd=repo, now=now)
    assert res.get("decision") == "deny"
    assert "stale" in res.get("reason", "")


def test_blocks_when_files_change_after_receipt(tmp_path: Path):
    repo = _init_repo(tmp_path)
    _write_receipt(repo)
    (repo / "app.py").write_text("print('edited after proof')\n", encoding="utf-8")
    res = _call("git push origin main", cwd=repo)
    assert res.get("decision") == "deny"
    assert "changed" in res.get("reason", "")


def test_allows_push_with_fresh_matching_receipt_and_after_commit(tmp_path: Path):
    repo = _init_repo(tmp_path)
    # Workflow: edit -> verify-all writes receipt -> git add & commit -> git push
    (repo / "app.py").write_text("print('verified edit')\n", encoding="utf-8")
    _write_receipt(repo)
    subprocess.run(["git", "-C", str(repo), "add", "app.py"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "verified"], check=True, capture_output=True)

    assert _call("git push origin main", cwd=repo) == {}
    # Also works via git -C <repo> push from outside repo
    assert _call(f'git -C "{repo}" push origin main', cwd=tmp_path) == {}
