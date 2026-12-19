import sys

def main():
    with open('app/api/admin_sessions.py', 'r', encoding='utf-8') as f:
        content = f.read()

    target = """    if data.timetable_entry_id:
        tt = db.query(TimetableEntry).filter(TimetableEntry.id == data.timetable_entry_id).first()
        if not tt:
            raise HTTPException(status_code=404, detail=f"Timetable Entry ID {data.timetable_entry_id} not found")"""

    replacement = """    if data.timetable_entry_id:
        tt = db.query(TimetableEntry).filter(TimetableEntry.id == data.timetable_entry_id).first()
        if not tt:
            raise HTTPException(status_code=404, detail=f"Timetable Entry ID {data.timetable_entry_id} not found")
        existing = db.query(ClassSession).filter(
            ClassSession.timetable_entry_id == data.timetable_entry_id,
            ClassSession.date == data.date,
            ClassSession.status.in_([SessionStatus.ACTIVE, SessionStatus.COMPLETED])
        ).first()
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"A session (#{existing.id}, status={existing.status.value}) already exists for this timetable slot on {data.date}."
            )"""

    if target in content:
        content = content.replace(target, replacement)
        with open('app/api/admin_sessions.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("SUCCESS: admin_sessions.py patched with idempotency check.")
    else:
        print("ERROR: Target not found in admin_sessions.py")
        sys.exit(1)

if __name__ == '__main__':
    main()
