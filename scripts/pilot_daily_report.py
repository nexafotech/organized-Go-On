"""GO-ON Department Pilot Daily Report (Read-Only, Aggregate Counts Only).

NEVER prints names, emails, phones, tokens, credentials, or raw log lines.

Environment variables:
  GOON_PILOT_DATABASE_URL   (preferred) or DATABASE_URL — SQLAlchemy DB URL (opened read-only for SQLite)
  GOON_PILOT_DEPARTMENT     (optional default for --department)
  GOON_PILOT_LOG_FILE       (optional default for --log-file)
  GOON_PILOT_SLOW_MS        (optional default latency threshold in ms, default: 2000)

Usage:
  python scripts/pilot_daily_report.py --department CSE --start-date 2026-12-20 --end-date 2026-12-20
  python scripts/pilot_daily_report.py --department CSE --start-date 2026-12-20 --end-date 2026-12-26 --log-file app.log --json
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Dict, Optional

from sqlalchemy import create_engine, func, or_, select

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.models.attendance import (  # noqa: E402
    AttendanceAuditHistory,
    AttendanceRecord,
    ClassSession,
    RecognitionSource,
    SessionStatus,
)
from app.models.audit import AuditLog  # noqa: E402
from app.models.user import Faculty  # noqa: E402

HTTP_5XX_RX = re.compile(r'\bHTTP/\d\.\d["\s]+(5\d{2})\b|status[=:\s]+(5\d{2})\b', re.I)
LOGIN_FAIL_RX = re.compile(r'(/api/v1/auth/login[^\n]*\b401\b|login_fail|invalid credentials)', re.I)
LATENCY_MS_RX = re.compile(r'\b(\d+(?:\.\d+)?)\s*ms\b', re.I)


def make_readonly_engine(db_url: str):
    if db_url.startswith("sqlite:///") and "mode=ro" not in db_url:
        raw_path = db_url[len("sqlite:///") :]
        ro_url = f"sqlite:///file:{raw_path}?mode=ro&uri=true"
        return create_engine(ro_url, pool_pre_ping=True)
    return create_engine(db_url, pool_pre_ping=True)


def scan_log_aggregates(log_path: Path, slow_ms: float, max_lines: int = 20000) -> Dict[str, Optional[int]]:
    if not log_path.exists() or not log_path.is_file():
        return {"lines_scanned": None, "log_login_failures": None, "http_5xx": None, "slow_endpoints": None}
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-max_lines:]
    login_fails = 0
    http_5xx = 0
    slow = 0
    for line in lines:
        if HTTP_5XX_RX.search(line):
            http_5xx += 1
        if LOGIN_FAIL_RX.search(line):
            login_fails += 1
        m = LATENCY_MS_RX.search(line)
        if m and float(m.group(1)) >= slow_ms:
            slow += 1
    return {
        "lines_scanned": len(lines),
        "log_login_failures": login_fails,
        "http_5xx": http_5xx,
        "slow_endpoints": slow,
    }


def generate_report(
    db_url: str,
    department: str,
    start_date: str,
    end_date: str,
    log_file: Optional[Path] = None,
    slow_ms: float = 2000.0,
) -> Dict:
    # Validate ISO dates early
    d_start = datetime.strptime(start_date, "%Y-%m-%d").date()
    d_end = datetime.strptime(end_date, "%Y-%m-%d").date()
    if d_end < d_start:
        raise ValueError("end_date must be >= start_date")
    ts_start = datetime.combine(d_start, time.min)
    ts_end = datetime.combine(d_end + timedelta(days=1), time.min)

    eng = make_readonly_engine(db_url)
    try:
        with eng.connect() as conn:
            dept_filter = func.lower(func.coalesce(Faculty.department, "")) == department.strip().lower()

            # Sessions in department & date range
            base_sess = (
                select(ClassSession.id)
                .join(Faculty, ClassSession.faculty_id == Faculty.id)
                .where(
                    dept_filter,
                    ClassSession.date >= start_date,
                    ClassSession.date <= end_date,
                )
            )
            sess_ids_sub = base_sess.subquery()

            sessions_created = conn.execute(
                select(func.count()).select_from(sess_ids_sub)
            ).scalar() or 0

            sessions_completed = conn.execute(
                select(func.count(ClassSession.id))
                .join(Faculty, ClassSession.faculty_id == Faculty.id)
                .where(
                    dept_filter,
                    ClassSession.date >= start_date,
                    ClassSession.date <= end_date,
                    ClassSession.status == SessionStatus.COMPLETED,
                )
            ).scalar() or 0

            attendance_submitted = conn.execute(
                select(func.count(ClassSession.id))
                .join(Faculty, ClassSession.faculty_id == Faculty.id)
                .where(
                    dept_filter,
                    ClassSession.date >= start_date,
                    ClassSession.date <= end_date,
                    or_(
                        ClassSession.first_submitted_at.is_not(None),
                        ClassSession.status == SessionStatus.COMPLETED,
                    ),
                )
            ).scalar() or 0

            # Sessions with at least 1 attendance record
            sessions_with_marks = conn.execute(
                select(func.count(func.distinct(AttendanceRecord.session_id))).where(
                    AttendanceRecord.session_id.in_(select(sess_ids_sub.c.id))
                )
            ).scalar() or 0
            sessions_with_zero_marks = max(0, sessions_created - sessions_with_marks)

            # Attendance source breakdown (aggregate only)
            src_rows = conn.execute(
                select(AttendanceRecord.recognized_via, func.count(AttendanceRecord.id))
                .where(AttendanceRecord.session_id.in_(select(sess_ids_sub.c.id)))
                .group_by(AttendanceRecord.recognized_via)
            ).all()
            src_counts: Dict[str, int] = {}
            for src, cnt in src_rows:
                key = src.value if hasattr(src, "value") else str(src)
                src_counts[key] = int(cnt)

            marked_batch_photo = src_counts.get(RecognitionSource.GROUP_PHOTO.value, 0)
            marked_live_camera = src_counts.get(RecognitionSource.LIVE_CAMERA.value, 0)
            marked_manual = src_counts.get(RecognitionSource.MANUAL.value, 0)
            marked_od_override = src_counts.get(RecognitionSource.OD_OVERRIDE.value, 0)
            total_records = sum(src_counts.values())

            # Overrides after submission (non-initial entries in AttendanceAuditHistory)
            overrides_after_submission = conn.execute(
                select(func.count(AttendanceAuditHistory.id)).where(
                    AttendanceAuditHistory.session_id.in_(select(sess_ids_sub.c.id)),
                    AttendanceAuditHistory.action != "INITIAL_SUBMISSION",
                )
            ).scalar() or 0

            # Login failure counts in AuditLog (system-wide aggregate in date window — no usernames printed)
            audit_login_failures = conn.execute(
                select(func.count(AuditLog.id)).where(
                    AuditLog.timestamp >= ts_start,
                    AuditLog.timestamp < ts_end,
                    or_(
                        func.upper(AuditLog.action).like("%LOGIN_FAIL%"),
                        func.upper(AuditLog.action).like("%FAILED_LOGIN%"),
                        func.upper(AuditLog.action).like("%AUTH_FAIL%"),
                    ),
                )
            ).scalar() or 0
    finally:
        eng.dispose()

    log_stats = (
        scan_log_aggregates(log_file, slow_ms=slow_ms)
        if log_file is not None
        else {"lines_scanned": None, "log_login_failures": None, "http_5xx": None, "slow_endpoints": None}
    )

    return {
        "department": department.strip(),
        "start_date": start_date,
        "end_date": end_date,
        "sessions_created": int(sessions_created),
        "sessions_completed": int(sessions_completed),
        "attendance_submitted": int(attendance_submitted),
        "sessions_with_zero_marks": int(sessions_with_zero_marks),
        "students_marked_total": int(total_records),
        "marked_by_batch_photo": int(marked_batch_photo),
        "marked_by_live_camera": int(marked_live_camera),
        "marked_by_manual": int(marked_manual),
        "marked_by_od_override": int(marked_od_override),
        "overrides_after_submission": int(overrides_after_submission),
        "login_failures_audit": int(audit_login_failures),
        "log_slow_threshold_ms": slow_ms,
        **log_stats,
    }


def format_report(data: Dict) -> str:
    lines = [
        "=== GO-ON Department Pilot Daily Report (Aggregate Only) ===",
        f"Department                 : {data['department']}",
        f"Date range                 : {data['start_date']} .. {data['end_date']}",
        f"Sessions created           : {data['sessions_created']}",
        f"Sessions completed         : {data['sessions_completed']}",
        f"Attendance submitted       : {data['attendance_submitted']}",
        f"Sessions with zero marks   : {data['sessions_with_zero_marks']}",
        f"Student marks total        : {data['students_marked_total']}",
        f"  - Batch photo (GROUP)    : {data['marked_by_batch_photo']}",
        f"  - Live camera            : {data['marked_by_live_camera']}",
        f"  - Manual                 : {data['marked_by_manual']}",
        f"  - OD override            : {data['marked_by_od_override']}",
        f"Overrides after submission : {data['overrides_after_submission']}",
        f"Login failures (AuditLog)  : {data['login_failures_audit']}",
    ]
    if data["lines_scanned"] is not None:
        lines.extend([
            f"Log lines scanned          : {data['lines_scanned']}",
            f"Log login failures (401)   : {data['log_login_failures']}",
            f"Log HTTP 5xx count         : {data['http_5xx']}",
            f"Log slow endpoints (>={int(data['log_slow_threshold_ms'])}ms): {data['slow_endpoints']}",
        ])
    else:
        lines.append("Log metrics                : (not supplied; pass --log-file to include 5xx/slow counts)")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="GO-ON Department Pilot Daily Report (read-only, aggregate only).")
    parser.add_argument("--department", default=os.getenv("GOON_PILOT_DEPARTMENT", ""), help="Department code/name.")
    parser.add_argument("--start-date", required=True, help="Start date YYYY-MM-DD.")
    parser.add_argument("--end-date", required=True, help="End date YYYY-MM-DD.")
    parser.add_argument("--log-file", default=os.getenv("GOON_PILOT_LOG_FILE", ""), help="Optional server log path.")
    parser.add_argument("--slow-ms", type=float, default=float(os.getenv("GOON_PILOT_SLOW_MS", "2000")), help="Slow endpoint threshold in ms.")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    db_url = (os.getenv("GOON_PILOT_DATABASE_URL") or os.getenv("DATABASE_URL") or "").strip()
    if not db_url:
        print("[ERROR] Missing GOON_PILOT_DATABASE_URL (or DATABASE_URL) environment variable.", file=sys.stderr)
        return 2
    if not args.department.strip():
        print("[ERROR] Missing --department (or GOON_PILOT_DEPARTMENT).", file=sys.stderr)
        return 2

    try:
        log_path = Path(args.log_file) if args.log_file.strip() else None
        data = generate_report(
            db_url=db_url,
            department=args.department,
            start_date=args.start_date,
            end_date=args.end_date,
            log_file=log_path,
            slow_ms=args.slow_ms,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(format_report(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
