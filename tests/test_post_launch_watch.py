"""Unit tests for scripts/post_launch_watch.py against local HTTP mocks."""
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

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
                ident = body.get("username_or_email") or body.get("username")
                if (
                    state.login_status == 200
                    and ident == "watch_admin"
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


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_post_launch_watch_against_real_uvicorn_server():
    with tempfile.TemporaryDirectory(prefix="goon_watch_real_", ignore_cleanup_errors=True) as tmp_dir:
        db_path = pathlib.Path(tmp_dir) / "watch_real.db"
        db_url = f"sqlite:///{db_path.as_posix()}"

        from app.core.database import Base
        from app.core.security import get_password_hash
        import app.models  # noqa: F401
        from app.models.academic import ClassSection
        from app.models.student import Student
        from app.models.user import Faculty, User, UserRole

        eng = create_engine(db_url, connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=eng)
        Session = sessionmaker(bind=eng)
        db = Session()
        test_pw = "FakeWatchServerTest!2026"
        pw_hash = get_password_hash(test_pw)
        try:
            u_admin = User(username="watch_real_admin", email="wa@synthetic.local", hashed_password=pw_hash, role=UserRole.ADMIN, is_active=True)
            u_prin = User(username="watch_real_prin", email="wp@synthetic.local", hashed_password=pw_hash, role=UserRole.PRINCIPAL, is_active=True)
            u_hod = User(username="watch_real_hod", email="wh@synthetic.local", hashed_password=pw_hash, role=UserRole.HOD, is_active=True)
            u_fac = User(username="watch_real_fac", email="wf@synthetic.local", hashed_password=pw_hash, role=UserRole.FACULTY, is_active=True)
            u_stu = User(username="watch_real_stu", email="ws@synthetic.local", hashed_password=pw_hash, role=UserRole.STUDENT, is_active=True)
            db.add_all([u_admin, u_prin, u_hod, u_fac, u_stu])
            db.flush()

            cls = ClassSection(name="Watch Test Class", grade_level="Year 1", academic_year="2026-2027")
            db.add(cls)
            db.flush()

            db.add_all([
                Faculty(user_id=u_hod.id, employee_id="WHOD01", full_name="Watch HOD", department="CSE"),
                Faculty(user_id=u_fac.id, employee_id="WFAC01", full_name="Watch Faculty", department="CSE"),
                Student(user_id=u_stu.id, roll_number="9909001", full_name="Watch Student", class_id=cls.id, department="CSE", semester="1"),
            ])
            db.commit()
        finally:
            db.close()
            eng.dispose()

        port = _free_port()
        srv_env = os.environ.copy()
        srv_env["DATABASE_URL"] = db_url
        srv_env["ENVIRONMENT"] = "development"
        srv_env["GOON_TEST_FAST_BCRYPT"] = "1"
        srv_env["PYTHONPATH"] = str(REPO_ROOT)

        proc = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn",
                "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning",
            ],
            cwd=str(REPO_ROOT),
            env=srv_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            base_url = f"http://127.0.0.1:{port}"
            deadline = time.time() + 25.0
            while time.time() < deadline:
                if proc.poll() is not None:
                    out, err = proc.communicate(timeout=5)
                    raise AssertionError(f"uvicorn exited early ({proc.returncode}): {out}\n{err}")
                try:
                    r = requests.get(f"{base_url}/health", timeout=1.0)
                    if r.status_code == 200:
                        break
                except Exception:
                    time.sleep(0.25)
            else:
                raise AssertionError("uvicorn did not become healthy within 25s")

            res = _run_cli(
                [base_url, "--max-ms", "5000"],
                {
                    "GOON_WATCH_ADMIN_USER": "watch_real_admin",
                    "GOON_WATCH_ADMIN_PASS": test_pw,
                    "GOON_WATCH_PRINCIPAL_USER": "watch_real_prin",
                    "GOON_WATCH_PRINCIPAL_PASS": test_pw,
                    "GOON_WATCH_HOD_USER": "watch_real_hod",
                    "GOON_WATCH_HOD_PASS": test_pw,
                    "GOON_WATCH_FACULTY_USER": "watch_real_fac",
                    "GOON_WATCH_FACULTY_PASS": test_pw,
                    "GOON_WATCH_STUDENT_USER": "watch_real_stu",
                    "GOON_WATCH_STUDENT_PASS": test_pw,
                },
            )
            combined = res.stdout + res.stderr
            assert res.returncode == 0, combined
            assert "WATCH PASS:" in res.stdout, combined
            assert "ADMIN login" in res.stdout
            assert "PRINCIPAL login" in res.stdout
            assert "HOD login" in res.stdout
            assert "FACULTY login" in res.stdout
            assert "STUDENT login" in res.stdout
            assert "GET /api/v1/student/attendance" in res.stdout
            assert test_pw not in combined
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()
