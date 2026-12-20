"""Tests for Task 2 unauthenticated endpoint enumeration hardening & scripts/timing_probe.py."""
import statistics
import subprocess
import sys
import threading
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient

from app.core import security
from app.core.database import SessionLocal
from app.main import app
from app.models.student import Student
from app.models.user import User, UserRole

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_validate_identifier_constant_response_and_timing(monkeypatch):
    """validate-identifier must never reveal existence/role and must run dummy bcrypt check."""
    calls = {"dummy": 0}
    orig_dummy = security.verify_dummy_password

    def _counting_dummy(pw: str) -> bool:
        calls["dummy"] += 1
        return orig_dummy(pw)

    monkeypatch.setattr("app.api.auth.verify_dummy_password", _counting_dummy)

    client = TestClient(app)
    r_known_fac = client.post("/api/v1/auth/validate-identifier", json={"identifier": "fac01", "role": "FACULTY"})
    r_known_admin = client.post("/api/v1/auth/validate-identifier", json={"identifier": "admin", "role": "FACULTY"})
    r_unknown_fac = client.post("/api/v1/auth/validate-identifier", json={"identifier": "nonexistent_probe_xyz", "role": "FACULTY"})

    assert r_known_fac.status_code == 200
    assert r_known_fac.json() == r_known_admin.json() == r_unknown_fac.json() == {
        "valid": True,
        "role": "FACULTY",
        "message": "Proceed to sign in with your password",
    }

    r_known_stu = client.post("/api/v1/auth/validate-identifier", json={"identifier": "syn001", "role": "STUDENT"})
    r_unknown_stu = client.post("/api/v1/auth/validate-identifier", json={"identifier": "999999999", "role": "STUDENT"})
    assert r_known_stu.status_code == 200
    assert r_known_stu.json() == r_unknown_stu.json() == {
        "valid": True,
        "role": "STUDENT",
        "message": "Proceed to sign in with your password",
    }
    assert calls["dummy"] == 5


def test_disabled_account_wrong_password_returns_401_not_403():
    """Wrong-password probes against disabled/deleted users must return 401 identical to unknown users."""
    db = SessionLocal()
    try:
        pw_hash = security.get_password_hash("DisabledProbe#2026")
        u = db.query(User).filter(User.username == "disabled_enum_probe").first()
        if not u:
            u = User(
                username="disabled_enum_probe",
                email="disabled_enum@synthetic.local",
                hashed_password=pw_hash,
                role=UserRole.FACULTY,
                is_active=False,
                session_token="",
            )
            db.add(u)
        else:
            u.hashed_password = pw_hash
            u.is_active = False
            u.failed_login_attempts = 0
            u.locked_until = None
        db.commit()
    finally:
        db.close()

    client = TestClient(app)
    r_wrong_disabled = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "disabled_enum_probe", "password": "NotThePassword#1"},
    )
    r_unknown = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "completely_unknown_probe_999", "password": "NotThePassword#1"},
    )
    assert r_wrong_disabled.status_code == 401
    assert r_wrong_disabled.json() == r_unknown.json() == {"detail": "Incorrect credentials"}

    # Correct password still rejects with 403 disabled
    r_right_disabled = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "disabled_enum_probe", "password": "DisabledProbe#2026"},
    )
    assert r_right_disabled.status_code == 403
    assert "disabled" in r_right_disabled.json()["detail"].lower()


@pytest.mark.timing
def test_student_login_timing_equalization_median_within_30pct(monkeypatch):
    """Student login /api/v1/auth/student/login equalizes median latency at cost 10."""
    orig_gensalt = getattr(sys.modules.get("conftest"), "_orig_gensalt", bcrypt.gensalt)
    monkeypatch.setattr(bcrypt, "gensalt", lambda *args, **kwargs: orig_gensalt(rounds=10))
    security._DUMMY_PASSWORD_HASHES.clear()

    db = SessionLocal()
    stu_ids = []
    try:
        for idx in range(4):
            uname = f"stu_timing_{idx}"
            roll = f"999000{idx:03d}"
            u = db.query(User).filter(User.username == uname).first()
            if not u:
                u = User(
                    username=uname,
                    email=f"{uname}@synthetic.local",
                    login_identifier=roll,
                    hashed_password=security.get_password_hash("StuTimingPass#2026"),
                    role=UserRole.STUDENT,
                    is_active=True,
                    session_token="",
                )
                db.add(u)
                db.flush()
                db.add(Student(user_id=u.id, roll_number=roll, full_name=f"Synthetic {idx}", is_active=True))
            else:
                u.hashed_password = security.get_password_hash("StuTimingPass#2026")
                u.failed_login_attempts = 0
                u.locked_until = None
            stu_ids.append(roll)
        db.commit()
    finally:
        db.close()

    import time
    client = TestClient(app)
    client.post("/api/v1/auth/student/login", json={"identifier": "stu_warmup_ghost", "password": "Bad#0"})

    unknown_times, wrong_times = [], []
    for i in range(16):
        t0 = time.perf_counter()
        ru = client.post("/api/v1/auth/student/login", json={"identifier": f"998877{i:03d}", "password": "Wrong#1"})
        unknown_times.append((time.perf_counter() - t0) * 1000.0)
        assert ru.status_code == 401

        t1 = time.perf_counter()
        rw = client.post("/api/v1/auth/student/login", json={"identifier": stu_ids[i % len(stu_ids)], "password": f"Wrong#{i}"})
        wrong_times.append((time.perf_counter() - t1) * 1000.0)
        assert rw.status_code == 401

    med_u = statistics.median(unknown_times)
    med_w = statistics.median(wrong_times)
    ratio = max(med_u, med_w) / min(med_u, med_w)
    assert med_u >= 25.0
    assert ratio <= 1.30, f"Student login timing ratio {ratio:.3f} > 1.30 ({med_u:.1f}ms vs {med_w:.1f}ms)"


def test_timing_probe_script_against_local_server():
    """Verify scripts/timing_probe.py reports median/p95/ratio cleanly and enforces --max-ratio."""
    import uvicorn

    # Run against live isolated uvicorn bound to ephemeral port on localhost
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    import time
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.1)
    assert server.started

    try:
        res = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "timing_probe.py"),
                f"http://127.0.0.1:{port}",
                "--endpoint",
                "/api/v1/auth/validate-identifier",
                "--known-user",
                "fac01,hod01",
                "--count",
                "6",
                "--max-ratio",
                "2.5",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert res.returncode == 0, res.stdout + res.stderr
        assert "median=" in res.stdout
        assert "p95=" in res.stdout
        assert "Ratio (max/min median):" in res.stdout

        # Requires --known-user
        bad_args = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "timing_probe.py"), f"http://127.0.0.1:{port}"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert bad_args.returncode != 0
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_timing_probe_exits_nonzero_on_ratio_above_1_3():
    """Verify scripts/timing_probe.py detects timing leaks (ratio > 1.3) and exits non-zero."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import json
    import time

    class _LeakyHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            if body.get("username_or_email") == "known_user":
                time.sleep(0.06)
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"detail":"Incorrect credentials"}')

        def log_message(self, *args, **kwargs):
            pass

    srv = HTTPServer(("127.0.0.1", 0), _LeakyHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        res = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "timing_probe.py"),
                f"http://127.0.0.1:{port}",
                "--known-user",
                "known_user",
                "--password",
                "Wrong#1",
                "--count",
                "5",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert res.returncode == 1
        assert "FAIL: Median timing ratio" in res.stderr
    finally:
        srv.shutdown()
        srv.server_close()
