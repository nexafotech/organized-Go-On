"""Regression tests for Task 1 (P3 login timing equalization & non-enumeration)."""
import secrets
import statistics
import time
import bcrypt
import pytest
from fastapi.testclient import TestClient

from app.core import security
from app.core.database import SessionLocal
from app.main import app
from app.models.policy import SystemSetting
from app.models.user import User, UserRole


def _set_max_attempts(val: str = "6") -> None:
    db = SessionLocal()
    try:
        s = db.query(SystemSetting).filter(SystemSetting.key == "auth.max_failed_attempts").first()
        if s:
            s.value = val
        else:
            db.add(SystemSetting(key="auth.max_failed_attempts", value=val))
        db.commit()
    finally:
        db.close()


def test_unknown_user_and_wrong_password_identical_response():
    """Status code, body, and WWW-Authenticate header must match for unknown user vs wrong password."""
    _set_max_attempts("6")
    client = TestClient(app)

    r_unknown = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "definitely_nonexistent_user_xyz", "password": "SomePassword#123"},
    )
    r_wrong = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "fac01", "password": "WrongPassword#123"},
    )

    assert r_unknown.status_code == 401
    assert r_wrong.status_code == 401
    assert r_unknown.json() == r_wrong.json() == {"detail": "Incorrect credentials"}
    assert r_unknown.headers.get("www-authenticate") == r_wrong.headers.get("www-authenticate") == "Bearer"

    # Dedicated student login endpoint parity
    rs_unknown = client.post(
        "/api/v1/auth/student/login",
        json={"identifier": "NONEXISTENT_STU_999", "password": "SomePassword#123"},
    )
    rs_wrong = client.post(
        "/api/v1/auth/student/login",
        json={"identifier": "syn001", "password": "WrongPassword#123"},
    )
    assert rs_unknown.status_code == 401
    assert rs_wrong.status_code == 401
    assert rs_unknown.json() == rs_wrong.json() == {"detail": "Incorrect credentials"}
    assert rs_unknown.headers.get("www-authenticate") == rs_wrong.headers.get("www-authenticate") == "Bearer"


def test_lockout_6_tries_behavior_preserved():
    """Account locks on 6th failed attempt while unknown usernames always return 401 across 6+ probes."""
    _set_max_attempts("6")
    db = SessionLocal()
    try:
        pw_hash = security.get_password_hash("LockTest#2026")
        u = db.query(User).filter(User.username == "lock6_probe").first()
        if not u:
            u = User(
                username="lock6_probe",
                email="lock6_probe@synthetic.local",
                hashed_password=pw_hash,
                role=UserRole.FACULTY,
                is_active=True,
                session_token="",
            )
            db.add(u)
        else:
            u.hashed_password = pw_hash
            u.failed_login_attempts = 0
            u.locked_until = None
        db.commit()
    finally:
        db.close()

    client = TestClient(app)

    # Tries 1..5 -> 401 Incorrect credentials; Try 6 -> 403 locked
    for attempt in range(1, 6):
        res = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "lock6_probe", "password": f"Wrong#{attempt}"},
        )
        assert res.status_code == 401, f"Attempt {attempt} expected 401, got {res.status_code}"
        assert res.json() == {"detail": "Incorrect credentials"}

    res6 = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "lock6_probe", "password": "Wrong#6"},
    )
    assert res6.status_code == 403
    assert "temporarily locked" in res6.json()["detail"].lower()

    # Correct password is also blocked while locked
    res7 = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "lock6_probe", "password": "LockTest#2026"},
    )
    assert res7.status_code == 403
    assert "temporarily locked" in res7.json()["detail"].lower()

    # Unknown usernames across 6 probes always yield 401
    for i in range(6):
        ru = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": f"nonexistent_lock_{i}", "password": "Wrong#1"},
        )
        assert ru.status_code == 401
        assert ru.json() == {"detail": "Incorrect credentials"}


@pytest.mark.timing
def test_login_timing_equalization_median_within_30pct(monkeypatch):
    """Compare median latency of 20 unknown-user vs 20 wrong-password logins under real bcrypt cost."""
    import sys

    _set_max_attempts("6")
    loaded_conftest = sys.modules.get("conftest")
    orig_gensalt = getattr(loaded_conftest, "_orig_gensalt", bcrypt.gensalt)
    monkeypatch.setattr(bcrypt, "gensalt", lambda *args, **kwargs: orig_gensalt(rounds=10))
    assert bcrypt.gensalt().startswith(b"$2b$10$")
    security._DUMMY_PASSWORD_HASHES.clear()

    # Create 4 distinct real users hashed at $2b$10$ (~95ms/verify); 5 probes each avoids lockout and IP+id limit
    db = SessionLocal()
    real_users = []
    try:
        for idx in range(4):
            uname = f"timing_real_{idx}"
            u = db.query(User).filter(User.username == uname).first()
            if not u:
                u = User(
                    username=uname,
                    email=f"{uname}@synthetic.local",
                    hashed_password=security.get_password_hash("RealTimingPass#2026"),
                    role=UserRole.FACULTY,
                    is_active=True,
                    session_token="",
                )
                db.add(u)
            else:
                u.hashed_password = security.get_password_hash("RealTimingPass#2026")
                u.failed_login_attempts = 0
                u.locked_until = None
            real_users.append(uname)
        db.commit()
    finally:
        db.close()

    client = TestClient(app)

    # Warm dummy hash cache once so lazy one-time hash creation isn't counted
    client.post("/api/v1/auth/login", json={"username_or_email": "timing_warmup_ghost", "password": "Bad#0"})

    unknown_times = []
    wrong_times = []

    for i in range(20):
        t0 = time.perf_counter()
        ru = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": f"timing_ghost_{i}", "password": "WrongPassword#1"},
        )
        unknown_times.append((time.perf_counter() - t0) * 1000.0)
        assert ru.status_code == 401

        target_real = real_users[i % len(real_users)]
        t1 = time.perf_counter()
        rw = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": target_real, "password": f"WrongPassword#{i}"},
        )
        wrong_times.append((time.perf_counter() - t1) * 1000.0)
        assert rw.status_code == 401

    med_unknown = statistics.median(unknown_times)
    med_wrong = statistics.median(wrong_times)
    rel_diff = abs(med_unknown - med_wrong) / max(med_unknown, med_wrong)
    assert med_unknown >= 25.0, f"Dummy bcrypt unexpectedly fast ({med_unknown:.1f}ms) — cost not matched"
    assert rel_diff <= 0.30, (
        f"Timing divergence exceeded 30%: unknown_med={med_unknown:.1f}ms vs "
        f"wrong_med={med_wrong:.1f}ms (diff={rel_diff*100:.1f}%)"
    )
