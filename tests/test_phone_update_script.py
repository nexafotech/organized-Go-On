"""Tests for scripts/phone_update_test.sh (dry-run & stubbed adb)."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "phone_update_test.sh"


def _find_git_bash() -> str | None:
    for c in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if c and os.path.isfile(c):
            return c
    return None


def test_phone_update_script_no_device_switches_to_dry_run(tmp_path: Path):
    bash_exe = _find_git_bash()
    if not bash_exe:
        pytest.skip("bash not available")

    fake_adb = tmp_path / "adb"
    fake_adb.write_text("#!/usr/bin/env bash\necho 'List of devices attached'\nexit 0\n", encoding="utf-8")
    os.chmod(fake_adb, 0o755)

    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"
    env["ADB_BIN"] = fake_adb.as_posix()
    env["API_HOST"] = "api.example.invalid"

    res = subprocess.run(
        [bash_exe, SCRIPT_PATH.as_posix()],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    assert "switching to DRY-RUN echo mode" in res.stdout
    assert "[DRY-RUN]" in res.stdout
    assert "install -r" in res.stdout
    assert "Secure connection failed" in res.stdout
    assert "GO-ON PHONE UPDATE TEST SUMMARY" in res.stdout
    assert "MANDATORY FINAL PHONE SETTINGS RESET CHECKLIST" in res.stdout
    assert "reverse --remove-all" in res.stdout


def test_phone_update_script_stub_adb_full_pass_and_reset_on_failure(tmp_path: Path):
    bash_exe = _find_git_bash()
    if not bash_exe:
        pytest.skip("bash not available")

    old_apk = tmp_path / "old.apk"
    new_apk = tmp_path / "new.apk"
    old_apk.write_bytes(b"PK\x03\x04OLD")
    new_apk.write_bytes(b"PK\x03\x04NEW")

    fake_adb = tmp_path / "adb"
    fake_adb.write_text(
        "#!/usr/bin/env bash\n"
        "if [[ \"$1\" == \"devices\" ]]; then\n"
        "  echo 'List of devices attached'\n"
        "  echo 'FAKESERIAL123 device product:test'\n"
        "  exit 0\n"
        "fi\n"
        "echo \"FAKE_ADB_CALL: $*\"\n"
        "exit 0\n",
        encoding="utf-8",
    )
    os.chmod(fake_adb, 0o755)

    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"
    env["ADB_BIN"] = fake_adb.as_posix()
    env["OLD_APK"] = old_apk.as_posix()
    env["NEW_APK"] = new_apk.as_posix()
    env["API_HOST"] = "api.example.invalid"

    res_ok = subprocess.run(
        [bash_exe, SCRIPT_PATH.as_posix(), "--non-interactive"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res_ok.returncode == 0, res_ok.stdout + res_ok.stderr
    assert "FAKE_ADB_CALL: install -r" in res_ok.stdout
    assert "| 6. Proxy SPKI pin-fail check               | PASS       |" in res_ok.stdout
    assert "MANDATORY FINAL PHONE SETTINGS RESET CHECKLIST" in res_ok.stdout

    # Now simulate failing on step 2 (user enters 'n') and verify reset checklist STILL runs
    res_fail = subprocess.run(
        [bash_exe, SCRIPT_PATH.as_posix()],
        cwd=str(REPO_ROOT),
        env=env,
        input="n\n",
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res_fail.returncode != 0
    assert "| 2. Manual login (no hardcoded creds)       | FAIL       |" in res_fail.stdout
    assert "MANDATORY FINAL PHONE SETTINGS RESET CHECKLIST" in res_fail.stdout
