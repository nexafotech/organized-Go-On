import os
import tempfile
import pathlib
import pytest

# Isolate development simulation strictly to automated pytest runs
os.environ["ALLOW_NOTIFICATION_SIMULATION"] = "true"

@pytest.fixture
def tmp_path():
    with tempfile.TemporaryDirectory() as td:
        yield pathlib.Path(td)

class SafeTempPathFactory:
    def mktemp(self, basename, numbered=True):
        td = tempfile.mkdtemp(prefix=basename)
        return pathlib.Path(td)

@pytest.fixture(scope="session")
def tmp_path_factory():
    return SafeTempPathFactory()


# =============================================================================
# Isolated Temporary SQLite DB for Pytest Runs
# Protects e:\originalam\attendance_system.db from drop_all() / test mutations.
# =============================================================================
import atexit as _atexit
import os as _os
import shutil as _shutil
import tempfile as _tempfile
import pytest as _pytest

_REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_LIVE_DB_PATH = _os.path.join(_REPO_ROOT, "attendance_system.db")
_PYTEST_DB_DIR = _tempfile.mkdtemp(prefix="goon_pytest_db_")
_PYTEST_DB_PATH = _os.path.join(_PYTEST_DB_DIR, "test_attendance_system.db")
_PYTEST_BASELINE_PATH = _os.path.join(_PYTEST_DB_DIR, "baseline_attendance_system.db")

if not _os.environ.get("GOON_PYTEST_KEEP_LIVE_DB"):
    if _os.path.exists(_LIVE_DB_PATH):
        _shutil.copy2(_LIVE_DB_PATH, _PYTEST_DB_PATH)
        _shutil.copy2(_LIVE_DB_PATH, _PYTEST_BASELINE_PATH)
    _os.environ["DATABASE_URL"] = f"sqlite:///{_PYTEST_DB_PATH.replace(chr(92), '/')}"


def _cleanup_pytest_db_dir():
    try:
        from app.core.database import engine as _eng
        _eng.dispose()
    except Exception:
        pass
    _shutil.rmtree(_PYTEST_DB_DIR, ignore_errors=True)


_atexit.register(_cleanup_pytest_db_dir)


@_pytest.fixture(scope="module", autouse=True)
def _restore_db_after_destructive_legacy_modules(request):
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
        if _os.path.exists(_PYTEST_BASELINE_PATH):
            _shutil.copy2(_PYTEST_BASELINE_PATH, _PYTEST_DB_PATH)
