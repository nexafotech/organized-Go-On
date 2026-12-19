with open('app/engines/attendance_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

target1 = """        if is_yesterday:
            if has_records or (session and session.status == SessionStatus.COMPLETED):"""

replacement1 = """        # Check holiday exemption
        from app.services.holiday_service import HolidayService
        class_dept = None
        if entry.assignment and entry.assignment.class_section:
            class_dept = getattr(entry.assignment.class_section, 'department', None)
        is_holiday, holiday = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=date_str,
            department=class_dept,
            period_number=entry.period.period_number if entry.period else None,
        )

        if is_holiday:
            status_str = 'HOLIDAY_EXEMPT'
            can_mark = False
            lock_reason = f'Holiday Declared: {holiday.title} (Attendance Exempt)'
        elif is_yesterday:
            if has_records or (session and session.status == SessionStatus.COMPLETED):"""

assert target1 in content, 'target1 not found'
content = content.replace(target1, replacement1, 1)

target2 = """    # 2. Check for existing active or completed session for this timetable entry and date"""

replacement2 = """    # Holiday exemption check
    from app.services.holiday_service import HolidayService
    check_entry = db.query(TimetableEntry).filter(TimetableEntry.id == tt_entry_id).first()
    if check_entry:
        c_dept = check_entry.assignment.class_section.department if check_entry.assignment and check_entry.assignment.class_section else None
        p_num = check_entry.period.period_number if check_entry.period else None
        is_exempt, h_obj = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=date_str,
            department=c_dept,
            period_number=p_num,
        )
        if is_exempt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot start session: '{h_obj.title}' is an active holiday for this session."
            )

    # 2. Check for existing active or completed session for this timetable entry and date"""

assert target2 in content, 'target2 not found'
content = content.replace(target2, replacement2, 1)

with open('app/engines/attendance_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Successfully patched attendance_engine.py with Holiday protections.')
