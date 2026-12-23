"""Unit tests for the 0-token PreToolUse Secret-Leak Blocker hook."""

from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "hooks" / "secret-guard.py"
SPEC = importlib.util.spec_from_file_location("secret_guard", MODULE_PATH)
assert SPEC and SPEC.loader
sg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sg)


def _call(name: str, args: dict) -> dict:
    return sg.evaluate_payload({"toolCall": {"id": "t1", "name": name, "args": args}})


def test_blocks_common_secret_patterns_and_redacts():
    # Build synthetic tokens via concatenation so this file never triggers the guard itself.
    samples = [
        ("Google/Gemini", "AIza" + "Xy9" + "Ab12Cd34Ef56Gh78Ij90Kl12Mn34Op56"),
        ("API secret", "sk-proj-" + "Ab12Cd34Ef56Gh78Ij90Kl12"),
        ("GitHub", "ghp_" + "Ab12Cd34Ef56Gh78Ij90Kl12Mn34Op56"),
        ("GitHub PAT", "github_pat_" + "Ab12Cd34Ef56Gh78Ij90Kl12"),
        ("AWS", "AKIA" + "1234ABCD5678EFGH"),
        ("Slack", "xoxb-" + "1234567890-abcdef1234"),
        ("PEM", "-----BEGIN " + "RSA PRIVATE KEY-----"),
        ("Postgres URL", "postgresql://admin:" + "Sup3rS3cr3tPass!" + "@db.example.com/app"),
        ("Hardcoded env", "GEMINI_API_KEY=" + "Ab12Cd34Ef56Gh78Ij90Kl12"),
    ]
    for label, secret in samples:
        res = _call("write_file", {"Path": "src/config.py", "Content": f"VAL = '{secret}'"})
        assert res.get("decision") == "deny", f"Expected deny for {label}, got {res}"
        reason = res.get("reason", "")
        assert secret not in reason, f"Full secret leaked in reason for {label}"
        assert "Secret Guard blocked write_file" in reason


def test_blocks_edit_file_and_run_command():
    fake_tok = "ghp_" + "Zz98Yy76Xx54Ww32Vv10Uu98Tt76Ss54"
    res_edit = _call(
        "edit_file",
        {
            "Path": "app.py",
            "Edits": [{"Target": "x=1", "Replacement": f"TOKEN='{fake_tok}'"}],
        },
    )
    assert res_edit.get("decision") == "deny"
    assert fake_tok not in res_edit.get("reason", "")

    res_cmd = _call("run_command", {"CommandLine": f"echo {fake_tok} > token.txt"})
    assert res_cmd.get("decision") == "deny"
    assert fake_tok not in res_cmd.get("reason", "")


def test_allows_local_env_files_but_blocks_env_example():
    key = "AIza" + "Ab12Cd34Ef56Gh78Ij90Kl12Mn34Op56Qr7"
    assert _call("write_file", {"Path": "/repo/.env", "Content": f"KEY={key}"}) == {}
    assert _call("write_file", {"Path": "/repo/.env.local", "Content": f"KEY={key}"}) == {}
    assert _call("write_file", {"Path": "/repo/.env.example", "Content": f"KEY={key}"}).get("decision") == "deny"
    assert _call("write_file", {"Path": "/repo/.env.template", "Content": f"KEY={key}"}).get("decision") == "deny"


def test_allows_placeholders_env_refs_and_repeated_chars():
    safe_contents = [
        'GEMINI_API_KEY=your_gemini_api_key_here',
        'GEMINI_API_KEY=fake-key-for-testing',
        'AUTH0_CLIENT_SECRET=${AUTH0_CLIENT_SECRET}',
        'API_KEY=<replace_me_with_real_key>',
        'PASSWORD=changeme_please_now',
        'DATABASE_URL=postgresql://user:password1234@localhost/db',
        'SECRET_KEY=AAAAAAAAAAAAAAAAAAAA',
        'api_key=settings.gemini_api_key',
        'garmin_personal_api_key: document.getElementById("api-key").value',
    ]
    for content in safe_contents:
        assert _call("write_file", {"Path": "README.md", "Content": content}) == {}, content


def test_ignores_other_tools_and_malformed_payloads():
    assert _call("read_file", {"Path": "notes.txt", "Content": "ghp_" + "A" * 32}) == {}
    assert sg.evaluate_payload({}) == {}
    assert sg.evaluate_payload({"toolCall": "bad"}) == {}
