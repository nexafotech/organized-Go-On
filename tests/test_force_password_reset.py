"""Tests for scripts/force_password_reset.py against an isolated SQLite DB."""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import create_access_token, get_password_hash
from app.models.user import User, UserRole

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "force_password_reset.py"


def _seed_isolated_db(db_path: Path) -> tuple[str, dict[str, str]]:
    db_url = f"sqlite:///{db_path.as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    tokens: dict[str, str] = {}
    with Session() as db:
        old_time = datetime.now(timezone.utc) - timedelta(days=1)
        for idx, (uname, role) in enumerate(
            [
                ("rot_admin", UserRole.ADMIN),
                ("rot_hod", UserRole.HOD),
                ("keep_user", UserRole.FACULTY),
            ],
            start=1,
        ):
            tok = create_access_token(subject=idx, role=role.value)
            user = User(
                id=idx,
                username=uname,
                email=f"{uname}@example.invalid",
                hashed_password=get_password_hash("SyntheticPass123!"),
                role=role,
                is_active=True,
                force_password_change=False,
                session_token=tok,
                password_changed_at=old_time,
            )
            db.add(user)
            tokens[uname] = tok
        db.commit()
    engine.dispose()
    return db_url, tokens


def test_force_password_reset_dry_run_and_apply(tmp_path: Path):
    db_path = tmp_path / "rot_test.db"
    db_url, tokens = _seed_isolated_db(db_path)

    user_list_file = tmp_path / "accounts.txt"
    user_list_file.write_text("# comment line\nrot_admin\nrot_hod\nmissing_acct\n", encoding="utf-8")

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    # 1. Default dry-run must make zero changes
    res_dry = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--file", str(user_list_file)],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res_dry.returncode == 0, res_dry.stdout + res_dry.stderr
    assert "[DRY-RUN] matched=2 updated=0 missing=1" in res_dry.stdout
    assert "SyntheticPass123!" not in res_dry.stdout
    assert tokens["rot_admin"] not in res_dry.stdout

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    with Session() as db:
        u_admin = db.query(User).filter(User.username == "rot_admin").one()
        assert u_admin.force_password_change is False
        assert u_admin.session_token == tokens["rot_admin"]

    # 2. --apply updates targeted rows only and revokes their active session_token
    res_apply = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--file", str(user_list_file), "--apply"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res_apply.returncode == 0, res_apply.stdout + res_apply.stderr
    assert "[APPLY] matched=2 updated=2 missing=1" in res_apply.stdout
    assert "SyntheticPass123!" not in (res_apply.stdout + res_apply.stderr)
    assert tokens["rot_admin"] not in (res_apply.stdout + res_apply.stderr)

    with Session() as db:
        u_admin = db.query(User).filter(User.username == "rot_admin").one()
        u_hod = db.query(User).filter(User.username == "rot_hod").one()
        u_keep = db.query(User).filter(User.username == "keep_user").one()

        assert u_admin.force_password_change is True
        assert u_admin.session_token == "REVOKED"
        assert u_admin.password_changed_at is not None

        assert u_hod.force_password_change is True
        assert u_hod.session_token == "REVOKED"

        # Unlisted account untouched
        assert u_keep.force_password_change is False
        assert u_keep.session_token == tokens["keep_user"]

    engine.dispose()

    # 3. --strict fails non-zero when missing usernames are listed
    res_strict = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--usernames", "rot_admin,nope_user", "--strict"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res_strict.returncode == 1


def test_pre_reset_token_returns_401_after_force_password_reset(tmp_path: Path):
    from fastapi.testclient import TestClient
    from app.core.database import get_db
    from app.main import app

    db_path = tmp_path / "rot_401_test.db"
    db_url, _ = _seed_isolated_db(db_path)

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def _override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)

        # 1. Login before reset -> valid token, force_password_change is False
        login_res = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "rot_admin", "password": "SyntheticPass123!"},
        )
        assert login_res.status_code == 200, login_res.text
        prior_token = login_res.json()["access_token"]
        assert login_res.json()["force_password_change"] is False

        # 2. Prior token succeeds against /api/v1/auth/me before force_password_reset
        me_before = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {prior_token}"},
        )
        assert me_before.status_code == 200, me_before.text

        # 3. Execute force_password_reset.py --apply on rot_admin
        env = os.environ.copy()
        env["DATABASE_URL"] = db_url
        res_apply = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--usernames", "rot_admin", "--apply"],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert res_apply.returncode == 0, res_apply.stdout + res_apply.stderr

        # 4. Exact token issued before force_password_reset now returns 401
        me_after = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {prior_token}"},
        )
        assert me_after.status_code == 401, me_after.text

        # 5. Fresh login succeeds and enforces mandatory password change
        relogin_res = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "rot_admin", "password": "SyntheticPass123!"},
        )
        assert relogin_res.status_code == 200, relogin_res.text
        assert relogin_res.json()["force_password_change"] is True
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
