import re

path = 'app/api/admin_faculty_accountability.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add _is_better_session
helper_func = '''

def _is_better_session(candidate, current):
    """
    Selects the authoritative session when multiple sessions exist for the same slot.
    Prioritizes:
    1. Highest non-zero attendance record count
    2. COMPLETED status over ACTIVE/SCHEDULED/CANCELLED
    3. Non-cancelled over CANCELLED
    4. Latest submission or creation timestamp
    """
    if current is None:
        return True
    c_recs = len(candidate.attendance_records or [])
    cur_recs = len(current.attendance_records or [])
    if c_recs != cur_recs:
        return c_recs > cur_recs
    if candidate.status == SessionStatus.COMPLETED and current.status != SessionStatus.COMPLETED:
        return True
    if current.status == SessionStatus.COMPLETED and candidate.status != SessionStatus.COMPLETED:
        return False
    if candidate.status != SessionStatus.CANCELLED and current.status == SessionStatus.CANCELLED:
        return True
    if candidate.status == SessionStatus.CANCELLED and current.status != SessionStatus.CANCELLED:
        return False
    c_time = candidate.first_submitted_at or candidate.created_at
    cur_time = current.first_submitted_at or current.created_at
    if c_time and cur_time:
        return c_time > cur_time
    return False
'''

if '_is_better_session' not in content:
    pos = content.find('def _get_enrolled_counts')
    end_func = content.find('return {class_id: count for class_id, count in rows}\n', pos) + len('return {class_id: count for class_id, count in rows}\n')
    content = content[:end_func] + helper_func + content[end_func:]

# 2. Update get_accountability_overview session_map populating
old_overview_map = """    sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    for s in sessions:
        if s.timetable_entry_id:
            session_map[(s.timetable_entry_id, s.date)] = s"""

new_overview_map = """    sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    for s in sessions:
        if s.timetable_entry_id:
            key = (s.timetable_entry_id, s.date)
            if _is_better_session(s, session_map.get(key)):
                session_map[key] = s"""

if old_overview_map in content:
    content = content.replace(old_overview_map, new_overview_map, 1)

# 3. Update get_accountability_register session_map populating
old_register_map = """    actual_sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    for s in actual_sessions:
        if s.timetable_entry_id:
            session_map[(s.timetable_entry_id, s.date)] = s"""

new_register_map = """    actual_sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    for s in actual_sessions:
        if s.timetable_entry_id:
            key = (s.timetable_entry_id, s.date)
            if _is_better_session(s, session_map.get(key)):
                session_map[key] = s"""

if old_register_map in content:
    content = content.replace(old_register_map, new_register_map, 1)

# 4. Update Part B of get_accountability_register to prevent duplicate off-schedule slot pollution
old_part_b = """    # B. Process any sessions not captured in the scheduled day matrix (e.g. ad-hoc or off-schedule)
    captured_session_ids = {r["session_id"] for r in rows if r.get("session_id")}
    for sess in actual_sessions:
        if sess.id not in captured_session_ids:"""

new_part_b = """    # B. Process any sessions not captured in the scheduled day matrix (e.g. ad-hoc or off-schedule)
    captured_session_ids = {r["session_id"] for r in rows if r.get("session_id")}
    captured_slots = {(r["date"], r["class_id"], r["period_id"]) for r in rows if r.get("class_id") and r.get("period_id")}
    all_tt_entry_ids = {e.id for e in all_tt_entries}

    for sess in actual_sessions:
        if sess.id not in captured_session_ids:
            rec_count = len(sess.attendance_records or [])
            # Suppress unconducted dummy or cancelled test duplicates that have no records
            if rec_count == 0 and (sess.status == SessionStatus.CANCELLED or sess.timetable_entry_id in all_tt_entry_ids):
                continue

            tt = sess.timetable_entry
            assign = tt.assignment if tt else None
            class_sec = assign.class_section if assign else None
            period = tt.period if tt else None
            c_id = class_sec.id if class_sec else 0
            p_id = period.id if period else 0

            # Suppress duplicate off-schedule entries for an already represented slot
            slot_key = (sess.date, c_id, p_id)
            if c_id and p_id and slot_key in captured_slots:
                continue
            if c_id and p_id:
                captured_slots.add(slot_key)"""

if old_part_b in content:
    content = content.replace(old_part_b, new_part_b, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Patch applied to app/api/admin_faculty_accountability.py!")
