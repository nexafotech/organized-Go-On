"""End-to-end PostgreSQL 16 backup & restore rehearsal test (scripts/backup_db.sh + scripts/restore_db.sh)."""
import os
import pathlib
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse

import pgserver
import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
BACKUP_SCRIPT = REPO_ROOT / "scripts" / "backup_db.sh"
RESTORE_SCRIPT = REPO_ROOT / "scripts" / "restore_db.sh"


def _find_git_bash() -> str | None:
    for c in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if c and os.path.exists(c):
            return c
    return None


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_backup_and_restore_postgres_e2e_and_safety_guards():
    bash = _find_git_bash()
    assert bash is not None

    pg_bin_dir = pathlib.Path(pgserver.__file__).parent / "pginstall" / "bin"
    assert (pg_bin_dir / "pg_dump.exe").exists() or (pg_bin_dir / "pg_dump").exists()
    assert (pg_bin_dir / "pg_restore.exe").exists() or (pg_bin_dir / "pg_restore").exists()
    assert (pg_bin_dir / "psql.exe").exists() or (pg_bin_dir / "psql").exists()

    with tempfile.TemporaryDirectory(prefix="goon_pg_restore_") as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        pg_data_dir = tmp_path / "pgdata"
        backup_out = tmp_path / "backups"
        pg_data_dir.mkdir(parents=True, exist_ok=True)
        backup_out.mkdir(parents=True, exist_ok=True)

        with pgserver.get_server(str(pg_data_dir)) as srv:
            base_uri = srv.get_uri()
            with psycopg.connect(base_uri, autocommit=True) as conn:
                conn.execute("CREATE DATABASE goon_src_test")
                conn.execute("CREATE DATABASE goon_restore_target")

            src_url = base_uri.rsplit("/", 1)[0] + "/goon_src_test"
            dst_url = base_uri.rsplit("/", 1)[0] + "/goon_restore_target"

            # Seed realistic application schema + synthetic rows in goon_src_test
            from app.core.database import Base
            from app.core.security import get_password_hash
            from app.models.academic import ClassSection, Period, Subject
            from app.models.attendance import AttendanceRecord, AttendanceStatus, ClassSession, SessionStatus
            from app.models.student import Student
            from app.models.user import Faculty, User, UserRole

            src_engine = create_engine(src_url)
            Base.metadata.create_all(bind=src_engine)
            from sqlalchemy.orm import sessionmaker
            SrcSession = sessionmaker(bind=src_engine)
            db = SrcSession()
            try:
                u_fac = User(
                    username="rehearsal_fac",
                    email="rehearsal_fac@synthetic.local",
                    hashed_password=get_password_hash("SyntheticTest#2026"),
                    role=UserRole.FACULTY,
                    is_active=True,
                )
                u_stu1 = User(
                    username="rehearsal_stu1",
                    email="rehearsal_stu1@synthetic.local",
                    hashed_password=get_password_hash("SyntheticTest#2026"),
                    role=UserRole.STUDENT,
                    is_active=True,
                )
                u_stu2 = User(
                    username="rehearsal_stu2",
                    email="rehearsal_stu2@synthetic.local",
                    hashed_password=get_password_hash("SyntheticTest#2026"),
                    role=UserRole.STUDENT,
                    is_active=True,
                )
                db.add_all([u_fac, u_stu1, u_stu2])
                db.flush()

                fac = Faculty(user_id=u_fac.id, employee_id="RFAC01", full_name="Rehearsal Faculty", department="CSE")
                cls = ClassSection(name="II CSE Rehearsal", grade_level="Year 2", academic_year="2026-2027")
                subj = Subject(name="Computer Security", code="CS301")
                period = Period(period_number=1, name="Period 1", start_time="09:00", end_time="09:50")
                db.add_all([fac, cls, subj, period])
                db.flush()

                st1 = Student(user_id=u_stu1.id, roll_number="990101", full_name="Synthetic Student 1", class_id=cls.id, department="CSE", semester="3")
                st2 = Student(user_id=u_stu2.id, roll_number="990102", full_name="Synthetic Student 2", class_id=cls.id, department="CSE", semester="3")
                db.add_all([st1, st2])
                db.flush()

                sess = ClassSession(
                    faculty_id=fac.id,
                    date="2026-12-20",
                    status=SessionStatus.COMPLETED,
                )
                db.add(sess)
                db.flush()

                db.add_all([
                    AttendanceRecord(session_id=sess.id, student_id=st1.id, status=AttendanceStatus.PRESENT),
                    AttendanceRecord(session_id=sess.id, student_id=st2.id, status=AttendanceStatus.ABSENT),
                ])
                db.commit()
            finally:
                db.close()

            with src_engine.connect() as conn:
                src_counts = {
                    t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar_one()
                    for t in ("users", "students", "attendance_records", "class_sessions")
                }
            src_engine.dispose()
            assert src_counts == {"users": 3, "students": 2, "attendance_records": 2, "class_sessions": 1}

            # Prepare environment for backup_db.sh & restore_db.sh
            env = os.environ.copy()
            env["MSYS_NO_PATHCONV"] = "1"
            env["PATH"] = f"{pg_bin_dir}{os.pathsep}{env.get('PATH', '')}"
            env["PGSSLMODE"] = "disable"
            env["DATABASE_URL"] = src_url

            backup_unix = str(backup_out).replace("\\", "/")
            bkp_res = subprocess.run(
                [bash, str(BACKUP_SCRIPT).replace("\\", "/"), "--out-dir", backup_unix],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            assert bkp_res.returncode == 0, bkp_res.stdout + bkp_res.stderr

            dumps = list(backup_out.glob("goon_pg_*.dump"))
            assert len(dumps) == 1
            dump_file = dumps[0]
            sha_file = pathlib.Path(f"{dump_file}.sha256")
            assert sha_file.exists()

            dump_unix = str(dump_file).replace("\\", "/")

            # Safety guard 1: Refuse production-looking URL without --i-know-this-is-prod
            prod_guard = subprocess.run(
                [
                    bash,
                    str(RESTORE_SCRIPT).replace("\\", "/"),
                    dump_unix,
                    "postgresql://user:pass@prod-db.catalyst.internal:5432/goon_prod",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert prod_guard.returncode != 0
            assert "--i-know-this-is-prod" in prod_guard.stderr

            # Safety guard 2: Refuse corrupted/tampered .sha256 checksum
            orig_sha_text = sha_file.read_text(encoding="utf-8")
            try:
                sha_file.write_text("0" * 64 + "  tampered.dump\n", encoding="utf-8")
                bad_sha = subprocess.run(
                    [bash, str(RESTORE_SCRIPT).replace("\\", "/"), dump_unix, dst_url],
                    cwd=str(REPO_ROOT),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                assert bad_sha.returncode != 0
                assert "SHA-256 mismatch" in bad_sha.stderr
            finally:
                sha_file.write_text(orig_sha_text, encoding="utf-8")

            # Happy path: Restore into fresh empty goon_restore_target DB
            rst_res = subprocess.run(
                [bash, str(RESTORE_SCRIPT).replace("\\", "/"), dump_unix, dst_url],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            assert rst_res.returncode == 0, rst_res.stdout + rst_res.stderr
            assert "PASS: SHA-256 verified" in rst_res.stdout
            assert "users: 3 row(s)" in rst_res.stdout
            assert "students: 2 row(s)" in rst_res.stdout
            assert "attendance_records: 2 row(s)" in rst_res.stdout
            assert "class_sessions: 1 row(s)" in rst_res.stdout
            assert "PASS: All restore verification & integrity checks succeeded" in rst_res.stdout

            # Cross-verify target row counts directly via SQLAlchemy
            dst_engine = create_engine(dst_url)
            try:
                with dst_engine.connect() as conn:
                    dst_counts = {
                        t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar_one()
                        for t in ("users", "students", "attendance_records", "class_sessions")
                    }
                assert dst_counts == src_counts
            finally:
                dst_engine.dispose()


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_restore_db_guard_flags_local_remote_staging_and_prod():
    bash = _find_git_bash()
    assert bash is not None

    with tempfile.TemporaryDirectory(prefix="goon_restore_guards_") as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        dump_file = tmp_path / "sample.dump"
        dump_file.write_bytes(b"PGDMP-SYNTHETIC")
        import hashlib

        digest = hashlib.sha256(dump_file.read_bytes()).hexdigest()
        (tmp_path / "sample.dump.sha256").write_text(f"{digest}  sample.dump\n", encoding="utf-8")

        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        (bin_dir / "pg_restore").write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        (bin_dir / "psql").write_text(
            "#!/usr/bin/env bash\n"
            "sql=$(cat)\n"
            "if echo \"$sql\" | grep -q 'orphan_'; then\n"
            "  printf 'orphan_students_user_id|0\\norphan_attendance_student_id|0\\norphan_attendance_session_id|0\\n'\n"
            "else\n"
            "  printf 'users|1\\nstudents|1\\nattendance_records|1\\nclass_sessions|1\\n'\n"
            "fi\n",
            encoding="utf-8",
        )
        os.chmod(bin_dir / "pg_restore", 0o755)
        os.chmod(bin_dir / "psql", 0o755)

        env = os.environ.copy()
        env["MSYS_NO_PATHCONV"] = "1"
        env["ENVIRONMENT"] = "staging"
        env["PATH"] = f"{str(bin_dir).replace(os.sep, '/')}:{env.get('PATH', '')}"

        dump_unix = str(dump_file).replace("\\", "/")

        def _run(*args: str, extra_env: dict[str, str] | None = None):
            run_env = env.copy()
            if extra_env:
                run_env.update(extra_env)
            return subprocess.run(
                [bash, str(RESTORE_SCRIPT).replace("\\", "/"), *args],
                cwd=str(REPO_ROOT),
                env=run_env,
                capture_output=True,
                text=True,
                timeout=30,
            )

        # 1. Local target allowed by default
        res_local = _run(dump_unix, "postgresql://u:p@127.0.0.1:5432/goon_local")
        assert res_local.returncode == 0, res_local.stdout + res_local.stderr

        # 2. Remote non-prod refused by default
        res_remote_default = _run(dump_unix, "postgresql://u:p@staging-db.internal:5432/goon_staging")
        assert res_remote_default.returncode == 3
        assert "--allow-remote-nonprod" in res_remote_default.stderr

        # 3. Remote non-prod allowed with --allow-remote-nonprod
        res_remote_ok = _run("--allow-remote-nonprod", dump_unix, "postgresql://u:p@staging-db.internal:5432/goon_staging")
        assert res_remote_ok.returncode == 0, res_remote_ok.stdout + res_remote_ok.stderr

        # 4. Prod-looking URL refused even with --allow-remote-nonprod
        for prod_url in (
            "postgresql://u:p@prod-db.internal:5432/goon_staging",
            "postgresql://u:p@db.internal:5432/goon_prod",
            "postgresql://u:p@my.catalyst.internal:5432/goon_staging",
        ):
            res_prod_blocked = _run("--allow-remote-nonprod", dump_unix, prod_url)
            assert res_prod_blocked.returncode == 3
            assert "--i-know-this-is-prod" in res_prod_blocked.stderr

        # 5. ENVIRONMENT=production refused even for staging URL + --allow-remote-nonprod
        res_env_prod_blocked = _run(
            "--allow-remote-nonprod",
            dump_unix,
            "postgresql://u:p@staging-db.internal:5432/goon_staging",
            extra_env={"ENVIRONMENT": "production"},
        )
        assert res_env_prod_blocked.returncode == 3
        assert "--i-know-this-is-prod" in res_env_prod_blocked.stderr

        # 6. Explicit --i-know-this-is-prod allows prod target
        res_prod_ok = _run(
            "--i-know-this-is-prod",
            dump_unix,
            "postgresql://u:p@prod-db.catalyst.internal:5432/goon_prod",
        )
        assert res_prod_ok.returncode == 0, res_prod_ok.stdout + res_prod_ok.stderr
