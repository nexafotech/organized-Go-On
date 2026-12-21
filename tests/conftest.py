import atexit as _atexit
import os as _os
import pathlib as _pathlib
import shutil as _shutil
import tempfile as _tempfile
import pytest as _pytest

# Isolate development simulation strictly to automated pytest runs
_os.environ["ALLOW_NOTIFICATION_SIMULATION"] = "true"

# Test-only fast bcrypt option (NEVER used in production code paths).
# Dramatically speeds up bulk-import onboarding test fixtures when GOON_TEST_FAST_BCRYPT=1.
if _os.environ.get("GOON_TEST_FAST_BCRYPT") == "1":
    import bcrypt as _bcrypt
    _orig_gensalt = _bcrypt.gensalt
    def _fast_gensalt(rounds: int = 12, prefix: bytes = b"2b") -> bytes:
        return _orig_gensalt(rounds=4, prefix=prefix)
    _bcrypt.gensalt = _fast_gensalt

_REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_TEMP_ROOT = _os.path.realpath(_tempfile.gettempdir())


def _validate_temp_db_path(url: str) -> None:
    low = (url or "").lower()
    if "attendance_system.db" in low:
        raise RuntimeError(f"REFUSED: pytest cannot use protected DB ({url})")
    if low.startswith("sqlite:///"):
        raw_path = url[len("sqlite:///"):]
        resolved = _os.path.realpath(raw_path)
        tmp_db_dir = _os.path.realpath(_os.path.join(_REPO_ROOT, "tmp_db"))
        if not (resolved.startswith(_TEMP_ROOT) or resolved.startswith(tmp_db_dir)):
            raise RuntimeError(f"REFUSED: pytest DB must be temporary, got {resolved}")


_PYTEST_DB_DIR = _tempfile.mkdtemp(prefix="goon_pytest_db_")
_PYTEST_DB_PATH = _os.path.join(_PYTEST_DB_DIR, "synthetic_pytest.sqlite")
_PYTEST_BASELINE_PATH = _os.path.join(_PYTEST_DB_DIR, "synthetic_baseline.sqlite")

if _os.environ.get("GOON_PYTEST_KEEP_LIVE_DB") and _os.environ.get("DATABASE_URL"):
    _validate_temp_db_path(_os.environ["DATABASE_URL"])
else:
    _os.environ["DATABASE_URL"] = f"sqlite:///{_PYTEST_DB_PATH.replace(chr(92), '/')}"

_validate_temp_db_path(_os.environ["DATABASE_URL"])


def _seed_synthetic_database() -> None:
    from app.core.database import engine, SessionLocal, init_db
    from app.core.security import get_password_hash
    from app.models.user import User, UserRole, Faculty
    from app.models.student import Student
    from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
    from app.models.policy import AttendancePolicy

    init_db(bind_engine=engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return

        pw_hash = get_password_hash("SyntheticTest#2026")
        admin = User(username="admin", email="admin@synthetic.local", hashed_password=pw_hash, role=UserRole.ADMIN, is_active=True, session_token="")
        principal = User(username="principal01", email="principal01@synthetic.local", hashed_password=pw_hash, role=UserRole.PRINCIPAL, is_active=True, session_token="")
        hod_u = User(username="hod01", email="hod01@synthetic.local", hashed_password=pw_hash, role=UserRole.HOD, is_active=True, session_token="")
        fac1_u = User(username="fac01", email="fac01@synthetic.local", hashed_password=pw_hash, role=UserRole.FACULTY, is_active=True, session_token="")
        fac2_u = User(username="fac02", email="fac02@synthetic.local", hashed_password=pw_hash, role=UserRole.FACULTY, is_active=True, session_token="")
        db.add_all([admin, principal, hod_u, fac1_u, fac2_u])
        db.flush()

        hod_f = Faculty(user_id=hod_u.id, employee_id="SYN-HOD01", full_name="Synthetic HOD", department="CSE")
        fac1 = Faculty(user_id=fac1_u.id, employee_id="SYN-FAC01", full_name="Synthetic Faculty 1", department="CSE")
        fac2 = Faculty(user_id=fac2_u.id, employee_id="SYN-FAC02", full_name="Synthetic Faculty 2", department="CSE")
        db.add_all([hod_f, fac1, fac2])

        cls = ClassSection(name="SYN-CSE-3A", grade_level="Year 3", academic_year="2026-2027")
        db.add(cls)
        db.flush()

        for i in range(1, 7):
            su = User(username=f"syn00{i}", email=f"syn00{i}@synthetic.local", hashed_password=pw_hash, role=UserRole.STUDENT, is_active=True, session_token="")
            db.add(su)
            db.flush()
            db.add(Student(user_id=su.id, roll_number=f"SYN00{i}", full_name=f"Synthetic Student {i}", class_id=cls.id, department="CSE", semester="Semester 5"))

        subj1 = Subject(code="SYN101", name="Synthetic Networks")
        subj2 = Subject(code="SYN102", name="Synthetic Databases")
        p1 = Period(period_number=1, name="Period 1", start_time="08:00", end_time="08:55")
        p2 = Period(period_number=2, name="Period 2", start_time="09:00", end_time="09:55")
        db.add_all([subj1, subj2, p1, p2])
        db.flush()

        a1 = FacultyAssignment(faculty_id=fac1.id, subject_id=subj1.id, class_id=cls.id)
        a2 = FacultyAssignment(faculty_id=fac2.id, subject_id=subj2.id, class_id=cls.id)
        db.add_all([a1, a2])
        db.flush()

        for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"):
            db.add(TimetableEntry(day_of_week=day, period_id=p1.id, assignment_id=a1.id, room="Lab-1"))
            db.add(TimetableEntry(day_of_week=day, period_id=p2.id, assignment_id=a2.id, room="Lab-2"))

        db.add(AttendancePolicy(is_active=True))
        db.commit()
    finally:
        db.close()

    try:
        engine.dispose()
    except Exception:
        pass
    db_file = _os.environ["DATABASE_URL"].replace("sqlite:///", "")
    if _os.path.exists(db_file):
        _shutil.copy2(db_file, _PYTEST_BASELINE_PATH)


_seed_synthetic_database()


@_pytest.fixture
def tmp_path():
    with _tempfile.TemporaryDirectory() as td:
        yield _pathlib.Path(td)


class SafeTempPathFactory:
    def mktemp(self, basename, numbered=True):
        td = _tempfile.mkdtemp(prefix=basename)
        return _pathlib.Path(td)


@_pytest.fixture(scope="session")
def tmp_path_factory():
    return SafeTempPathFactory()


def _cleanup_pytest_db_dir():
    try:
        from app.core.database import engine as _eng
        _eng.dispose()
    except Exception:
        pass
    _shutil.rmtree(_PYTEST_DB_DIR, ignore_errors=True)


_atexit.register(_cleanup_pytest_db_dir)


def _reset_postgres_synthetic_database() -> None:
    """Truncate all public tables with RESTART IDENTITY CASCADE and re-seed synthetic fixtures.

    Active only when DATABASE_URL is PostgreSQL and GOON_PYTEST_RESET_PG=1, so populated
    institutional/copy databases are never touched accidentally.
    """
    url = (_os.environ.get("DATABASE_URL") or "").lower()
    if not url.startswith("postgresql") or _os.environ.get("GOON_PYTEST_RESET_PG") != "1":
        return
    from sqlalchemy import text as _text
    from app.core.database import Base as _Base, engine as _eng

    _eng.dispose()
    table_names = [t.name for t in _Base.metadata.sorted_tables]
    if table_names:
        with _eng.connect().execution_options(isolation_level="AUTOCOMMIT") as admin_conn:
            admin_conn.execute(
                _text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = current_database() AND pid <> pg_backend_pid()"
                )
            )
        quoted = ", ".join(f'"{name}"' for name in table_names)
        with _eng.begin() as conn:
            conn.execute(_text("SET LOCAL lock_timeout = '5s'"))
            conn.execute(_text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE"))
    _seed_synthetic_database()


@_pytest.fixture(scope="module", autouse=True)
def _restore_db_after_destructive_legacy_modules(request):
    _reset_postgres_synthetic_database()
    yield
    fspath_norm = str(getattr(request.node, "fspath", "")).replace("\\", "/")
    if any(
        name in fspath_norm
        for name in (
            "tests/legacy/test_milestone1.py",
            "tests/legacy/test_end_to_end.py",
            "tests/legacy/test_classroom_benchmark.py",
        )
    ):
        try:
            from app.core.database import engine as _eng
            _eng.dispose()
        except Exception:
            pass
        db_file = _os.environ["DATABASE_URL"].replace("sqlite:///", "")
        if _os.path.exists(_PYTEST_BASELINE_PATH) and db_file:
            _shutil.copy2(_PYTEST_BASELINE_PATH, db_file)
