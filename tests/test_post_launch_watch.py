"""Unit tests for scripts/post_launch_watch.py against local HTTP mocks."""
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
WATCH_SCRIPT = REPO_ROOT / "scripts" / "post_launch_watch.py"


class _State:
    ready_status = 200
    headless_fallback = False
    delay_s = 0.0
    login_status = 200
    secret_password = "SyntheticWatchPassword!99"
    secret_token = "SYNTHETIC_JWT_NEVER_PRINT_THIS_VALUE"


def _make_handler(state: _State):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, code: int, payload: dict):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if state.delay_s > 0:
                time.sleep(state.delay_s)
            if self.path in ("/health", "/health/live", "/api/v1/health"):
                return self._send_json(200, {"status": "ok"})
            if self.path in ("/health/ready", "/api/v1/health/ready"):
                if state.ready_status != 200:
                    return self._send_json(state.ready_status, {"status": "not_ready"})
                return self._send_json(
                    200,
                    {
                        "status": "ready",
                        "face_engine": {
                            "active_class": "FaceRecognitionEngine",
                            "model_source": "bundled",
                            "is_headless_fallback": state.headless_fallback,
                        },
                    },
                )
            if self.path == "/api/v1/admin/dashboard-stats":
                auth = self.headers.get("Authorization", "")
                if auth == f"Bearer {state.secret_token}":
                    return self._send_json(200, {"students": 100})
                return self._send_json(401, {"detail": "unauthorized"})
            return self._send_json(404, {"detail": "not found"})

        def do_POST(self):
            if self.path == "/api/v1/auth/login":
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                if (
                    state.login_status == 200
                    and body.get("username") == "watch_admin"
                    and body.get("password") == state.secret_password
                ):
                    return self._send_json(200, {"access_token": state.secret_token})
                return self._send_json(401 if state.login_status == 200 else state.login_status, {"detail": "bad creds"})
            return self._send_json(404, {"detail": "not found"})

    return Handler


def _start_server(state: _State):
    srv = HTTPServer(("127.0.0.1", 0), _make_handler(state))
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def _run_cli(args: list[str], extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    for k in list(env):
        if k.startswith("GOON_WATCH_") or k.startswith("GOON_CHECK_"):
            env.pop(k)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(WATCH_SCRIPT), *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_post_launch_watch_public_and_env_auth_without_secret_leaks():
    state = _State()
    srv, url = _start_server(state)
    try:
        res_public = _run_cli([url, "--strict-face-engine"])
        assert res_public.returncode == 0, res_public.stdout + res_public.stderr
        assert "WATCH PASS:" in res_public.stdout
        assert "GET /health" in res_public.stdout
        assert "GET /api/v1/health/ready" in res_public.stdout

        res_auth = _run_cli(
            [url, "--strict-face-engine"],
            {
                "GOON_WATCH_ADMIN_USER": "watch_admin",
                "GOON_WATCH_ADMIN_PASS": state.secret_password,
            },
        )
        assert res_auth.returncode == 0, res_auth.stdout + res_auth.stderr
        assert "ADMIN login" in res_auth.stdout
        assert "GET /api/v1/admin/dashboard-stats" in res_auth.stdout
        combined = res_auth.stdout + res_auth.stderr
        assert state.secret_password not in combined
        assert state.secret_token not in combined
    finally:
        srv.shutdown()


def test_post_launch_watch_detects_503_and_bad_login():
    state = _State()
    state.ready_status = 503
    srv, url = _start_server(state)
    try:
        res_503 = _run_cli([url])
        assert res_503.returncode == 1
        assert "WATCH FAIL:" in res_503.stdout
        assert "FAIL" in res_503.stdout

        state.ready_status = 200
        res_bad_auth = _run_cli(
            [url],
            {
                "GOON_WATCH_ADMIN_USER": "watch_admin",
                "GOON_WATCH_ADMIN_PASS": "wrong-pass",
            },
        )
        assert res_bad_auth.returncode == 1
        assert "wrong-pass" not in (res_bad_auth.stdout + res_bad_auth.stderr)
        assert "WATCH FAIL:" in res_bad_auth.stdout
    finally:
        srv.shutdown()


def test_post_launch_watch_has_no_hardcoded_credentials_and_rejects_bad_url():
    source = WATCH_SCRIPT.read_text(encoding="utf-8")
    assert "eyJhbGci" not in source
    assert "BEGIN RSA PRIVATE KEY" not in source
    assert "GOON_WATCH_ADMIN_USER" in source
    assert "GOON_WATCH_ADMIN_PASS" in source
    res_bad_url = _run_cli(["not-a-valid-url"])
    assert res_bad_url.returncode == 2
