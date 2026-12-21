from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

_is_sqlite = "sqlite" in settings.DATABASE_URL
connect_args = {"check_same_thread": False} if _is_sqlite else {}
_engine_kwargs = {"connect_args": connect_args, "echo": False, "pool_pre_ping": True}
if not _is_sqlite:
    # Managed PostgreSQL / MySQL production pooling
    _engine_kwargs.update({"pool_size": 10, "max_overflow": 20, "pool_recycle": 1800})

engine = create_engine(settings.DATABASE_URL, **_engine_kwargs)

# Enable SQLite foreign key constraints and high-performance PRAGMAs
if "sqlite" in settings.DATABASE_URL:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        import os
        if os.name != "nt" or "catalyst" in os.environ.get("DATABASE_URL", "").lower():
            cursor.execute("PRAGMA journal_mode=DELETE")
        else:
            try:
                cursor.execute("PRAGMA journal_mode=WAL")
            except Exception:
                cursor.execute("PRAGMA journal_mode=DELETE")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db(bind_engine=engine):
    """
    Initializes the database schema and performs lightweight migrations
    for SQLite/Postgres to ensure schema consistency.
    """
    from sqlalchemy import text, inspect
    import app.models  # Ensure all model tables are attached to Base.metadata
    Base.metadata.create_all(bind=bind_engine)
    
    # Ensure performance indexes exist
    try:
        with bind_engine.connect() as conn:
            perf_indexes = [
                "CREATE INDEX IF NOT EXISTS ix_attendance_records_student_id ON attendance_records (student_id)",
                "CREATE INDEX IF NOT EXISTS ix_attendance_records_student_status ON attendance_records (student_id, status)",
                "CREATE INDEX IF NOT EXISTS ix_class_sessions_entry_date ON class_sessions (timetable_entry_id, date)",
                "CREATE INDEX IF NOT EXISTS ix_students_department ON students (department)",
                "CREATE INDEX IF NOT EXISTS ix_faculty_assignments_class_id ON faculty_assignments (class_id)",
                "CREATE INDEX IF NOT EXISTS ix_timetable_entries_assignment_id ON timetable_entries (assignment_id)",
                "CREATE INDEX IF NOT EXISTS ix_class_sessions_date_status ON class_sessions (date, status)",
                "CREATE INDEX IF NOT EXISTS ix_students_deleted_class ON students (is_deleted, class_id)",
                "CREATE INDEX IF NOT EXISTS ix_push_jobs_status_next ON push_delivery_jobs (status, next_attempt_at)",
                "CREATE INDEX IF NOT EXISTS ix_push_jobs_batch_id ON push_delivery_jobs (batch_id)",
            ]
            for idx_stmt in perf_indexes:
                conn.execute(text(idx_stmt))
            conn.commit()
    except Exception as e:
        print(f"[DB] Performance index initialization notice: {e}")
    
    # Check for missing columns in existing SQLite tables
    try:
        inspector = inspect(bind_engine)
        tables = inspector.get_table_names()
        if "timetable_entries" in tables:
            columns = [c["name"] for c in inspector.get_columns("timetable_entries")]
            if "room" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE timetable_entries ADD COLUMN room VARCHAR(50)"))
                    conn.commit()
        if "users" in tables:
            columns = [c["name"] for c in inspector.get_columns("users")]
            if "password_changed_at" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE users ADD COLUMN password_changed_at DATETIME"))
                    conn.commit()
            if "password_change_window_id" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE users ADD COLUMN password_change_window_id INTEGER"))
                    conn.commit()
            if "mfa_enabled" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE users ADD COLUMN mfa_enabled BOOLEAN DEFAULT 0 NOT NULL"))
                    conn.commit()
            if "totp_secret" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE users ADD COLUMN totp_secret VARCHAR(64)"))
                    conn.commit()
            if "mfa_recovery_codes" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE users ADD COLUMN mfa_recovery_codes VARCHAR(1000)"))
                    conn.commit()
        if "attendance_policies" in tables:
            with bind_engine.connect() as conn:
                conn.execute(text("UPDATE attendance_policies SET calculation_mode = 'RECORD_BASED' WHERE calculation_mode IS NULL OR calculation_mode NOT IN ('RECORD_BASED', 'IMPACT_BASED')"))
                conn.commit()
        if "class_sections" in tables:
            columns = [c["name"] for c in inspector.get_columns("class_sections")]
            if "class_advisor_id" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE class_sections ADD COLUMN class_advisor_id INTEGER REFERENCES faculty(id)"))
                    conn.commit()
        if "app_releases" in tables:
            columns = [col["name"] for col in inspector.get_columns("app_releases")]
            if "notification_devices_received" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE app_releases ADD COLUMN notification_devices_received INTEGER DEFAULT 0"))
                    conn.commit()
            if "notification_devices_opened" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE app_releases ADD COLUMN notification_devices_opened INTEGER DEFAULT 0"))
                    conn.commit()
        if "attendance_records" in tables:
            columns = [c["name"] for c in inspector.get_columns("attendance_records")]
            if "updated_at" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE attendance_records ADD COLUMN updated_at DATETIME"))
                    conn.commit()
            if "last_modified_by_user_id" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE attendance_records ADD COLUMN last_modified_by_user_id INTEGER REFERENCES users(id)"))
                    conn.commit()
        if "class_sessions" in tables:
            columns = [c["name"] for c in inspector.get_columns("class_sessions")]
            with bind_engine.connect() as conn:
                if "submitted_by_faculty_id" not in columns:
                    conn.execute(text("ALTER TABLE class_sessions ADD COLUMN submitted_by_faculty_id INTEGER REFERENCES faculty(id)"))
                if "first_submitted_at" not in columns:
                    conn.execute(text("ALTER TABLE class_sessions ADD COLUMN first_submitted_at DATETIME"))
                if "last_modified_by_user_id" not in columns:
                    conn.execute(text("ALTER TABLE class_sessions ADD COLUMN last_modified_by_user_id INTEGER REFERENCES users(id)"))
                if "last_modified_at" not in columns:
                    conn.execute(text("ALTER TABLE class_sessions ADD COLUMN last_modified_at DATETIME"))
                # Safe backfill of historical records: attribution defaults to session faculty_id and first_submitted_at to start_timestamp/created_at
                conn.execute(text("UPDATE class_sessions SET submitted_by_faculty_id = faculty_id WHERE submitted_by_faculty_id IS NULL AND faculty_id IS NOT NULL"))
                conn.execute(text("UPDATE class_sessions SET first_submitted_at = COALESCE(start_timestamp, created_at) WHERE first_submitted_at IS NULL"))
                conn.commit()
        if "periods" in tables:
            with bind_engine.connect() as conn:
                conn.execute(text("UPDATE periods SET start_time = '12:00', end_time = '12:50' WHERE period_number = 4 AND (start_time != '12:00' OR end_time != '12:50')"))
                conn.commit()
        if "notification_logs" in tables:
            columns = [c["name"] for c in inspector.get_columns("notification_logs")]
            if "is_read" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN is_read BOOLEAN DEFAULT 0 NOT NULL"))
                    conn.commit()
            if "read_at" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN read_at DATETIME"))
                    conn.commit()
            if "is_pinned" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN is_pinned BOOLEAN DEFAULT 0 NOT NULL"))
                    conn.commit()
            if "pinned_at" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN pinned_at DATETIME"))
                    conn.commit()
            if "is_deleted" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN is_deleted BOOLEAN DEFAULT 0 NOT NULL"))
                    conn.commit()
            if "deleted_at" not in columns:
                with bind_engine.connect() as conn:
                    conn.execute(text("ALTER TABLE notification_logs ADD COLUMN deleted_at DATETIME"))
                    conn.commit()
    except Exception as e:
        print(f"[DB] Schema migration check notice: {e}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
