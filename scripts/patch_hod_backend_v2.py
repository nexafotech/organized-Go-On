import sys

def patch():
    path = "app/api/hod.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Patch get_hod_timetable
    tt_start = content.find("@router.get(\"/timetable\")")
    tt_end = content.find("# Module 5 — Attendance Monitoring")
    assert tt_start != -1, "get_hod_timetable start not found"
    assert tt_end != -1, "Module 5 marker not found"
    # Find the comment line before Module 5
    tt_cut = content.rfind("# ──", tt_start, tt_end)
    assert tt_cut != -1, "Comment line before Module 5 not found"

    new_tt_code = """@router.get("/timetable")
def get_hod_timetable(
    day_of_week: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    date: Optional[str] = None,  # YYYY-MM-DD
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):
    classes = (
        db.query(ClassSection)
        .join(Student, Student.class_id == ClassSection.id)
        .filter(Student.department == dept)
        .distinct()
        .all()
    )
    class_ids = [c.id for c in classes]

    query = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(FacultyAssignment.class_id.in_(class_ids))
    )

    if day_of_week:
        query = query.filter(func.lower(TimetableEntry.day_of_week) == day_of_week.strip().lower())
    if class_id:
        query = query.filter(FacultyAssignment.class_id == class_id)
    if faculty_id:
        query = query.filter(FacultyAssignment.faculty_id == faculty_id)

    entries = (
        query.order_by(TimetableEntry.day_of_week.asc(), Period.period_number.asc(), Period.start_time.asc())
        .all()
    )

    # If date is not supplied, default to today's IST date so substitutions are visible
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
        active_subs_by_period_class[key] = s

    result = []
    for te in entries:
        regular_faculty = te.assignment.display_faculty_name if te.assignment else "Pending"
        effective_faculty = regular_faculty
        is_substituted = False
        substitution_info = None

        sub_key = f"{te.period_id}_{te.assignment.class_id}"
        if sub_key in active_subs_by_period_class:
            sub = active_subs_by_period_class[sub_key]
            is_substituted = True
            effective_faculty = f"{sub.substitute_faculty.full_name} (Substitute)"
            substitution_info = {
                "substitution_id": sub.id,
                "absent_faculty_name": sub.absent_faculty.full_name if sub.absent_faculty else "—",
                "substitute_faculty_name": sub.substitute_faculty.full_name if sub.substitute_faculty else "—",
                "reason": sub.reason,
            }

        result.append({
            "id": te.id,
            "day_of_week": te.day_of_week,
            "period_id": te.period_id,
            "period_name": te.period.name,
            "period_number": te.period.period_number,
            "start_time": te.period.start_time,
            "end_time": te.period.end_time,
            "class_id": te.assignment.class_id,
            "class_name": te.assignment.class_section.name,
            "subject_id": te.assignment.subject_id,
            "subject_name": te.assignment.subject.name,
            "room": te.room,
            "regular_faculty": regular_faculty,
            "effective_faculty": effective_faculty,
            "is_substituted": is_substituted,
            "substitution": substitution_info,
        })

    return result\n\n"""

    content = content[:tt_start] + new_tt_code + content[tt_cut:]
    print("Successfully replaced get_hod_timetable")

    # 2. Patch get_available_substitutes and create_faculty_substitutions
    sub_start = content.find("@router.get(\"/substitutions/available-substitutes\")")
    sub_end = content.find("@router.get(\"/substitutions\")", sub_start)
    assert sub_start != -1, "available-substitutes start not found"
    assert sub_end != -1, "get_hod_substitutions not found"

    new_sub_code = """@router.get("/substitutions/available-substitutes")
def get_available_substitutes(
    date: str,
    period_id: int,
    absent_faculty_id: int,
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):
    try:
        d_obj = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Expected YYYY-MM-DD.")

    weekday_name = d_obj.strftime("%A")

    # Fetch active, non-deleted faculty in department excluding the absent one
    faculty_candidates = (
        db.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.department == dept,
            Faculty.id != absent_faculty_id,
            Faculty.is_deleted == False,
            User.is_active == True
        )
        .all()
    )

    results = []
    for fac in faculty_candidates:
        # Check regular timetable clash in this period
        clash_entry = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),
                TimetableEntry.period_id == period_id,
                FacultyAssignment.faculty_id == fac.id
            )
            .first()
        )

        # Check existing substitution assignment clash (already substituting another class in this period)
        sub_clash = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == date,
                FacultySubstitution.period_id == period_id,
                FacultySubstitution.substitute_faculty_id == fac.id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .first()
        )

        # Check if candidate faculty is marked absent in this period on this date
        absent_clash = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == date,
                FacultySubstitution.period_id == period_id,
                FacultySubstitution.absent_faculty_id == fac.id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .first()
        )

        is_available = (clash_entry is None) and (sub_clash is None) and (absent_clash is None)
        conflict_reason = None
        if clash_entry:
            conflict_reason = f"Already teaching {clash_entry.assignment.class_section.name} in {clash_entry.period.name}"
        elif sub_clash:
            conflict_reason = f"Already serving as substitute for {sub_clash.class_section.name} in this period"
        elif absent_clash:
            conflict_reason = f"Marked absent on this date in {absent_clash.period.name}"

        # Calculate daily workload for candidate on this weekday
        daily_workload = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),
                FacultyAssignment.faculty_id == fac.id
            )
            .count()
        )

        results.append({
            "faculty_id": fac.id,
            "employee_id": fac.employee_id,
            "full_name": fac.full_name,
            "is_available": is_available,
            "conflict_reason": conflict_reason,
            "daily_workload_periods": daily_workload,
            "is_recommended": is_available and daily_workload < 4,
        })

    # Sort available and lower workload first
    results.sort(key=lambda x: (not x["is_available"], x["daily_workload_periods"]))
    return results


class SubstitutionAssignmentItem(BaseModel):
    date: str
    period_id: int
    class_id: int
    subject_id: int
    timetable_entry_id: Optional[int] = None
    substitute_faculty_id: int
    reason: Optional[str] = "Faculty absence"


class CreateSubstitutionsRequest(BaseModel):
    absent_faculty_id: int
    assignments: List[SubstitutionAssignmentItem]


@router.post("/substitutions")
def create_faculty_substitutions(
    data: CreateSubstitutionsRequest,
    current_user: User = Depends(require_hod),
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):
    absent_faculty = db.query(Faculty).filter(Faculty.id == data.absent_faculty_id, Faculty.department == dept).first()
    if not absent_faculty:
        raise HTTPException(status_code=404, detail="Absent faculty member not found in your department.")

    if not data.assignments:
        raise HTTPException(status_code=400, detail="No substitution assignments provided.")

    created_substitutions = []
    for item in data.assignments:
        # Validate substitute faculty
        sub_fac = db.query(Faculty).filter(Faculty.id == item.substitute_faculty_id).first()
        if not sub_fac:
            raise HTTPException(status_code=404, detail=f"Substitute faculty ID {item.substitute_faculty_id} not found.")

        if sub_fac.is_deleted or (sub_fac.user and not sub_fac.user.is_active):
            raise HTTPException(
                status_code=400,
                detail=f"Candidate {sub_fac.full_name} is archived or inactive."
            )

        if item.substitute_faculty_id == data.absent_faculty_id:
            raise HTTPException(
                status_code=400,
                detail=f"Faculty {sub_fac.full_name} cannot substitute for themselves."
            )

        # Check existing active substitution on that date and period for this class
        existing = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == item.date,
                FacultySubstitution.period_id == item.period_id,
                FacultySubstitution.class_id == item.class_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"A substitution already exists for Period {item.period_id} on {item.date}."
            )

        # Check if substitute faculty is marked absent on this date & period
        sub_absent = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == item.date,
                FacultySubstitution.period_id == item.period_id,
                FacultySubstitution.absent_faculty_id == item.substitute_faculty_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .first()
        )
        if sub_absent:
            raise HTTPException(
                status_code=400,
                detail=f"Conflict: {sub_fac.full_name} is marked absent on {item.date} in Period {item.period_id}."
            )

        # Check if substitute faculty is already substituting another class in this period
        sub_already = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == item.date,
                FacultySubstitution.period_id == item.period_id,
                FacultySubstitution.substitute_faculty_id == item.substitute_faculty_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .first()
        )
        if sub_already:
            raise HTTPException(
                status_code=400,
                detail=f"Conflict: {sub_fac.full_name} is already serving as substitute for {sub_already.class_section.name} on this date."
            )

        # Check timetable clash for substitute faculty
        d_obj = datetime.strptime(item.date, "%Y-%m-%d").date()
        weekday = d_obj.strftime("%A")
        clash = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == weekday.lower(),
                TimetableEntry.period_id == item.period_id,
                FacultyAssignment.faculty_id == item.substitute_faculty_id
            )
            .first()
        )
        if clash:
            raise HTTPException(
                status_code=400,
                detail=f"Conflict: {sub_fac.full_name} is already teaching {clash.assignment.class_section.name} in Period {item.period_id} on {weekday}."
            )

        sub_record = FacultySubstitution(
            department=dept,
            absent_faculty_id=data.absent_faculty_id,
            substitute_faculty_id=item.substitute_faculty_id,
            date=item.date,
            period_id=item.period_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            timetable_entry_id=item.timetable_entry_id,
            reason=item.reason,
            status=SubstitutionStatus.CONFIRMED,
            created_by_user_id=current_user.id,
            created_at=datetime.now(timezone.utc),
        )
        db.add(sub_record)
        created_substitutions.append(sub_record)

    db.flush()

    # Create notifications and audit logs
    for s in created_substitutions:
        _add_audit(
            db, current_user.id, "CREATE_SUBSTITUTION",
            f"Created substitution for {s.absent_faculty.full_name} by {s.substitute_faculty.full_name} on {s.date} P{s.period_id}",
            target=f"SubID #{s.id}"
        )
        # Notify substitute faculty
        if s.substitute_faculty.user_id:
            _notify_user(
                db, s.substitute_faculty.user_id,
                "Faculty Substitution Assigned",
                f"You have been assigned as substitute for {s.subject.name} ({s.class_section.name}) on {s.date} in {s.period.name}.",
                notif_type="NEXT_CLASS_FACULTY",
                channel="GO_ON_NEXT_CLASS"
            )
        # Notify absent faculty
        if s.absent_faculty.user_id:
            _notify_user(
                db, s.absent_faculty.user_id,
                "Substitution Arranged",
                f"Substitute {s.substitute_faculty.full_name} assigned for your {s.subject.name} ({s.class_section.name}) class on {s.date}.",
                notif_type="ANNOUNCEMENT",
                channel="IN_APP"
            )

    db.commit()

    return {
        "success": True,
        "message": f"Successfully created {len(created_substitutions)} substitution assignment(s).",
        "count": len(created_substitutions),
        "substitutions": [s.to_dict() for s in created_substitutions]
    }\n\n"""

    content = content[:sub_start] + new_sub_code + content[sub_end:]
    print("Successfully replaced get_available_substitutes and create_faculty_substitutions")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("All backend patches successfully written to app/api/hod.py")

if __name__ == "__main__":
    patch()
