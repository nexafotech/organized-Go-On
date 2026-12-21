"""Fixture-based tests for scripts/release_preflight.py (zero real secrets)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "release_preflight.py"


def _git(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _init_fixture_repo(tmp_path: Path) -> dict[str, Path]:
    """Create a complete clean fixture repository + external artifacts that pass all non-live gates."""
    repo = tmp_path / "repo"
    ext = tmp_path / "external_secrets"
    repo.mkdir()
    ext.mkdir()

    # Git config
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "qa-fixture@example.invalid")
    _git(repo, "config", "user.name", "QA Fixture")

    # Version files matching 2.3.2+44
    (repo / "mobile").mkdir(parents=True)
    (repo / "mobile" / "pubspec.yaml").write_text(
        'name: attendance_marker_mobile\nversion: 2.3.2+44\n',
        encoding="utf-8",
    )
    (repo / "app" / "core").mkdir(parents=True)
    (repo / "app" / "core" / "config.py").write_text(
        'class Settings:\n    VERSION: str = "2.3.2"\n',
        encoding="utf-8",
    )
    (repo / "client").mkdir(parents=True)
    (repo / "client" / "version.json").write_text(
        json.dumps({"app_name": "attendance_marker_mobile", "version": "2.3.2", "build_number": "44"}),
        encoding="utf-8",
    )

    # Copy real pin checker and secret hook for hook/live tests
    (repo / "scripts" / "hooks").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "scripts" / "check_pins_live.sh", repo / "scripts" / "check_pins_live.sh")
    shutil.copy2(REPO_ROOT / "scripts" / "hooks" / "pre-commit-secrets.sh", repo / "scripts" / "hooks" / "pre-commit-secrets.sh")
    hook_target = repo / ".git" / "hooks" / "pre-commit"
    shutil.copy2(repo / "scripts" / "hooks" / "pre-commit-secrets.sh", hook_target)
    if os.name != "nt":
        os.chmod(hook_target, 0o755)

    # Docs: signed-off SECRET_ROTATION_LOG.md & CATALYST_CONFIRMATION.md
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "SECRET_ROTATION_LOG.md").write_text(
        "# Secret Rotation Log\n\n"
        "| Item | Date (YYYY-MM-DD) | Completed By | Status |\n"
        "|---|---|---|---|\n"
        "| SECRET_KEY | 2026-12-20 | Owner QA | ROTATED |\n",
        encoding="utf-8",
    )
    (repo / "docs" / "CATALYST_CONFIRMATION.md").write_text(
        "# Catalyst TLS Confirmation\n\n"
        "Reply Date: 2026-12-20\n\n"
        "## Support Response\n"
        "Custom domain uses our uploaded TLS certificate and leaf key remains pinned until manual renewal.\n",
        encoding="utf-8",
    )

    # Ignore backups + build artifacts + test stubs so git status stays clean
    (repo / ".gitignore").write_text(
        "backups/\nmobile/build/\n*.apk\nstub_bin/\n",
        encoding="utf-8",
    )

    # DB backup + sha256 inside gitignored backups/
    backups_dir = repo / "backups"
    backups_dir.mkdir()
    backup_file = backups_dir / "synth_20261220.sql"
    backup_bytes = b"-- synthetic sql dump\nSELECT 1;\n"
    backup_file.write_bytes(backup_bytes)
    backup_sha = hashlib.sha256(backup_bytes).hexdigest()
    (backups_dir / "synth_20261220.sql.sha256").write_text(
        f"{backup_sha}  synth_20261220.sql\n",
        encoding="utf-8",
    )

    # APK file + stub apksigner outside repo (never Android Debug)
    apk_file = repo / "mobile" / "build" / "app" / "outputs" / "flutter-apk" / "app-release.apk"
    apk_file.parent.mkdir(parents=True)
    apk_file.write_bytes(b"PK\x03\x04FAKE_APK_ARCHIVE")

    apksigner_stub = ext / ("apksigner.bat" if os.name == "nt" else "apksigner.sh")
    if os.name == "nt":
        apksigner_stub.write_text(
            "@echo off\r\n"
            "echo Verifies\r\n"
            "echo Signer #1 certificate DN: CN=Go-On Institutional, O=College, C=IN\r\n"
            "exit /b 0\r\n",
            encoding="utf-8",
        )
    else:
        apksigner_stub.write_text(
            "#!/usr/bin/env bash\n"
            "echo 'Verifies'\n"
            "echo 'Signer #1 certificate DN: CN=Go-On Institutional, O=College, C=IN'\n"
            "exit 0\n",
            encoding="utf-8",
        )
        os.chmod(apksigner_stub, 0o755)

    # External keystore & key.properties with sentinel secret strings (must never be printed)
    ks_file = ext / "goon-release.jks"
    ks_file.write_bytes(b"SYNTHETIC_KEYSTORE_DO_NOT_PRINT_SECRET_SENTINEL")
    kp_file = ext / "key.properties"
    kp_file.write_text(
        "storePassword=TOP_SECRET_STORE_PASS_SENTINEL\n"
        "keyPassword=TOP_SECRET_KEY_PASS_SENTINEL\n"
        "keyAlias=goon_release\n"
        f"storeFile={ks_file.as_posix()}\n",
        encoding="utf-8",
    )

    # Initial commit so HEAD SHA exists, then write TEST_REPORT referencing commit, commit again & tag v2.3.2
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "fixture base")
    base_sha = _git(repo, "rev-parse", "HEAD")

    report_dir = repo / "release_artifacts" / "v2.3.2"
    report_dir.mkdir(parents=True)
    report_file = report_dir / "TEST_REPORT.md"
    # We'll commit TEST_REPORT.md, get final sha, or reference both parent & amend? Wait: easiest is deterministic commit, wait:
    # A commit's own SHA changes when a tracked file inside it changes; in TEST_REPORT workflow TEST_REPORT references the tested code commit OR HEAD before report commit?
    # Wait: if TEST_REPORT.md is created inside the tagged commit or references the commit before, let's check both:
    # Actually if TEST_REPORT is committed for commit X, once committed its SHA is Y != X unless TEST_REPORT lives untracked OR references parent/head!
    # Wait: if TEST_REPORT must reference "current commit" AND Git tree must be clean on tag:
    # In real git workflow, if TEST_REPORT.md is tracked and committed at commit Y, it cannot literally contain Y's full SHA-1/SHA-256 hash inside Y itself!
    # Wait — what a CRITICAL insight to catch right now in tests!
    return {
        "repo": repo,
        "ext": ext,
        "ks": ks_file,
        "kp": kp_file,
        "apk": apk_file,
        "apksigner": apksigner_stub,
        "backup": backup_file,
        "report_file": report_file,
        "base_sha": Path(base_sha),
    }


def _finalize_repo_with_report(fix: dict[str, Path], failures: int = 0) -> None:
    """Commit TEST_REPORT referencing code commit and tag v2.3.2 cleanly."""
    repo = fix["repo"]
    code_sha = _git(repo, "rev-parse", "HEAD")
    fix["report_file"].parent.mkdir(parents=True, exist_ok=True)
    fix["report_file"].write_text(
        f"# GO-ON v2.3.2 Test Report\n\n"
        f"- **Tested Commit:** `{code_sha[:7]}`\n"
        f"- **Failures across all suites:** **`{failures}` failures**\n",
        encoding="utf-8",
    )
    _git(repo, "add", str(fix["report_file"].relative_to(repo)))
    _git(repo, "commit", "-m", "docs: add TEST_REPORT")
    _git(repo, "tag", "v2.3.2")


def _run_preflight_cli(fix: dict[str, Path], extra_args: list[str] | None = None, env_override: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.update(
        {
            "GOON_KEYSTORE_PATH": str(fix["ks"]),
            "GOON_KEY_PROPERTIES": str(fix["kp"]),
            "APKSIGNER_PATH": str(fix["apksigner"]),
            "MSYS_NO_PATHCONV": "1",
        }
    )
    if env_override:
        env.update(env_override)
    cmd = [sys.executable, str(SCRIPT_PATH), "--repo-root", str(fix["repo"])]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=30)


def _start_tls_server(certfile: str, keyfile: str):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile=certfile, keyfile=keyfile)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    port = srv.getsockname()[1]
    stop = threading.Event()

    def _worker():
        while not stop.is_set():
            try:
                srv.settimeout(0.25)
                conn, _ = srv.accept()
                try:
                    with ctx.wrap_socket(conn, server_side=True) as tls:
                        tls.settimeout(0.5)
                        try:
                            tls.recv(64)
                        except OSError:
                            pass
                except OSError:
                    pass
                finally:
                    conn.close()
            except socket.timeout:
                continue
            except OSError:
                break

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return port, stop, srv, t


def test_preflight_go_happy_path_skips_pins_without_live(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode == 0, f"Expected GO (0), got {res.returncode}:\n{res.stdout}\n{res.stderr}"
    assert "[SKIP] Pins:" in res.stdout
    assert "VERDICT: GO" in res.stdout
    # Never leak fake secret values from keystore / key.properties
    combined = res.stdout + res.stderr
    assert "TOP_SECRET_STORE_PASS_SENTINEL" not in combined
    assert "TOP_SECRET_KEY_PASS_SENTINEL" not in combined
    assert "SYNTHETIC_KEYSTORE_DO_NOT_PRINT_SECRET_SENTINEL" not in combined
    for gate in ("Git", "Version", "Keystore", "Secrets", "DB", "Rotation", "Catalyst", "Tests", "APK"):
        assert f"[PASS] {gate}:" in res.stdout


def test_preflight_git_dirty_and_missing_tag_fail(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    # Missing tag fails
    _git(fix["repo"], "tag", "-d", "v2.3.2")
    res_notag = _run_preflight_cli(fix)
    assert res_notag.returncode != 0
    assert "[FAIL] Git:" in res_notag.stdout
    assert "VERDICT: NO-GO" in res_notag.stdout

    # Dirty tree fails even when tag exists
    _git(fix["repo"], "tag", "v2.3.2")
    (fix["repo"] / "uncommitted.txt").write_text("dirty", encoding="utf-8")
    res_dirty = _run_preflight_cli(fix)
    assert res_dirty.returncode != 0
    assert "[FAIL] Git:" in res_dirty.stdout
    assert "VERDICT: NO-GO" in res_dirty.stdout

    # Removing stray untracked file and having only audit_report_v2/ passes (and flags it)
    (fix["repo"] / "uncommitted.txt").unlink()
    (fix["repo"] / "audit_report_v2").mkdir()
    (fix["repo"] / "audit_report_v2" / "notes.txt").write_text("archive", encoding="utf-8")
    res_audit_dir = _run_preflight_cli(fix)
    assert res_audit_dir.returncode == 0, res_audit_dir.stdout
    assert "[PASS] Git:" in res_audit_dir.stdout
    assert "audit_report_v2/" in res_audit_dir.stdout

    # Adding another real untracked file alongside audit_report_v2/ still fails
    (fix["repo"] / "real_stray.txt").write_text("stray", encoding="utf-8")
    res_both = _run_preflight_cli(fix)
    assert res_both.returncode != 0
    assert "[FAIL] Git:" in res_both.stdout


def test_preflight_version_mismatch_fails(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    (fix["repo"] / "client" / "version.json").write_text(
        json.dumps({"app_name": "attendance_marker_mobile", "version": "2.3.1", "build_number": "43"}),
        encoding="utf-8",
    )
    _git(fix["repo"], "add", "client/version.json")
    _git(fix["repo"], "commit", "-m", "mismatch client version")
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Version:" in res.stdout
    assert "VERDICT: NO-GO" in res.stdout


def test_preflight_pins_live_pass_and_fail(tmp_path: Path):
    openssl = shutil.which("openssl") or (
        r"C:\Program Files\Git\usr\bin\openssl.exe"
        if os.path.isfile(r"C:\Program Files\Git\usr\bin\openssl.exe")
        else None
    )
    if not openssl:
        pytest.skip("openssl not installed")

    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    cert_dir = tmp_path / "tls"
    cert_dir.mkdir()
    keyfile = cert_dir / "key.pem"
    certfile = cert_dir / "cert.pem"
    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"
    subprocess.run(
        [
            openssl, "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", str(keyfile), "-out", str(certfile),
            "-days", "60", "-nodes", "-subj", "/CN=localhost",
        ],
        check=True, capture_output=True, text=True, env=env,
    )
    pub = subprocess.run([openssl, "x509", "-pubkey", "-noout", "-in", str(certfile)], check=True, capture_output=True, env=env)
    der = subprocess.run([openssl, "pkey", "-pubin", "-outform", "der"], input=pub.stdout, check=True, capture_output=True, env=env)
    import base64 as _b64
    b64 = _b64.b64encode(hashlib.sha256(der.stdout).digest()).decode("ascii")
    backup_pin = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    port, stop, srv, th = _start_tls_server(str(certfile), str(keyfile))
    try:
        res_ok = _run_preflight_cli(
            fix,
            extra_args=["--live"],
            env_override={
                "GOON_PROD_HOST": f"127.0.0.1:{port}",
                "GOON_SPKI_PINS": f"sha256/{b64},sha256/{backup_pin}",
            },
        )
        assert res_ok.returncode == 0, res_ok.stdout + res_ok.stderr
        assert "[PASS] Pins:" in res_ok.stdout
        assert "VERDICT: GO" in res_ok.stdout

        res_bad = _run_preflight_cli(
            fix,
            extra_args=["--live"],
            env_override={
                "GOON_PROD_HOST": f"127.0.0.1:{port}",
                "GOON_SPKI_PINS": "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=,sha256/CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC=",
            },
        )
        assert res_bad.returncode != 0
        assert "[FAIL] Pins:" in res_bad.stdout
        assert "VERDICT: NO-GO" in res_bad.stdout
    finally:
        stop.set()
        srv.close()
        th.join(timeout=2)


def test_preflight_keystore_inside_repo_or_missing_fails(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    inside_ks = fix["repo"] / "inside.jks"
    inside_ks.write_bytes(b"FAKE")
    (fix["repo"] / ".gitignore").write_text("backups/\nmobile/build/\n*.apk\nstub_bin/\ninside.jks\n", encoding="utf-8")

    res = _run_preflight_cli(fix, env_override={"GOON_KEYSTORE_PATH": str(inside_ks)})
    assert res.returncode != 0
    assert "[FAIL] Keystore:" in res.stdout

    res_missing = _run_preflight_cli(fix, env_override={"GOON_KEY_PROPERTIES": str(tmp_path / "nope.properties")})
    assert res_missing.returncode != 0
    assert "[FAIL] Keystore:" in res_missing.stdout


def test_preflight_secrets_hook_and_pattern_fail(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    # Track a synthetic secret file matching secret filename & PEM header
    (fix["repo"] / "leaky.pem").write_text("-----BEGIN PRIVATE KEY-----\nFAKE_BODY\n-----END PRIVATE KEY-----\n", encoding="utf-8")
    _git(fix["repo"], "add", "leaky.pem")
    # Commit with --no-verify since pre-commit hook blocks it
    _git(fix["repo"], "commit", "--no-verify", "-m", "add tracked secret")
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Secrets:" in res.stdout

    # Missing hook also fails, and still runs tracked-file scan
    (fix["repo"] / ".git" / "hooks" / "pre-commit").unlink()
    res_nohook = _run_preflight_cli(fix)
    assert res_nohook.returncode != 0
    assert "[FAIL] Secrets:" in res_nohook.stdout
    assert "leaky.pem" in res_nohook.stdout


def test_preflight_secrets_scans_content_even_without_hook(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    (fix["repo"] / ".git" / "hooks" / "pre-commit").unlink()

    # Plant a synthetic fake secret inside a non-secret code path
    planted = fix["repo"] / "app" / "planted_secret.py"
    planted.parent.mkdir(parents=True, exist_ok=True)
    planted.write_text(
        'FAKE_API_KEY = "AIzaSyPlantedFakeTestSecretKey1234567890"\n',
        encoding="utf-8",
    )
    _git(fix["repo"], "add", "app/planted_secret.py")
    _git(fix["repo"], "commit", "-m", "add file with planted fake key")
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Secrets:" in res.stdout
    assert "tracked secret match(es):" in res.stdout
    assert "app/planted_secret.py [google-api-key]" in res.stdout


def test_preflight_public_firebase_allowlist_and_non_allowlisted_secret_fail(tmp_path: Path):
    pass_root = tmp_path / "allowlist_pass"
    pass_root.mkdir()
    fix_ok = _init_fixture_repo(pass_root)
    # Allowlisted public Firebase client configs with AIza... keys pass the Secrets gate.
    allowlisted_files = {
        "mobile/android/app/google-services.json": '{"api_key": [{"current_key": "AIzaSyPublicAndroidClientTestKey123456789"}]}\n',
        "mobile/ios/Runner/GoogleService-Info.plist": "<string>AIzaSyPublicIosClientTestKey123456789012</string>\n",
        "client/firebase-messaging-sw.js": 'const firebaseConfig = { apiKey: "AIzaSyPublicWebClientTestKey123456789012" };\n',
    }
    for rel, content in allowlisted_files.items():
        target = fix_ok["repo"] / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        _git(fix_ok["repo"], "add", rel)
    _git(fix_ok["repo"], "commit", "--no-verify", "-m", "add allowlisted public firebase configs")
    _finalize_repo_with_report(fix_ok, failures=0)

    res_ok = _run_preflight_cli(fix_ok)
    assert res_ok.returncode == 0, res_ok.stdout
    assert "[PASS] Secrets:" in res_ok.stdout

    # Any non-allowlisted file containing a secret pattern must still fail even when allowlisted files exist.
    fail_root = tmp_path / "non_allowlist_fail"
    fail_root.mkdir()
    fix_fail = _init_fixture_repo(fail_root)
    for rel, content in allowlisted_files.items():
        target = fix_fail["repo"] / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        _git(fix_fail["repo"], "add", rel)
    non_allowlisted = fix_fail["repo"] / "app" / "unlisted_firebase.json"
    non_allowlisted.parent.mkdir(parents=True, exist_ok=True)
    non_allowlisted.write_text(
        '{"api_key": "AIzaSyUnlistedNonAllowlistedKey1234567890"}\n',
        encoding="utf-8",
    )
    _git(fix_fail["repo"], "add", "app/unlisted_firebase.json")
    _git(fix_fail["repo"], "commit", "--no-verify", "-m", "add allowlisted configs plus unlisted key")
    _finalize_repo_with_report(fix_fail, failures=0)

    res_fail = _run_preflight_cli(fix_fail)
    assert res_fail.returncode != 0
    assert "[FAIL] Secrets:" in res_fail.stdout
    assert "app/unlisted_firebase.json [google-api-key]" in res_fail.stdout


def test_preflight_db_sha256_mismatch_fails(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    sha_file = Path(f"{fix['backup']}.sha256")
    sha_file.write_text("0" * 64 + "  synth_20261220.sql\n", encoding="utf-8")

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] DB:" in res.stdout


def test_preflight_rotation_and_catalyst_pending_fail(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    (fix["repo"] / "docs" / "SECRET_ROTATION_LOG.md").write_text(
        "| Item | Date | By | Status |\n|---|---|---|---|\n| SECRET_KEY | YYYY-MM-DD | PENDING | PENDING |\n",
        encoding="utf-8",
    )
    (fix["repo"] / "docs" / "CATALYST_CONFIRMATION.md").write_text(
        "Reply Date: PENDING\n\n<PASTE REPLY>\n",
        encoding="utf-8",
    )
    _git(fix["repo"], "add", "docs/")
    _git(fix["repo"], "commit", "-m", "reset docs to pending")
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Rotation:" in res.stdout
    assert "[FAIL] Catalyst:" in res.stdout


def test_preflight_tests_nonzero_or_stale_fail(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=2)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Tests:" in res.stdout

    # Now make a new code commit without updating TEST_REPORT
    (fix["repo"] / "app" / "core" / "extra.py").write_text("x = 1\n", encoding="utf-8")
    _git(fix["repo"], "add", "app/core/extra.py")
    _git(fix["repo"], "commit", "-m", "code change without fresh report")
    _git(fix["repo"], "tag", "-f", "v2.3.2")

    res_stale = _run_preflight_cli(fix)
    assert res_stale.returncode != 0
    assert "[FAIL] Tests:" in res_stale.stdout


def test_preflight_apk_missing_or_debug_signer_fails(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    _finalize_repo_with_report(fix, failures=0)

    # Missing APK must FAIL (never silent skip)
    fix["apk"].unlink()
    res_missing = _run_preflight_cli(fix)
    assert res_missing.returncode != 0
    assert "[FAIL] APK:" in res_missing.stdout

    # Recreate APK, make apksigner stub report CN=Android Debug -> FAIL
    fix["apk"].write_bytes(b"PK\x03\x04FAKE_APK_ARCHIVE")
    debug_stub = fix["ext"] / ("apksigner_dbg.bat" if os.name == "nt" else "apksigner_dbg.sh")
    if os.name == "nt":
        debug_stub.write_text(
            "@echo off\r\necho Verifies\r\necho Signer #1 certificate DN: CN=Android Debug, O=Android, C=US\r\nexit /b 0\r\n",
            encoding="utf-8",
        )
    else:
        debug_stub.write_text(
            "#!/usr/bin/env bash\necho 'Verifies'\necho 'Signer #1 certificate DN: CN=Android Debug, O=Android, C=US'\nexit 0\n",
            encoding="utf-8",
        )
        os.chmod(debug_stub, 0o755)

    res_dbg = _run_preflight_cli(fix, env_override={"APKSIGNER_PATH": str(debug_stub)})
    assert res_dbg.returncode != 0
    assert "[FAIL] APK:" in res_dbg.stdout


def test_preflight_secrets_catches_hardcoded_credential_in_publish_script(tmp_path: Path):
    fix = _init_fixture_repo(tmp_path)
    pub_script = fix["repo"] / "scripts" / "publish_release_live.py"
    pub_script.write_text(
        "import requests\n"
        "requests.post('https://example.invalid/login', json={'username': 'admin', 'password': 'LeakedLiteralValue99'})\n",
        encoding="utf-8",
    )
    _git(fix["repo"], "add", "scripts/publish_release_live.py")
    _git(fix["repo"], "commit", "--no-verify", "-m", "add hardcoded password in publish script")
    _finalize_repo_with_report(fix, failures=0)

    res = _run_preflight_cli(fix)
    assert res.returncode != 0
    assert "[FAIL] Secrets:" in res.stdout
    assert "scripts/publish_release_live.py [hardcoded-credential-literal]" in res.stdout
    assert "LeakedLiteralValue99" not in (res.stdout + res.stderr)
