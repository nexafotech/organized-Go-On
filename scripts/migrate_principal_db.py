import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.database import engine, Base
from sqlalchemy import text
import app.models # load all models

with engine.connect() as conn:
    cols = [r[1] for r in conn.execute(text("PRAGMA table_info(support_tickets)")).fetchall()]
    print("Existing columns in support_tickets:", cols)
    if "creator_role" not in cols:
        print("Adding creator_role to support_tickets...")
        conn.execute(text("ALTER TABLE support_tickets ADD COLUMN creator_role VARCHAR(20) DEFAULT 'HOD'"))
        conn.commit()
    if "institution" not in cols:
        print("Adding institution to support_tickets...")
        conn.execute(text("ALTER TABLE support_tickets ADD COLUMN institution VARCHAR(100)"))
        conn.commit()

Base.metadata.create_all(bind=engine)

with engine.connect() as conn:
    tables = [r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()]
    print("Tables created. Contains principal_approval_requests:", "principal_approval_requests" in tables)
    print("Contains college_announcements:", "college_announcements" in tables)
    print("Contains principal_preferences:", "principal_preferences" in tables)
print("Database migration complete!")
