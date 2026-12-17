import sqlite3
import json

def main():
    con = sqlite3.connect('attendance_system.db')
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    rows = cur.execute("""
        SELECT cs.id, cs.timetable_entry_id, cs.date, cs.status, cs.faculty_id, cs.submitted_by_faculty_id,
               cs.created_at, cs.first_submitted_at, cs.start_timestamp, cs.end_timestamp,
               te.period_id, te.day_of_week, fa.class_id, fa.subject_id,
               f_sched.full_name as sched_fac, f_subm.full_name as subm_fac
        FROM class_sessions cs
        LEFT JOIN timetable_entries te ON cs.timetable_entry_id = te.id
        LEFT JOIN faculty_assignments fa ON te.assignment_id = fa.id
        LEFT JOIN faculty f_sched ON cs.faculty_id = f_sched.id
        LEFT JOIN faculty f_subm ON cs.submitted_by_faculty_id = f_subm.id
        WHERE cs.date = '2026-10-23' AND te.period_id = 1 AND fa.class_id = 4
        ORDER BY cs.id
    """).fetchall()

    print(f"=== SESSIONS FOR 2026-10-23, PERIOD 1, CLASS 4: TOTAL {len(rows)} ===")
    for r in rows:
        att_cnt = cur.execute("SELECT COUNT(*) FROM attendance_records WHERE session_id = ?", (r['id'],)).fetchone()[0]
        audits = cur.execute("SELECT COUNT(*) FROM attendance_audit_history WHERE session_id = ?", (r['id'],)).fetchone()[0]
        print(f"Session #{r['id']:3d} | Status: {r['status']:9s} | AttRecords: {att_cnt:2d} | Audits: {audits:2d} | Created: {r['created_at']} | FirstSub: {r['first_submitted_at']} | Sched: {r['sched_fac']} | Subm: {r['subm_fac']}")

if __name__ == '__main__':
    main()
