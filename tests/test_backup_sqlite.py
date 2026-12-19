"""Unit tests for scripts/backup_sqlite.py (synthetic SQLite DB only)."""
import hashlib
import sqlite3
from pathlib import Path

from scripts.backup_sqlite import (
    backup_sqlite,
    compute_sha256_and_size,
    main as backup_main,
    verify_sqlite_integrity,
)


def _create_synthetic_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    try:
        conn.execute("CREATE TABLE syn_attendance (id INTEGER PRIMARY KEY, code TEXT, status TEXT)")
        conn.executemany(
            "INSERT INTO syn_attendance (code, status) VALUES (?, ?)",
            [("SYN001", "PRESENT"), ("SYN002", "ABSENT"), ("SYN003", "OD")],
        )
        conn.commit()
    finally:
        conn.close()


def test_backup_sqlite_preserves_source_and_verifies_sha_and_integrity(tmp_path: Path):
    src_db = tmp_path / "synthetic_source.db"
    _create_synthetic_db(src_db)
    before_sha, before_size = compute_sha256_and_size(src_db)
    before_mtime_ns = src_db.stat().st_mtime_ns

    out_dir = tmp_path / "backups"
    backup_path, sha_path, sha_hex, byte_size = backup_sqlite(src_db, out_dir)

    assert backup_path.is_file()
    assert sha_path.is_file()
    assert backup_path.parent == out_dir

    # Source DB must be untouched
    after_sha, after_size = compute_sha256_and_size(src_db)
    assert (after_sha, after_size) == (before_sha, before_size)
    assert src_db.stat().st_mtime_ns == before_mtime_ns

    # Backup integrity + rows + .sha256 sidecar match
    ok_integrity, detail = verify_sqlite_integrity(backup_path)
    assert ok_integrity, detail
    b_sha, b_size = compute_sha256_and_size(backup_path)
    assert b_sha == sha_hex
    assert b_size == byte_size

    sha_text = sha_path.read_text(encoding="utf-8")
    assert sha_hex in sha_text
    assert backup_path.name in sha_text
    assert f"size={byte_size}" in sha_text

    conn = sqlite3.connect(f"file:{backup_path.as_posix()}?mode=ro", uri=True)
    try:
        count = conn.execute("SELECT COUNT(*) FROM syn_attendance").fetchone()[0]
        assert count == 3
    finally:
        conn.close()


def test_backup_sqlite_cli_exit_codes(tmp_path: Path):
    src_db = tmp_path / "syn_cli.db"
    _create_synthetic_db(src_db)
    out_dir = tmp_path / "cli_backups"

    assert backup_main([str(src_db), "--output-dir", str(out_dir)]) == 0
    assert len(list(out_dir.glob("syn_cli_backup_*.db"))) == 1
    assert len(list(out_dir.glob("syn_cli_backup_*.sha256"))) == 1

    # Missing source returns non-zero
    assert backup_main([str(tmp_path / "does_not_exist.db"), "--output-dir", str(out_dir)]) == 1
