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
