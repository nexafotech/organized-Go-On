"""Tests for scripts/launch_status.py on synthetic SQLite and PostgreSQL inputs.

Never uses or logs real production credentials, PII, or attendance_system.db.
"""
import hashlib
import os
import secrets
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from scripts import launch_status


class _FakeResp:
    def __init__(self, status_code: int, json_body=None, headers=None, content: bytes = b""):
        self.status_code = status_code
        self._json_body = json_body
        self.headers = headers or {}
        self.content = content

    def json(self):
        return self._json_body


class _FakeSession:
    def __init__(self, *, headless: bool = False, version_code: int = 43, https_target: bool = True):
        self.headless = headless
        self.version_code = version_code
        self.https_target = https_target

    def get(self, url: str, headers=None, timeout=12):
        if url.endswith("/health"):
            hdrs = {
                "x-content-type-options": "nosniff",
                "x-frame-options": "SAMEORIGIN",
                "referrer-policy": "strict-origin-when-cross-origin",
                "permissions-policy": "camera=(self)",
                "content-security-policy": "default-src 'self'",
            }
            if self.https_target:
                hdrs["strict-transport-security"] = "max-age=31536000"
            return _FakeResp(200, {"status": "ok"}, headers=hdrs)
        if url.endswith("/health/ready"):
            return _FakeResp(
                200,
                {
                    "status": "ready",
                    "database": "connected",
                    "face_engine": {
                        "active_class": "HeadlessArcFaceRecognitionEngine" if self.headless else "ScrfdArcFaceRecognitionEngine",
                        "is_headless_fallback": self.headless,
                        "model_source": "unavailable_headless_fallback" if self.headless else "local_models_dir",
                    },
                },
                headers={"content-type": "application/json"},
            )
        if "/api/v1/app-updates/latest" in url:
            return _FakeResp(200, {"latest_version_code": self.version_code})
        if "/export/" in url and "format=pdf" in url or url.endswith("/export/pdf"):
            return _FakeResp(200, content=b"%PDF-1.4\n%%EOF")
        if "/export/" in url and ("format=excel" in url or url.endswith("/export/excel")):
            return _FakeResp(200, content=b"PK\x03\x04xlsx")
        if ("/dashboard" in url) or url.endswith("/faculty/timetable") or url.endswith("/student/attendance"):
            return _FakeResp(200, {"ok": True})
        return _FakeResp(404, {})

    def post(self, url: str, json=None, headers=None, cookies=None, timeout=12):
        if url.endswith(("/api/v1/auth/logout", "/api/v1/admin/classes")) and (headers or {}).get("Origin") == "https://evil.invalid":
            return _FakeResp(403, {"detail": "CSRF blocked"})
        if url.endswith("/api/v1/auth/login"):
            hdrs = {"set-cookie": "attendance_session=opaque; HttpOnly; SameSite=Lax; Secure"}
            return _FakeResp(200, {"access_token": "tok-synthetic"}, headers=hdrs)
        return _FakeResp(404, {})


def _make_fake_repo(tmp_path: Path, *, with_models: bool = True, with_key_props: bool = True) -> Path:
    repo = tmp_path / "repo"
    (repo / "mobile" / "android").mkdir(parents=True)
    if with_key_props:
        (repo / "mobile" / "android" / "key.properties").write_text("storePassword=synth\n", encoding="utf-8")
    if with_models:
        m = repo / "models" / "face_recognition" / "buffalo_l"
        m.mkdir(parents=True)
        (m / "det_10g.onnx").write_bytes(b"X" * 20480)
    bdir = repo / "backups"
    bdir.mkdir()
    db_file = bdir / "attendance_backup_20261219.db"
    payload = b"SQLite format 3\x00" + b"0" * 1024
    db_file.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (bdir / "attendance_backup_20261219.db.sha256").write_text(
        f"{digest}  {db_file.name}  # size={len(payload)}\n", encoding="utf-8"
    )
    return repo


def test_launch_status_sqlite_rejected_and_not_yet_states(tmp_path: Path, capsys):
    repo = _make_fake_repo(tmp_path, with_models=False, with_key_props=False)
    env = {
        "ENVIRONMENT": "development",
        "SECRET_KEY": "dev-secret-key-change-in-production-class-attendance-2026",
        "DATABASE_URL": "sqlite:///./attendance_system.db",
    }
    rows, rc = launch_status.run_status_checks(env_map=env, repo_root=repo, backup_dir=repo / "backups")
    row_map = {k: (st, d) for k, st, d in rows}
    assert rc == 1
    assert row_map["ENV_ENVIRONMENT"][0] == "NOT-YET"
    assert row_map["ENV_SECRET_KEY"][0] == "FAIL"
    assert row_map["ENV_DATABASE_URL"][0] == "FAIL"
    assert row_map["ENV_FACE_MODEL_BASE_URL"][0] == "NOT-YET"
    assert row_map["ANDROID_SIGNING"][0] == "NOT-YET"
    assert row_map["SQLITE_BACKUP"][0] == "PASS"
    assert "dev-secret-key" not in str(rows)


def test_launch_status_postgres_ready_all_pass_never_leaks_secret(tmp_path: Path, monkeypatch):
    repo = _make_fake_repo(tmp_path, with_models=True, with_key_props=True)
    secret_val = "sYp8#" + secrets.token_hex(32)
    db_pass = "PgSynth_" + secrets.token_hex(8)
    env = {
        "ENVIRONMENT": "production",
        "SECRET_KEY": secret_val,
        "DATABASE_URL": f"postgresql://goon_user:{db_pass}@db.example.org:5432/goon_prod?sslmode=require",
        "CSRF_TRUSTED_ORIGINS": "https://go-on.example.org",
        "CORS_ORIGINS": "https://go-on.example.org",
        "FIREBASE_CREDENTIALS_JSON": '{"type":"service_account","project_id":"synth"}',
        "VAPID_PRIVATE_KEY": "synth-vapid-private-value",
        "GOON_CHECK_ADMIN_USER": "admin_synth",
        "GOON_CHECK_ADMIN_PASS": "Pass_Synth_1",
        "GOON_CHECK_PRINCIPAL_USER": "prin_synth",
        "GOON_CHECK_PRINCIPAL_PASS": "Pass_Synth_2",
        "GOON_CHECK_HOD_USER": "hod_synth",
        "GOON_CHECK_HOD_PASS": "Pass_Synth_3",
        "GOON_CHECK_FACULTY_USER": "fac_synth",
        "GOON_CHECK_FACULTY_PASS": "Pass_Synth_4",
        "GOON_CHECK_STUDENT_USER": "stu_synth",
        "GOON_CHECK_STUDENT_PASS": "Pass_Synth_5",
    }

    fake_sess = _FakeSession(headless=False, version_code=43, https_target=True)
    monkeypatch.setattr(launch_status.requests, "Session", lambda: _FakeSession(headless=False, version_code=43, https_target=True))

    rows, rc = launch_status.run_status_checks(
        env_map=env,
        repo_root=repo,
        backup_dir=repo / "backups",
        base_url="https://go-on.example.org",
        strict_face_engine=True,
        require_owner_ready=True,
    )
    assert rc == 0
    assert all(st == "PASS" for _, st, _ in rows), rows
    rendered = "\n".join(f"{k}|{st}|{d}" for k, st, d in rows)
    for sensitive in (secret_val, db_pass, "Pass_Synth_1", "synth-vapid-private-value"):
        assert sensitive not in rendered


def test_launch_status_strict_face_engine_fails_when_headless(tmp_path: Path, monkeypatch):
    repo = _make_fake_repo(tmp_path, with_models=True, with_key_props=True)
    env = {
        "ENVIRONMENT": "production",
        "SECRET_KEY": "A" * 40 + "0123456789!@",
        "DATABASE_URL": "postgresql://u:p@localhost:5432/goon_test",
        "CSRF_TRUSTED_ORIGINS": "https://go-on.example.org",
        "CORS_ORIGINS": "https://go-on.example.org",
        "FIREBASE_CREDENTIALS_JSON": "{}",
        "VAPID_PRIVATE_KEY": "k",
    }
    monkeypatch.setattr(launch_status.requests, "Session", lambda: _FakeSession(headless=True, version_code=42, https_target=True))
    rows, rc = launch_status.run_status_checks(
        env_map=env,
        repo_root=repo,
        backup_dir=repo / "backups",
        base_url="https://go-on.example.org",
        strict_face_engine=True,
        expected_version_code=43,
    )
    row_map = {k: st for k, st, _ in rows}
    assert rc == 1
    assert row_map["LIVE_FACE_ENGINE"] == "FAIL"
    assert row_map["LIVE_APP_UPDATE_APK"] == "NOT-YET"


def test_launch_status_real_sqlite_backup_and_postgres_connectivity(tmp_path: Path):
    import sqlite3
    from scripts.backup_sqlite import backup_sqlite

    repo = _make_fake_repo(tmp_path, with_models=True, with_key_props=True)
    # Create a real synthetic SQLite DB and verify backup_sqlite -> launch_status parity
    src_db = tmp_path / "synth_live.db"
    conn = sqlite3.connect(str(src_db))
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.execute("INSERT INTO t (v) VALUES ('ok')")
    conn.commit()
    conn.close()
    bdir = tmp_path / "real_backups"
    backup_sqlite(src_db, output_dir=bdir)

    env = {
        "ENVIRONMENT": "production",
        "SECRET_KEY": "B" * 40 + "0123456789!@",
        "DATABASE_URL": os.getenv("DATABASE_URL") or "postgresql://u:p@localhost:5432/unused",
        "CSRF_TRUSTED_ORIGINS": "https://go-on.example.org",
        "CORS_ORIGINS": "https://go-on.example.org",
        "FIREBASE_CREDENTIALS_JSON": "{}",
        "VAPID_PRIVATE_KEY": "k",
    }
    check_db = env["DATABASE_URL"].startswith("postgresql")
    # Run check_db only when DATABASE_URL points to a live Postgres (such as PG pytest runs)
    rows, rc = launch_status.run_status_checks(
        env_map=env,
        repo_root=repo,
        backup_dir=bdir,
        check_db=bool(os.getenv("DATABASE_URL", "").startswith("postgresql")),
    )
    rmap = {k: st for k, st, _ in rows}
    assert rmap["SQLITE_BACKUP"] == "PASS"
    if os.getenv("DATABASE_URL", "").startswith("postgresql"):
        assert rmap["DB_CONNECTIVITY"] == "PASS"
        assert rc == 0
