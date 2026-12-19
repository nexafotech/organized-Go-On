import sqlite3

def main():
    con = sqlite3.connect('attendance_system.db')
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    print("=== SESSIONS ON 2026-10-23 ===")
    sessions = cur.execute("""
        SELECT cs.id, cs.timetable_entry_id, cs.faculty_id, cs.date, cs.status,
               cs.start_timestamp, cs.end_timestamp, cs.created_at,
               cs.submitted_by_faculty_id, cs.first_submitted_at,
               cs.last_modified_by_user_id, cs.last_modified_at,
               te.day_of_week, te.period_id, te.room,
               fa.class_id, fa.subject_id,
               c.name as class_name, s.name as subject_name,
               f_sched.full_name as sched_faculty_name,
               f_subm.full_name as subm_faculty_name
        FROM class_sessions cs
        LEFT JOIN timetable_entries te ON cs.timetable_entry_id = te.id
        LEFT JOIN faculty_assignments fa ON te.assignment_id = fa.id
        LEFT JOIN class_sections c ON fa.class_id = c.id
        LEFT JOIN subjects s ON fa.subject_id = s.id
        LEFT JOIN faculty f_sched ON cs.faculty_id = f_sched.id
        LEFT JOIN faculty f_subm ON cs.submitted_by_faculty_id = f_subm.id
        WHERE cs.date = '2026-10-23'
        ORDER BY te.period_id, cs.id
    """).fetchall()

    print(f"Total sessions on 2026-10-23: {len(sessions)}")
    for s in sessions:
        print(f"Session #{s['id']}: Period {s['period_id']} | Class: {s['class_name']} (id={s['class_id']}) | Subject: {s['subject_name']} (id={s['subject_id']}) | TT_Entry_ID: {s['timetable_entry_id']} | SchedFac: {s['sched_faculty_name']} (id={s['faculty_id']}) | SubmFac: {s['subm_faculty_name']} (id={s['submitted_by_faculty_id']}) | Status: {s['status']} | FirstSubmitted: {s['first_submitted_at']} | Created: {s['created_at']}")

    print("\n=== SESSIONS WITH DUPLICATE (date, timetable_entry_id) OR (date, class_id, period_id) ===")
    all_sessions = cur.execute("""
        SELECT cs.id, cs.date, te.period_id, fa.class_id, fa.subject_id, cs.faculty_id, cs.submitted_by_faculty_id,
               c.name as class_name, s.name as subject_name, f_sched.full_name as sched_fac, f_subm.full_name as subm_fac,
               cs.status, cs.first_submitted_at, cs.created_at
        FROM class_sessions cs
        LEFT JOIN timetable_entries te ON cs.timetable_entry_id = te.id
        LEFT JOIN faculty_assignments fa ON te.assignment_id = fa.id
        LEFT JOIN class_sections c ON fa.class_id = c.id
        LEFT JOIN subjects s ON fa.subject_id = s.id
        LEFT JOIN faculty f_sched ON cs.faculty_id = f_sched.id
        LEFT JOIN faculty f_subm ON cs.submitted_by_faculty_id = f_subm.id
        WHERE cs.date = '2026-10-23'
    """).fetchall()

    from collections import defaultdict
    by_slot = defaultdict(list)
    for row in all_sessions:
        key = (row['date'], row['class_id'], row['period_id'])
        by_slot[key].append(row)

    for slot, rows in by_slot.items():
        if len(rows) > 1:
            print(f"\n[DUPLICATE SLOT DETECTED] Date: {slot[0]}, ClassID: {slot[1]}, Period: {slot[2]} -> {len(rows)} sessions:")
            for r in rows:
                print(f"  Session #{r['id']}: Subj: {r['subject_name']} | Sched: {r['sched_fac']} | Subm: {r['subm_fac']} | Status: {r['status']} | Created: {r['created_at']}")

    print("\n=== FACULTY SUBSTITUTIONS IN DB ===")
    subs = cur.execute("""
        SELECT sub.*, 
               f_abs.full_name as abs_name,
               f_sub.full_name as sub_name,
               c.name as class_name,
               s.name as subject_name
        FROM faculty_substitutions sub
        LEFT JOIN faculty f_abs ON sub.absent_faculty_id = f_abs.id
        LEFT JOIN faculty f_sub ON sub.substitute_faculty_id = f_sub.id
        LEFT JOIN class_sections c ON sub.class_id = c.id
        LEFT JOIN subjects s ON sub.subject_id = s.id
    """).fetchall()
    print(f"Total substitutions in DB: {len(subs)}")
    for sub in subs:
        print(f"  Sub #{sub['id']}: Date: {sub['date']}, Period: {sub['period_id']}, Class: {sub['class_name']}, Subj: {sub['subject_name']} | Absent: {sub['abs_name']} (id={sub['absent_faculty_id']}) -> Sub: {sub['sub_name']} (id={sub['substitute_faculty_id']}) | Status: {sub['status']}, Reason: {sub['reason']}, Created: {sub['created_at']}")

if __name__ == '__main__':
    main()
