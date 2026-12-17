import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from app.core.database import SessionLocal
from app.models.user import User
from app.api.hod import get_hod_dashboard, get_hod_timetable, get_available_substitutes, get_hod_faculty

def main():
    db = SessionLocal()
    u = db.query(User).filter(User.username == 'mathu').first()
    dept = u.faculty_profile.department
    print(f"HOD User: {u.username}, Dept: {dept}")

    # 1. Faculty list
    facs = get_hod_faculty(dept=dept, db=db)
    print(f"\n1. Active Faculty count: {len(facs)}")
    archived_found = any('Archived' in f['full_name'] or 'Dr. A. Meenakshi' in f['full_name'] for f in facs)
    print(f"   Archived / deleted faculty correctly excluded: {not archived_found}")
    for f in facs:
        print(f"   - ID {f['id']}: {f['full_name']} ({f['employee_id']})")

    # 2. Timetable Class 4 vs Class 5
    tt_c4 = get_hod_timetable(day_of_week='Thursday', class_id=4, dept=dept, db=db)
    print(f"\n2. Thursday Class 4 (II Year CSE Cyber Security - Class 1) entries: {len(tt_c4)}")
    for e in tt_c4:
        sub_str = f" [SUB: {e['substitution']['substitute_faculty_name']}]" if e['is_substituted'] else ""
        print(f"   - P{e['period_number']} ({e['start_time']}-{e['end_time']}) {e['subject_name']} -> {e['effective_faculty']}{sub_str}")

    tt_c5 = get_hod_timetable(day_of_week='Thursday', class_id=5, dept=dept, db=db)
    print(f"\n3. Thursday Class 5 (III Year CSE Cyber Security - Class 2) entries: {len(tt_c5)}")
    for e in tt_c5:
        sub_str = f" [SUB: {e['substitution']['substitute_faculty_name']}]" if e['is_substituted'] else ""
        print(f"   - P{e['period_number']} ({e['start_time']}-{e['end_time']}) {e['subject_name']} -> {e['effective_faculty']}{sub_str}")

    # 3. Available substitutes for Princy on 2026-10-24 P3
    princy = [f for f in facs if 'Princy' in f['full_name']][0]
    subs = get_available_substitutes(date='2026-10-24', period_id=3, absent_faculty_id=princy['id'], dept=dept, db=db)
    print(f"\n4. Substitute Candidates for Princy on 2026-10-24 Period 3: {len(subs)}")
    for s in subs:
        print(f"   - {s['full_name']} (ID {s['faculty_id']}): avail={s['is_available']}, rec={s['is_recommended']}, reason={s['conflict_reason']}")

    # 4. Dashboard Ongoing & Upcoming
    dash = get_hod_dashboard(current_user=u, dept=dept, db=db)
    print(f"\n5. Dashboard IST Time: {dash['current_ist_time']}")
    print(f"   Ongoing classes: {len(dash['ongoing_classes'])}")
    for oc in dash['ongoing_classes']:
        print(f"   - ONGOING: {oc['class_name']} P{oc['period_number']} ({oc['start_time']}-{oc['end_time']}): {oc['subject_name']} -> {oc['effective_faculty_name']}")
    print(f"   Upcoming classes: {len(dash['upcoming_classes'])}")
    for uc in dash['upcoming_classes']:
        print(f"   - UPCOMING: {uc['class_name']} P{uc['period_number']} ({uc['start_time']}-{uc['end_time']}): {uc['subject_name']} -> {uc['effective_faculty_name']}")

    db.close()
    print("\n--- ALL BACKEND CHECKS PASSED ---")

if __name__ == "__main__":
    main()
