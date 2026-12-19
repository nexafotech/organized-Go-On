"""Unit tests for scripts/preflight_local.py using synthetic Git repos and backups."""
import subprocess
from pathlib import Path

from scripts.backup_sqlite import compute_sha256_and_size
from scripts.preflight_local import main as preflight_main, run_preflight


def _init_synthetic_repo(root: Path) -> None:
    (root / "mobile" / "android" / "app").mkdir(parents=True)
    (root / "backups").mkdir(parents=True)
    (root / "mobile" / "pubspec.yaml").write_text("name: mobile_app\nversion: 2.3.1+43\n", encoding="utf-8")
    (root / "mobile" / "android" / "app" / "build.gradle.kts").write_text(
        'if (System.getenv("GOON_REQUIRE_RELEASE_SIGNING") == "true") { throw GradleException("missing") }\n',
        encoding="utf-8",
    )
    (root / ".gitignore").write_text("mobile/android/key.properties\nbackups/*.db\n", encoding="utf-8")

    subprocess.check_call(["git", "init", "-b", "release/v2.3.1-final-clean2"], cwd=str(root), stdout=subprocess.DEVNULL)
    subprocess.check_call(["git", "config", "user.email", "syn@example.com"], cwd=str(root))
    subprocess.check_call(["git", "config", "user.name", "Synthetic Test"], cwd=str(root))
    subprocess.check_call(["git", "add", "."], cwd=str(root))
    subprocess.check_call(["git", "commit", "-m", "init synthetic"], cwd=str(root), stdout=subprocess.DEVNULL)

    db_bak = root / "backups" / "syn_backup.db"
    db_bak.write_bytes(b"SQLite format 3\x00synthetic-payload")
    sha_hex, sz = compute_sha256_and_size(db_bak)
    (root / "backups" / "syn_backup.db.sha256").write_text(f"{sha_hex}  {db_bak.name}  # size={sz}\n", encoding="utf-8")


def test_preflight_passes_with_key_properties_and_valid_backup(tmp_path: Path, monkeypatch):
    _init_synthetic_repo(tmp_path)
    secret_pw = "ULTRA_SECRET_VALUE_DO_NOT_PRINT_12345"
    (tmp_path / "mobile" / "android" / "key.properties").write_text(
        f"storeFile=release.jks\nstorePassword={secret_pw}\nkeyAlias=goon\nkeyPassword={secret_pw}\n",
        encoding="utf-8",
    )
    for k in ("GOON_KEYSTORE_PATH", "GOON_KEYSTORE_PASSWORD", "GOON_KEYSTORE_ALIAS", "GOON_KEY_PASSWORD", "GOON_REQUIRE_RELEASE_SIGNING"):
        monkeypatch.delenv(k, raising=False)

    results, rc = run_preflight(tmp_path, expected_version="2.3.1+43")
    assert rc == 0, results
    joined = "\n".join(f"{n}:{s}:{d}" for n, s, d in results)
    assert secret_pw not in joined


def test_preflight_accepts_env_keystore_and_never_prints_values(tmp_path: Path, monkeypatch, capsys):
    _init_synthetic_repo(tmp_path)
    sentinel = "ENV_SECRET_SENTINEL_998877"
    monkeypatch.setenv("GOON_KEYSTORE_PATH", str(tmp_path / "fake.jks"))
    monkeypatch.setenv("GOON_KEYSTORE_PASSWORD", sentinel)
    monkeypatch.setenv("GOON_KEYSTORE_ALIAS", "goon_alias")
    monkeypatch.setenv("GOON_KEY_PASSWORD", sentinel)
    monkeypatch.setenv("GOON_REQUIRE_RELEASE_SIGNING", "true")

    rc = preflight_main(["--repo-root", str(tmp_path), "--expected-version", "2.3.1+43"])
    captured = capsys.readouterr()
    assert rc == 0, captured.out
    assert sentinel not in captured.out
    assert "GOON_KEYSTORE_PATH" in captured.out


def test_preflight_fails_on_dirty_repo_bad_version_sha_mismatch_secret_or_missing_signing(tmp_path: Path, monkeypatch):
    _init_synthetic_repo(tmp_path)
    for k in ("GOON_KEYSTORE_PATH", "GOON_KEYSTORE_PASSWORD", "GOON_KEYSTORE_ALIAS", "GOON_KEY_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GOON_REQUIRE_RELEASE_SIGNING", "true")

    # Tamper backup SHA
    (tmp_path / "backups" / "syn_backup.db.sha256").write_text("0" * 64 + "  syn_backup.db  # size=1\n", encoding="utf-8")
    # Dirty tracked pubspec version
    (tmp_path / "mobile" / "pubspec.yaml").write_text("name: mobile_app\nversion: 1.0.0+1\n", encoding="utf-8")
    # Stage a tracked secret file
    (tmp_path / "bad.keystore").write_bytes(b"fake-keystore")
    subprocess.check_call(["git", "add", "-f", "bad.keystore"], cwd=str(tmp_path))

    results, rc = run_preflight(tmp_path, expected_version="2.3.1+43")
    assert rc == 1
    by_name = {n: s for n, s, _ in results}
    assert by_name["TRACKED_FILES_CLEAN"] == "FAIL"
    assert by_name["PUBSPEC_VERSION"] == "FAIL"
    assert by_name["RELEASE_SIGNING_CONFIG"] == "FAIL"
    assert by_name["GOON_REQUIRE_RELEASE_SIGNING"] == "FAIL"
    assert by_name["NO_TRACKED_SECRETS"] == "FAIL"
    assert by_name["BACKUP_SHA256"] == "FAIL"
