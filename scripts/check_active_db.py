"""Verify active database is an isolated throwaway SQLite file, never attendance_system.db."""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

db_url = os.environ.get("DATABASE_URL", "")
if "attendance_system.db" in db_url or not db_url:
    raise SystemExit(
        f"REFUSED: DATABASE_URL={db_url!r} must point to a non-protected throwaway sqlite file."
    )

from sqlalchemy import text
from app.core.database import engine

with engine.connect() as conn:
    rows = conn.execute(text("PRAGMA database_list")).fetchall()

print(f"DATABASE_URL={db_url}")
print(f"SQLALCHEMY_URL={engine.url}")
print(f"PRAGMA_DATABASE_LIST={rows}")
for _, _, file_path in rows:
    if file_path and os.path.basename(file_path).lower() == "attendance_system.db":
        raise SystemExit(f"REFUSED: SQLite opened protected DB {file_path}")
