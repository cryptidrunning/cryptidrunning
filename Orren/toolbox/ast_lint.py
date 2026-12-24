#!/usr/bin/env python3
"""Orren static AST/JS/secret linter + ephemeral smoke server for verify-all.ps1."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PY_SCAN_DIRS = ("src", "tests", "Orren/toolbox")
JWT_GUARDED_FILES = (
    REPO_ROOT / "src" / "garmin_gemini_mcp" / "web_app.py",
    REPO_ROOT / "src" / "garmin_gemini_mcp" / "server.py",
)
SCRIPT_RE = re.compile(r"<script(?:\s[^>]*)?>(.*?)</script>", re.DOTALL | re.IGNORECASE)
EPHEMERAL_DOC_BASENAMES = {"state.md", "handoff.md", "suggestions.md", "brain.md", "feature-map.md"}
IGNORED_HASH_PATHS = {".proof-receipt.json"}
IGNORED_HASH_PREFIXES = ("Orren/toolbox/.smoke/", ".smoke/")
IGNORED_WALK_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules", "data", ".smoke"}


def _iter_py_files() -> list[Path]:
    files: list[Path] = []
    for rel in PY_SCAN_DIRS:
        base = REPO_ROOT / rel
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts or ".venv" in path.parts:
                continue
            files.append(path)
    return files


def check_python_syntax_and_ast() -> list[str]:
    """Parse every Python file and verify GarminPersonalAPIClient JWT persistence."""
    errors: list[str] = []
    py_files = _iter_py_files()
    for path in py_files:
        try:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))
        except (OSError, SyntaxError) as exc:
            errors.append(f"Python syntax error in {path.relative_to(REPO_ROOT)}: {exc}")

    for path in JWT_GUARDED_FILES:
        if not path.is_file():
            errors.append(f"Missing JWT-guarded file: {path.relative_to(REPO_ROOT)}")
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else (func.attr if isinstance(func, ast.Attribute) else None)
            if name != "GarminPersonalAPIClient":
                continue
            kw_names = {kw.arg for kw in node.keywords if kw.arg}
            missing = [req for req in ("jwt_loader", "jwt_saver") if req not in kw_names]
            if missing:
                rel = path.relative_to(REPO_ROOT).as_posix()
                errors.append(
                    f"AST rule violation at {rel}:{node.lineno}: "
                    f"GarminPersonalAPIClient(...) missing {', '.join(missing)}"
                )
    return errors


def check_inline_js_syntax() -> list[str]:
    """Extract inline <script> blocks from HTML UI templates and run `node --check`."""
    errors: list[str] = []
    sys.path.insert(0, str(REPO_ROOT / "src"))
    try:
        from garmin_gemini_mcp.planner_ui import PLANNER_HTML
        from garmin_gemini_mcp.web_app import INDEX_HTML
    except Exception as exc:
        return [f"Failed to import HTML templates for JS check: {exc}"]

    targets = [
        ("web_app.py:INDEX_HTML", INDEX_HTML),
        ("planner_ui.py:PLANNER_HTML", PLANNER_HTML),
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        for label, html in targets:
            matches = SCRIPT_RE.findall(html)
            if not matches:
                errors.append(f"No <script> block found in {label}")
                continue
            for idx, script_body in enumerate(matches, start=1):
                js_path = Path(tmpdir) / f"{label.replace(':', '_').replace('.', '_')}_{idx}.js"
                js_path.write_text(script_body, encoding="utf-8")
                proc = subprocess.run(
                    ["node", "--check", str(js_path)],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if proc.returncode != 0:
                    detail = (proc.stderr or proc.stdout).strip()
                    errors.append(f"JS syntax error in {label} script #{idx}: {detail}")
    return errors


_FALLBACK_SECRET_PATTERNS = (
    ("Google/Gemini API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("API secret key", re.compile(r"\bsk-(?:proj-|ant-api\d+-|live-|test-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("PEM private key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
)


def _fallback_scan_text(text: str) -> tuple[str, str] | None:
    for kind, pat in _FALLBACK_SECRET_PATTERNS:
        m = pat.search(text)
        if m:
            val = m.group(0)
            if not any(w in val.lower() for w in ("fake", "dummy", "test", "example", "placeholder")):
                return (kind, f"{val[:4]}...")
    return None


def check_secret_hygiene() -> list[str]:
    """Scan docs, toolbox, and source files using global secret-guard.py (or standalone fallback)."""
    scanner = _fallback_scan_text
    guard_path = Path.home() / "Documents" / "Global Tools" / "hooks" / "secret-guard.py"
    if guard_path.is_file():
        spec = importlib.util.spec_from_file_location("secret_guard", guard_path)
        if spec is not None and spec.loader is not None:
            sg = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sg)
            scanner = sg._scan_text

    errors: list[str] = []
    scan_roots = (REPO_ROOT / "Orren", REPO_ROOT / "src", REPO_ROOT / "supabase")
    for root in scan_roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or ".smoke" in path.parts:
                continue
            if path.suffix.lower() not in {".py", ".md", ".sql", ".ps1", ".json", ".yaml", ".yml"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            finding = scanner(text)
            if finding is not None:
                kind, preview = finding
                rel = path.relative_to(REPO_ROOT).as_posix()
                errors.append(f"Potential secret in {rel}: {kind} ({preview})")
    return errors


def _is_ignored_hash_relpath(rel_posix: str) -> bool:
    if rel_posix in IGNORED_HASH_PATHS:
        return True
    if Path(rel_posix).name.lower() in EPHEMERAL_DOC_BASENAMES:
        return True
    return any(rel_posix.startswith(prefix) for prefix in IGNORED_HASH_PREFIXES)


def compute_worktree_code_hash() -> str:
    """Compute SHA-256 matching Global Tools v3 proof-guard.py (normalized LF, ignoring ephemeral docs)."""
    rel_paths: list[str] = []
    try:
        proc = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            raw_items = [p.decode("utf-8", errors="replace") for p in proc.stdout.split(b"\x00") if p]
            rel_paths = sorted(
                {p.replace("\\", "/") for p in raw_items if not _is_ignored_hash_relpath(p.replace("\\", "/"))}
            )
    except Exception:
        rel_paths = []
    if not rel_paths:
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_WALK_DIRS)
            for fname in sorted(files):
                rel = (Path(root) / fname).relative_to(REPO_ROOT).as_posix()
                if not _is_ignored_hash_relpath(rel):
                    rel_paths.append(rel)
        rel_paths.sort()

    h = hashlib.sha256()
    for rel in rel_paths:
        fpath = REPO_ROOT / rel
        if not fpath.is_file():
            continue
        raw = fpath.read_bytes()
        norm = raw if b"\x00" in raw else raw.replace(b"\r\n", b"\n")
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(str(len(norm)).encode("ascii"))
        h.update(b"\x00")
        h.update(norm)
    return h.hexdigest()


def print_routes_map() -> int:
    """Generate a live route + MCP tool inventory straight from source (replaces manual FEATURE-MAP.md)."""
    route_re = re.compile(r'Route\(\s*"([^"]+)"\s*,\s*([A-Za-z0-9_]+)(?:[^)]*methods=\[([^\]]+)\])?')
    tool_re = re.compile(r"@mcp\.tool\([^\)]*\)\s*(?:async\s+)?def\s+([A-Za-z0-9_]+)")
    print("=== Live Orren Routes ===")
    for py in sorted((REPO_ROOT / "src" / "garmin_gemini_mcp").glob("*.py")):
        text = py.read_text(encoding="utf-8")
        for path, handler, methods in route_re.findall(text):
            m_clean = methods.replace('"', "").replace("'", "").strip() if methods else "GET"
            print(f"  {m_clean:<11} {path:<36} -> {py.name}:{handler}")
    print("\n=== Live MCP Tools ===")
    for py in sorted((REPO_ROOT / "src" / "garmin_gemini_mcp").glob("*.py")):
        text = py.read_text(encoding="utf-8")
        for tool_name in tool_re.findall(text):
            print(f"  {tool_name} ({py.name})")
    return 0


def run_all_checks() -> int:
    all_errors: list[str] = []
    py_errs = check_python_syntax_and_ast()
    js_errs = check_inline_js_syntax()
    sec_errs = check_secret_hygiene()

    all_errors.extend(py_errs)
    all_errors.extend(js_errs)
    all_errors.extend(sec_errs)

    if not py_errs:
        print(f"[PASS] Python AST + GarminPersonalAPIClient jwt_loader/jwt_saver check ({len(_iter_py_files())} files)")
    if not js_errs:
        print("[PASS] Inline JS syntax check (node --check on INDEX_HTML & PLANNER_HTML)")
    if not sec_errs:
        print("[PASS] Secret hygiene scan (Orren/, src/, supabase/)")

    for err in all_errors:
        print(f"[FAIL] {err}", file=sys.stderr)
    return 1 if all_errors else 0


def serve_smoke(port: int, db_path: str) -> int:
    """Start an isolated sample-mode Orren web server for headless UI smoke checks."""
    import uvicorn

    sys.path.insert(0, str(REPO_ROOT / "src"))
    from garmin_gemini_mcp.config import Settings
    from garmin_gemini_mcp.user_store import EncryptedUserStore
    from garmin_gemini_mcp.web_app import create_web_app

    db_url = f"sqlite:///{Path(db_path).resolve().as_posix()}"
    settings = Settings(database_url=db_url, mcp_auth_mode="none", alpha_mode=False)
    store = EncryptedUserStore(database_url=db_url)
    store.put_oauth_item("sample_mode", "default", {"enabled": True})
    app = create_web_app(settings, user_store=store)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    return 0


def _pick_free_port() -> int:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def run_smoke(port: int, db_path: str, smoke_dir: str) -> int:
    """Capture true CDP-emulated desktop/mobile screenshots and assert zero overflow."""
    import asyncio
    import base64
    import json
    import threading
    import time

    import httpx
    import uvicorn
    import websockets

    edge_exe = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge_exe.is_file():
        print(f"[FAIL] msedge.exe not found at {edge_exe}", file=sys.stderr)
        return 1

    out_dir = Path(smoke_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_url = f"http://127.0.0.1:{port}"

    sys.path.insert(0, str(REPO_ROOT / "src"))
    from garmin_gemini_mcp.config import Settings
    from garmin_gemini_mcp.user_store import EncryptedUserStore
    from garmin_gemini_mcp.web_app import create_web_app

    db_url = f"sqlite:///{Path(db_path).resolve().as_posix()}"
    settings = Settings(database_url=db_url, mcp_auth_mode="none", alpha_mode=False)
    store = EncryptedUserStore(database_url=db_url)
    store.put_oauth_item("sample_mode", "default", {"enabled": True})
    app = create_web_app(settings, user_store=store)
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    srv_thread = threading.Thread(target=srv.run, daemon=True)
    srv_thread.start()

    async def _capture_all() -> list[str]:
        errors: list[str] = []
        ready = False
        for _ in range(40):
            await asyncio.sleep(0.2)
            try:
                resp = httpx.get(f"{base_url}/api/health", timeout=2.0)
                if resp.status_code == 200:
                    ready = True
                    break
            except Exception:
                pass
        if not ready:
            return [f"Ephemeral smoke server did not become ready on port {port}"]

        for route in ("/", "/planner", "/api/planner", "/api/debrief/latest"):
            r = httpx.get(f"{base_url}{route}", timeout=5.0)
            if r.status_code != 200:
                return [f"Smoke GET {route} returned HTTP {r.status_code}"]

        dbg_port = _pick_free_port()
        with tempfile.TemporaryDirectory(prefix="orren-edge-", ignore_cleanup_errors=True) as tmp_profile:
            edge_proc = subprocess.Popen(
                [
                    str(edge_exe),
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-default-browser-check",
                    f"--user-data-dir={tmp_profile}",
                    f"--remote-debugging-port={dbg_port}",
                    "about:blank",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                tabs = None
                for _ in range(40):
                    await asyncio.sleep(0.2)
                    try:
                        cand = httpx.get(f"http://127.0.0.1:{dbg_port}/json/list", timeout=1.0).json()
                        if cand:
                            tabs = cand
                            break
                    except Exception:
                        pass
                if not tabs:
                    return ["Edge DevTools endpoint did not become ready"]

                page_tabs = [t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                if not page_tabs:
                    return ["No debuggable Edge page tab found"]
                ws_url = page_tabs[0]["webSocketDebuggerUrl"]

                shots = [
                    ("desktop-home.png", f"{base_url}/", 1280, 800, False, "#runner-profile.visible"),
                    ("mobile-home.png", f"{base_url}/", 390, 844, True, "#runner-profile.visible"),
                    ("desktop-planner.png", f"{base_url}/planner", 1280, 800, False, ".workout-pill"),
                    ("mobile-planner.png", f"{base_url}/planner", 390, 844, True, ".workout-pill"),
                ]
                landmarks_js = (
                    "header, main, .onboarding-card.visible, .debrief-card.visible, "
                    ".messenger, .profile-card.visible, #hq-command-strip, .cmd-card, "
                    ".hq-tabs, .workout-pill, #chat-dock.open"
                )

                async with websockets.connect(ws_url, max_size=25_000_000) as ws:
                    cid = 0
                    js_exceptions: list[str] = []

                    async def cdp(method: str, params: dict | None = None) -> dict:
                        nonlocal cid
                        cid += 1
                        await ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
                        while True:
                            msg = json.loads(await ws.recv())
                            if msg.get("method") == "Runtime.exceptionThrown":
                                details = (msg.get("params") or {}).get("exceptionDetails") or {}
                                desc = (
                                    (details.get("exception") or {}).get("description")
                                    or details.get("text")
                                    or "Uncaught JS exception"
                                )
                                js_exceptions.append(str(desc))
                            if msg.get("id") == cid:
                                if "error" in msg:
                                    raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                                return msg.get("result", {})

                    await cdp("Runtime.enable")

                    for name, url, w, h, is_mobile, wait_sel in shots:
                        js_exceptions.clear()
                        await cdp(
                            "Emulation.setDeviceMetricsOverride",
                            {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": is_mobile},
                        )
                        await cdp("Page.navigate", {"url": url})
                        deadline = time.monotonic() + 4.0
                        ready_dom = False
                        while time.monotonic() < deadline:
                            await asyncio.sleep(0.15)
                            ev_wait = await cdp(
                                "Runtime.evaluate",
                                {
                                    "expression": (
                                        f"document.readyState === 'complete' && "
                                        f"Boolean(document.querySelector({json.dumps(wait_sel)}))"
                                    ),
                                    "returnByValue": True,
                                },
                            )
                            if ev_wait.get("result", {}).get("value") is True:
                                ready_dom = True
                                break
                        if not ready_dom:
                            errors.append(f"{name}: timed out waiting for {wait_sel}")
                            continue
                        await asyncio.sleep(0.15)
                        if js_exceptions:
                            errors.append(f"{name}: JS exception(s): {js_exceptions[:3]}")

                        bounds_expr = f"""(() => {{
                          const iw = window.innerWidth;
                          const sw = document.documentElement.scrollWidth;
                          const bad = [];
                          for (const el of document.querySelectorAll({json.dumps(landmarks_js)})) {{
                            const st = getComputedStyle(el);
                            if (st.display === 'none' || st.visibility === 'hidden') continue;
                            const r = el.getBoundingClientRect();
                            if (r.width <= 0 && r.height <= 0) continue;
                            if (r.left < -1 || r.right > iw + 1) {{
                              bad.push({{tag: el.tagName, id: el.id, cls: el.className, left: Math.round(r.left), right: Math.round(r.right), iw}});
                            }}
                          }}
                          return JSON.stringify({{iw, sw, bad}});
                        }})()"""
                        ev_bounds = await cdp(
                            "Runtime.evaluate", {"expression": bounds_expr, "returnByValue": True}
                        )
                        metrics = json.loads(ev_bounds.get("result", {}).get("value") or "{}")
                        iw = metrics.get("iw")
                        sw = metrics.get("sw")
                        bad = metrics.get("bad") or []
                        if iw != w:
                            errors.append(f"{name}: expected innerWidth={w}, got {iw}")
                            continue
                        if sw is None or sw > w + 1:
                            errors.append(f"{name}: horizontal overflow scrollWidth={sw} > {w}")
                        if bad:
                            errors.append(f"{name}: landmark overflow {bad[:4]}")

                        shot = await cdp("Page.captureScreenshot", {"format": "png"})
                        png_bytes = base64.b64decode(shot["data"])
                        out_png = out_dir / name
                        out_png.write_bytes(png_bytes)
                        if len(png_bytes) < 5000:
                            errors.append(f"{name}: screenshot too small ({len(png_bytes)} bytes)")
                            continue
                        print(f"[PASS] Orren/toolbox/.smoke/{name} ({w}x{h}, {len(png_bytes)} bytes, scrollWidth={sw})")

                        if name == "mobile-home.png":
                            cards_expr = """(() => {
                              const bad = [];
                              const cards = document.querySelectorAll('details.lib-card');
                              for (const d of cards) {
                                d.open = true;
                                const sw = document.documentElement.scrollWidth;
                                if (sw > 391) bad.push({id: d.id || 'lib-card', sw});
                                d.open = false;
                              }
                              return JSON.stringify(bad);
                            })()"""
                            ev_cards = await cdp(
                                "Runtime.evaluate", {"expression": cards_expr, "returnByValue": True}
                            )
                            card_bad = json.loads(ev_cards.get("result", {}).get("value") or "[]")
                            if card_bad:
                                errors.append(f"mobile-home.png open details.lib-card overflow: {card_bad}")
                            else:
                                print(f"[PASS] mobile-home.png open <details class='lib-card'> overflow check (scrollWidth<=391)")
            finally:
                edge_proc.terminate()
                try:
                    edge_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    edge_proc.kill()
        return errors

    try:
        smoke_errors = asyncio.run(_capture_all())
    finally:
        srv.should_exit = True
        srv_thread.join(timeout=3)

    for err in smoke_errors:
        print(f"[FAIL] {err}", file=sys.stderr)
    return 1 if smoke_errors else 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] == "--code-hash":
        sys.stdout.write(compute_worktree_code_hash())
        return 0
    if args and args[0] == "--routes":
        return print_routes_map()
    if len(args) >= 4 and args[0] == "--run-smoke":
        return run_smoke(int(args[1]), args[2], args[3])
    if len(args) >= 3 and args[0] == "--serve-smoke":
        return serve_smoke(int(args[1]), args[2])
    return run_all_checks()


if __name__ == "__main__":
    raise SystemExit(main())
