with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    c = f.read()

old = """    # If date is not supplied, default to today's IST date so substitutions are visible
    eff_date = date or get_ist_now().strftime("%Y-%m-%d")

    # Lookup active substitutions for effective date
    active_subs_by_period_class: Dict[str, FacultySubstitution] = {}
    subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.department == dept,
            FacultySubstitution.date == eff_date,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    for s in subs:
        key = f"{s.period_id}_{s.class_id}"
        active_subs_by_period_class[key] = s"""

new = """    # Lookup active substitutions for effective date
    today_ist = get_ist_now()
    eff_date = date
    if not eff_date:
        if not day_of_week or normalize_day_name(day_of_week) == normalize_day_name(today_ist.strftime("%A")):
            eff_date = today_ist.strftime("%Y-%m-%d")

    active_subs_by_period_class: Dict[str, FacultySubstitution] = {}
    if eff_date:
        subs = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.department == dept,
                FacultySubstitution.date == eff_date,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .all()
        )
        for s in subs:
            key = f"{s.period_id}_{s.class_id}"
            active_subs_by_period_class[key] = s"""

assert old in c.replace('\r\n', '\n'), 'Target block not found'
c_unix = c.replace('\r\n', '\n').replace(old, new)
with open('app/api/hod.py', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(c_unix)
print('Updated substitution date handling in get_hod_timetable')
