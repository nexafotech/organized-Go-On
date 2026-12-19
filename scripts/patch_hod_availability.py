import re

with open("app/api/hod.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add assignment_authorized_faculty to academic imports
old_import = "from app.models.academic import (\n    ClassSection, Subject, Period, FacultyAssignment, TimetableEntry\n)"
new_import = "from app.models.academic import (\n    ClassSection, Subject, Period, FacultyAssignment, TimetableEntry,\n    assignment_authorized_faculty\n)"

assert old_import in content, "academic import not found in app/api/hod.py"
content = content.replace(old_import, new_import, 1)

# 2. Add availability functions right before get_available_substitutes
helper_code = '''def times_overlap(start1: str, end1: str, start2: str, end2: str) -> bool:
    """True if interval [start1, end1) overlaps with [start2, end2)."""
    if not (start1 and end1 and start2 and end2):
        return False
    return max(start1, start2) < min(end1, end2)


def check_faculty_substitution_availability(
    db: Session,
    candidate_faculty_id: int,
    target_date: str,
    target_period_id: int,
    absent_faculty_id: Optional[int] = None
) -> tuple[bool, str, Optional[str]]:
    """
    Evaluates whether candidate_faculty_id can genuinely take a substitution duty.
    Uses exact time interval overlap against:
    1. Account active and not deleted
    2. Candidate != absent faculty
    3. Regular timetable classes on that weekday (unless candidate is substituted out)
    4. Confirmed substitutions as substitute on target_date
    5. Confirmed substitutions as absent faculty on target_date
    
    Returns: (is_available: bool, availability_status: str, conflict_reason: Optional[str])
    """
    # 1. Target Period details
    target_period = db.query(Period).filter(Period.id == target_period_id).first()
    if not target_period:
        return (False, "INVALID_PERIOD", "Target period not found.")
    t_start = target_period.start_time
    t_end = target_period.end_time

    # 2. Candidate faculty profile and user account
    candidate = db.query(Faculty).filter(Faculty.id == candidate_faculty_id).first()
    if not candidate:
        return (False, "NOT_FOUND", "Faculty member not found.")

    if candidate.is_deleted or (candidate.user and not candidate.user.is_active):
        return (False, "INACTIVE", f"{candidate.full_name}'s account is archived or inactive.")

    if absent_faculty_id and candidate_faculty_id == absent_faculty_id:
        return (False, "SELF_SUBSTITUTION", f"Faculty {candidate.full_name} cannot substitute for themselves.")

    # Parse target date
    try:
        d_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
    except ValueError:
        return (False, "INVALID_DATE", "Invalid date format.")
    weekday_name = d_obj.strftime("%A")

    # 3. Check regular timetable overlap on weekday_name
    regular_entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(
            func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),
            or_(
                FacultyAssignment.faculty_id == candidate_faculty_id,
                assignment_authorized_faculty.c.faculty_id == candidate_faculty_id
            )
        )
        .all()
    )

    for entry in regular_entries:
        if not entry.period:
            continue
        # Check time overlap
        if times_overlap(entry.period.start_time, entry.period.end_time, t_start, t_end):
            # Check if candidate faculty was substituted out for this specific slot on this date
            sub_out = (
                db.query(FacultySubstitution)
                .filter(
                    FacultySubstitution.date == target_date,
                    FacultySubstitution.period_id == entry.period_id,
                    FacultySubstitution.class_id == (entry.assignment.class_id if entry.assignment else 0),
                    FacultySubstitution.absent_faculty_id == candidate_faculty_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .first()
            )
            if not sub_out:
                c_name = entry.assignment.class_section.name if (entry.assignment and entry.assignment.class_section) else "Class"
                p_name = entry.period.name
                p_time = f"{entry.period.start_time}-{entry.period.end_time}"
                return (
                    False,
                    "BUSY_EXISTING_CLASS",
                    f"Already teaching {c_name} in {p_name} ({p_time})"
                )

    # 4. Check existing confirmed substitution duties on target_date
    sub_duties = (
        db.query(FacultySubstitution)
        .join(Period, FacultySubstitution.period_id == Period.id)
        .filter(
            FacultySubstitution.date == target_date,
            FacultySubstitution.substitute_faculty_id == candidate_faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    for sub in sub_duties:
        if sub.period and times_overlap(sub.period.start_time, sub.period.end_time, t_start, t_end):
            c_name = sub.class_section.name if sub.class_section else "Class"
            p_name = sub.period.name
            p_time = f"{sub.period.start_time}-{sub.period.end_time}"
            return (
                False,
                "BUSY_CONFIRMED_SUBSTITUTION",
                f"Already serving as substitute for {c_name} in {p_name} ({p_time})"
            )

    # 5. Check if candidate faculty is marked absent on target_date in an overlapping period
    absent_duties = (
        db.query(FacultySubstitution)
        .join(Period, FacultySubstitution.period_id == Period.id)
        .filter(
            FacultySubstitution.date == target_date,
            FacultySubstitution.absent_faculty_id == candidate_faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    for sub in absent_duties:
        if sub.period and times_overlap(sub.period.start_time, sub.period.end_time, t_start, t_end):
            p_name = sub.period.name
            p_time = f"{sub.period.start_time}-{sub.period.end_time}"
            return (
                False,
                "ABSENT",
                f"Marked absent on this date in {p_name} ({p_time})"
            )

    return (True, "AVAILABLE", None)

'''

# Replace get_available_substitutes and create_faculty_substitutions
# Let's inspect where get_available_substitutes starts and create_faculty_substitutions ends
pattern = r'@router\.get\("/substitutions/available-substitutes"\)[\s\S]*?@router\.get\("/substitutions"\)'

replacement = helper_code + '''@router.get("/substitutions/available-substitutes")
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
        is_avail, avail_status, conflict_reason = check_faculty_substitution_availability(
            db=db,
            candidate_faculty_id=fac.id,
            target_date=date,
            target_period_id=period_id,
            absent_faculty_id=absent_faculty_id
        )

        # Calculate daily workload for candidate on this weekday
        daily_workload = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),
                or_(
                    FacultyAssignment.faculty_id == fac.id,
                    assignment_authorized_faculty.c.faculty_id == fac.id
                )
            )
            .count()
        )

        results.append({
            "faculty_id": fac.id,
            "employee_id": fac.employee_id,
            "full_name": fac.full_name,
            "is_available": is_avail,
            "availability_status": avail_status,
            "conflict_reason": conflict_reason,
            "daily_workload_periods": daily_workload,
            "is_recommended": is_avail and daily_workload < 4,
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
        # Validate substitute faculty profile
        sub_fac = db.query(Faculty).filter(Faculty.id == item.substitute_faculty_id).first()
        if not sub_fac:
            raise HTTPException(status_code=404, detail=f"Substitute faculty ID {item.substitute_faculty_id} not found.")

        # Revalidate availability server-side
        is_avail, avail_status, conflict_reason = check_faculty_substitution_availability(
            db=db,
            candidate_faculty_id=item.substitute_faculty_id,
            target_date=item.date,
            target_period_id=item.period_id,
            absent_faculty_id=data.absent_faculty_id
        )
        if not is_avail:
            raise HTTPException(
                status_code=400,
                detail=f"Conflict for candidate {sub_fac.full_name}: {conflict_reason}"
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

        # Resolve timetable_entry_id if not supplied
        tt_entry_id = item.timetable_entry_id
        if not tt_entry_id:
            d_obj = datetime.strptime(item.date, "%Y-%m-%d").date()
            w_name = d_obj.strftime("%A")
            matching_te = (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .filter(
                    func.lower(TimetableEntry.day_of_week) == w_name.lower(),
                    TimetableEntry.period_id == item.period_id,
                    FacultyAssignment.class_id == item.class_id
                )
                .first()
            )
            if matching_te:
                tt_entry_id = matching_te.id

        sub_record = FacultySubstitution(
            department=dept,
            absent_faculty_id=data.absent_faculty_id,
            substitute_faculty_id=item.substitute_faculty_id,
            date=item.date,
            period_id=item.period_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            timetable_entry_id=tt_entry_id,
            reason=item.reason,
            status=SubstitutionStatus.CONFIRMED,
            created_by_user_id=current_user.id,
            created_at=datetime.now(timezone.utc),
        )
        db.add(sub_record)
        created_substitutions.append(sub_record)

    db.commit()
    for s in created_substitutions:
        db.refresh(s)

    for s in created_substitutions:
        _add_audit(
            db, current_user.id, "CREATE_SUBSTITUTION",
            f"Created substitution for {s.absent_faculty.full_name} by {s.substitute_faculty.full_name} on {s.date} P{s.period_id}",
            target=str(s.id)
        )
        # Notify substitute faculty
        if s.substitute_faculty.user_id:
            _notify_user(
                db, s.substitute_faculty.user_id,
                "Faculty Substitution Assigned",
                f"You have been assigned as substitute for {s.subject.name} ({s.class_section.name}) on {s.date} in {s.period.name}.",
                notif_type="TIMETABLE",
                channel="PUSH",
                route="/faculty/timetable"
            )
        # Notify absent faculty
        if s.absent_faculty.user_id:
            _notify_user(
                db, s.absent_faculty.user_id,
                "Substitution Arranged",
                f"Substitute {s.substitute_faculty.full_name} assigned for your {s.subject.name} ({s.class_section.name}) class on {s.date}.",
                notif_type="TIMETABLE",
                channel="PUSH",
                route="/faculty/timetable"
            )
    db.commit()

    return {
        "message": f"Successfully created {len(created_substitutions)} substitution assignment(s).",
        "count": len(created_substitutions),
        "substitutions": [
            {
                "id": s.id,
                "date": s.date,
                "period_id": s.period_id,
                "class_id": s.class_id,
                "subject_id": s.subject_id,
                "timetable_entry_id": s.timetable_entry_id,
                "absent_faculty_id": s.absent_faculty_id,
                "absent_faculty_name": s.absent_faculty.full_name if s.absent_faculty else "Unknown",
                "substitute_faculty_id": s.substitute_faculty_id,
                "substitute_faculty_name": s.substitute_faculty.full_name if s.substitute_faculty else "Unknown",
                "status": s.status.value if hasattr(s.status, "value") else str(s.status),
                "reason": s.reason
            }
            for s in created_substitutions
        ]
    }


@router.get("/substitutions")'''

content, count = re.subn(pattern, replacement, content)
assert count == 1, f"Failed to match pattern, count was {count}"

with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully patched app/api/hod.py availability and creation logic!")
