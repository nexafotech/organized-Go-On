"""Non-destructive SQLite -> PostgreSQL migration tool for GO-ON (SEC-002).

Features:
- Never modifies or deletes the source SQLite database (opened read-only URI).
- Supports --dry-run (counts rows & prints migration plan only).
- Creates schema on target PostgreSQL using SQLAlchemy Base.metadata.create_all().
- Copies rows in foreign-key dependency order inside batches.
- Resets PostgreSQL SERIAL/IDENTITY sequences after copy.
- Verifies exact row-count parity for every table at the end.

Usage:
    python scripts/migrate_sqlite_to_postgres.py --source ./backup.db --target postgresql://user:pass@host:5432/goon --dry-run
    python scripts/migrate_sqlite_to_postgres.py --source ./backup.db --target postgresql://user:pass@host:5432/goon
"""
import argparse
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate GO-ON data from SQLite to PostgreSQL")
    parser.add_argument("--source", required=True, help="Path to SQLite backup file (read-only)")
    parser.add_argument("--target", required=True, help="Target PostgreSQL SQLAlchemy URL")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--dry-run", action="store_true", help="Inspect and report counts only")
    args = parser.parse_args()

    src_path = Path(args.source).resolve()
    if not src_path.is_file():
        print(f"[ERROR] Source SQLite file not found: {src_path}")
        return 1
    if not args.target.startswith(("postgresql://", "postgresql+psycopg2://", "postgresql+psycopg://")):
        print("[ERROR] Target URL must be a PostgreSQL URL.")
        return 1

    src_engine = create_engine(f"sqlite:///file:{src_path.as_posix()}?mode=ro&uri=true")
    src_insp = inspect(src_engine)
    src_tables = src_insp.get_table_names()

    print(f"[INFO] Source SQLite: {src_path.name} ({len(src_tables)} tables)")
    src_counts = {}
    with src_engine.connect() as sc:
        for t in sorted(src_tables):
            cnt = sc.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar() or 0
            src_counts[t] = cnt
            print(f"  - {t}: {cnt} rows")

    if args.dry_run:
        print("[DRY-RUN] No data written to target PostgreSQL.")
        return 0

    # Initialize target schema from authoritative SQLAlchemy metadata
    import app.models  # noqa: F401
    from app.core.database import Base

    tgt_engine = create_engine(args.target, pool_pre_ping=True)
    Base.metadata.create_all(bind=tgt_engine)

    # Order tables safely by foreign keys via SQLAlchemy metadata
    ordered_tables = [t for t in Base.metadata.sorted_tables if t.name in src_tables]

    with src_engine.connect() as sc, tgt_engine.begin() as tc:
        for tbl in ordered_tables:
            tname = tbl.name
            tgt_cols = {c.name for c in tbl.columns}
            src_cols = [c["name"] for c in src_insp.get_columns(tname) if c["name"] in tgt_cols]
            if not src_cols:
                continue
            cols_sql = ", ".join(f'"{c}"' for c in src_cols)
            rows = sc.execute(text(f'SELECT {cols_sql} FROM "{tname}"')).mappings().all()
            if not rows:
                continue
            for i in range(0, len(rows), args.batch_size):
                batch = [dict(r) for r in rows[i : i + args.batch_size]]
                tc.execute(tbl.insert(), batch)
            # Reset PostgreSQL sequence for integer primary key `id` if present
            if "id" in src_cols:
                try:
                    tc.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('\"{tname}\"', 'id'), "
                            f"COALESCE((SELECT MAX(id) FROM \"{tname}\"), 1), true)"
                        )
                    )
                except Exception as seq_exc:
                    print(f"  [WARN] Sequence reset skipped for {tname}: {seq_exc}")

    # Verify exact row-count parity
    mismatches = 0
    with tgt_engine.connect() as tc:
        print("\n[VERIFY] Row count comparison (SQLite -> PostgreSQL):")
        for tbl in ordered_tables:
            tname = tbl.name
            t_cnt = tc.execute(text(f'SELECT COUNT(*) FROM "{tname}"')).scalar() or 0
            s_cnt = src_counts.get(tname, 0)
            ok = "OK" if t_cnt == s_cnt else "MISMATCH"
            if t_cnt != s_cnt:
                mismatches += 1
            print(f"  [{ok}] {tname}: {s_cnt} -> {t_cnt}")

    if mismatches:
        print(f"[FAIL] {mismatches} table count mismatch(es). DO NOT switch production DATABASE_URL!")
        return 1
    print("[PASS] 100% row-count parity verified. Safe to run scripts/verify_prod_readiness.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
