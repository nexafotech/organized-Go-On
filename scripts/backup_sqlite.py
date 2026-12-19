"""GO-ON Safe Online SQLite Backup Utility.

Uses SQLite's online backup API (`sqlite3.Connection.backup`) while opening the
source database strictly read-only (`?mode=ro`). Never modifies the source DB.
Writes a timestamped backup copy and a companion `.sha256` file containing the
SHA-256 digest and exact byte size, then verifies the backup passes
`PRAGMA integrity_check`.

Usage:
    python scripts/backup_sqlite.py <db_path> [--output-dir <dir>]
"""
import argparse
import hashlib
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple


def compute_sha256_and_size(file_path: Path) -> Tuple[str, int]:
    """Return (hex_sha256, byte_size) for the given file."""
    hasher = hashlib.sha256()
    total_bytes = 0
    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
            total_bytes += len(chunk)
    return hasher.hexdigest(), total_bytes


def verify_sqlite_integrity(db_path: Path) -> Tuple[bool, str]:
    """Open `db_path` read-only and run `PRAGMA integrity_check`."""
    ro_uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    conn = sqlite3.connect(ro_uri, uri=True)
    try:
        rows = conn.execute("PRAGMA integrity_check").fetchall()
        result = "; ".join(str(r[0]) for r in rows) if rows else "empty"
        return (len(rows) == 1 and str(rows[0][0]).strip().lower() == "ok"), result
    finally:
        conn.close()


def backup_sqlite(db_path: Path, output_dir: Optional[Path] = None) -> Tuple[Path, Path, str, int]:
    """Create a verified online SQLite backup copy + `.sha256` file.

    Returns (backup_path, sha_path, sha256_hex, size_bytes).
    """
    src = db_path.resolve()
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"Source database does not exist: {src}")

    dest_dir = (output_dir.resolve() if output_dir else (src.parent / "backups"))
    dest_dir.mkdir(parents=True, exist_ok=True)
    if dest_dir == src.parent and src.name.startswith("attendance_system"):
        raise ValueError("Refusing to write backup alongside live DB with matching stem; pass a backups directory.")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")
    candidate = dest_dir / f"{src.stem}_backup_{stamp}{src.suffix or '.db'}"
    counter = 1
    while candidate.exists() or Path(f"{candidate}.sha256").exists():
        candidate = dest_dir / f"{src.stem}_backup_{stamp}_{counter}{src.suffix or '.db'}"
        counter += 1

    src_uri = f"file:{src.as_posix()}?mode=ro"
    tmp_dest = candidate.with_suffix(candidate.suffix + ".tmp")
    src_conn = sqlite3.connect(src_uri, uri=True, timeout=15.0)
    dst_conn = sqlite3.connect(str(tmp_dest))
    try:
        with dst_conn:
            src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    os.replace(tmp_dest, candidate)

    ok_integrity, detail = verify_sqlite_integrity(candidate)
    if not ok_integrity:
        raise RuntimeError(f"Backup failed PRAGMA integrity_check: {detail}")

    sha_hex, byte_size = compute_sha256_and_size(candidate)
    sha_path = Path(f"{candidate}.sha256")
    sha_path.write_text(f"{sha_hex}  {candidate.name}  # size={byte_size}\n", encoding="utf-8")
    return candidate, sha_path, sha_hex, byte_size


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Safe online SQLite backup with SHA-256 and integrity verification.")
    parser.add_argument("db_path", help="Path to the source SQLite database file (opened read-only).")
    parser.add_argument("--output-dir", "-o", default="", help="Destination directory (default: <db_dir>/backups).")
    args = parser.parse_args(argv)

    try:
        out_dir = Path(args.output_dir) if args.output_dir else None
        backup_path, sha_path, sha_hex, byte_size = backup_sqlite(Path(args.db_path), out_dir)
    except Exception as exc:
        print(f"[FAIL] Backup failed: {exc}", file=sys.stderr)
        return 1

    print(f"[PASS] Backup created: {backup_path}")
    print(f"[PASS] SHA-256 file:   {sha_path}")
    print(f"[PASS] Size (bytes):   {byte_size}")
    print(f"[PASS] SHA-256:        {sha_hex}")
    print("[PASS] Integrity:      ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
