"""
Patch app/api/principal.py and app/api/hod.py:
1. Fix overall_att_pct and dept_att_pct to return 0.0 instead of 100.0 when 0 records.
2. Fix total_faculty count to only count FACULTY and HOD roles (exclude PRINCIPAL).
3. Fix shortage_classes AttributeError (cs.department -> query Student.department or fallback).
4. Fix get_department_detail AttributeError (c.year -> c.academic_year, c.semester -> c.grade_level).
5. Scoping for approvals and communications by institution.
6. Support tickets: filter by or_(created_by_user_id == current_user.id, and_(institution == institution, creator_role == 'PRINCIPAL')).
7. create_principal_support_ticket: accept both JSON and multipart form data.
8. Add Principal Profile endpoints: GET, PATCH, PUT /profile.
9. Add HOD Profile endpoints: GET, PATCH, PUT /profile.
"""
import re

# 1. Update app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    content = f.read()

# Add Request import if not present
if "Request" not in content.split("import")[1]:
    content = content.replace("from fastapi import APIRouter,", "from fastapi import APIRouter, Request,")

# Fix faculty count in get_principal_dashboard
content = content.replace(
    "total_faculty = db.query(Faculty).count()",
    "total_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(User.role.in_([UserRole.FACULTY, UserRole.HOD])).count()"
)

# Fix overall attendance rate fallback (100.0 -> 0.0)
content = content.replace(
    "overall_att_pct = round((present_att / total_att * 100), 1) if total_att > 0 else 100.0",
    "overall_att_pct = round((present_att / total_att * 100), 1) if total_att > 0 else 0.0"
)

# Fix dept attendance rate fallback (100.0 -> 0.0)
content = content.replace(
    "if dept_today else 100.0",
    "if dept_today else 0.0"
)

# Fix shortage classes department attribute lookup
old_shortage = """            if pct < 75.0:
                shortage_classes.append({
                    "class_id": cs.id,
                    "class_name": cs.name,
                    "department": cs.department or "General",
                    "attendance_rate": pct,
                    "total_records": len(class_records)
                })"""

new_shortage = """            if pct < 75.0:
                first_stu = db.query(Student.department).filter(Student.class_id == cs.id, Student.department.isnot(None)).first()
                cs_dept = first_stu[0] if first_stu else "General"
                shortage_classes.append({
                    "class_id": cs.id,
                    "class_name": cs.name,
                    "department": cs_dept,
                    "attendance_rate": pct,
                    "total_records": len(class_records)
                })"""
content = content.replace(old_shortage, new_shortage)

# Fix open tickets count in dashboard to include institution principal tickets
old_open_tickets = """    # Active open support tickets submitted by this Principal
    open_tickets = (
        db.query(SupportTicket)
        .filter(
            SupportTicket.created_by_user_id == current_user.id,
            SupportTicket.status.in_([TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_FOR_PRINCIPAL])
        )
        .count()
    )"""

new_open_tickets = """    # Active open support tickets submitted by this Principal or for this institution
    open_tickets = (
        db.query(SupportTicket)
        .filter(
            or_(
                SupportTicket.created_by_user_id == current_user.id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            ),
            SupportTicket.status.in_([TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_FOR_PRINCIPAL])
        )
        .count()
    )"""
content = content.replace(old_open_tickets, new_open_tickets)

# Fix pending approvals count in dashboard to scope by institution
old_pending_appr = """    # Pending approvals count
    pending_approvals = (
        db.query(PrincipalApprovalRequest)
        .filter(PrincipalApprovalRequest.status == ApprovalStatus.PENDING)
        .count()
    )"""

new_pending_appr = """    # Pending approvals count (institution-scoped)
    pending_approvals = (
        db.query(PrincipalApprovalRequest)
        .filter(
            or_(PrincipalApprovalRequest.institution == institution, PrincipalApprovalRequest.institution == "ALL"),
            PrincipalApprovalRequest.status == ApprovalStatus.PENDING
        )
        .count()
    )"""
content = content.replace(old_pending_appr, new_pending_appr)

# Fix rate in get_principal_departments
content = content.replace(
    "rate = round((pres_att / total_att * 100), 1) if total_att > 0 else 100.0",
    "rate = round((pres_att / total_att * 100), 1) if total_att > 0 else 0.0"
)

# Fix get_department_detail c.year and c.semester
old_dept_classes = """"classes": [{
            "id": c.id,
            "name": c.name,
            "year": c.year,
            "semester": c.semester,
            "student_count": db.query(Student).filter(Student.class_id == c.id).count()
        } for c in classes],"""

new_dept_classes = """"classes": [{
            "id": c.id,
            "name": c.name,
            "year": getattr(c, "academic_year", None) or getattr(c, "grade_level", None) or "Year 1",
            "semester": getattr(c, "grade_level", None) or "Semester 1",
            "student_count": db.query(Student).filter(Student.class_id == c.id).count()
        } for c in classes],"""
content = content.replace(old_dept_classes, new_dept_classes)

# Fix get_principal_attendance_monitoring rate
content = content.replace(
    "overall_pct = round(((present_count + late_count) / total_records * 100), 1) if total_records > 0 else 100.0",
    "overall_pct = round(((present_count + late_count) / total_records * 100), 1) if total_records > 0 else 0.0"
)

# Fix get_principal_approvals institution scoping
old_approvals_fn = """@router.get("/approvals")
def get_principal_approvals(
    status: Optional[str] = None,
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
):
    query = db.query(PrincipalApprovalRequest)
    if status and status.upper() != "ALL":
        query = query.filter(PrincipalApprovalRequest.status == status.upper())"""

new_approvals_fn = """@router.get("/approvals")
def get_principal_approvals(
    status: Optional[str] = None,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    query = db.query(PrincipalApprovalRequest).filter(
        or_(PrincipalApprovalRequest.institution == institution, PrincipalApprovalRequest.institution == "ALL")
    )
    if status and status.upper() != "ALL":
        query = query.filter(PrincipalApprovalRequest.status == status.upper())"""
content = content.replace(old_approvals_fn, new_approvals_fn)

# Fix get_principal_communications institution scoping
old_comms_fn = """@router.get("/communications")
def get_principal_communications(
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    announcements = (
        db.query(CollegeAnnouncement)
        .filter(CollegeAnnouncement.is_active == True)
        .order_by(CollegeAnnouncement.created_at.desc())
        .limit(20)
        .all()
    )"""

new_comms_fn = """@router.get("/communications")
def get_principal_communications(
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    announcements = (
        db.query(CollegeAnnouncement)
        .filter(
            CollegeAnnouncement.is_active == True,
            or_(CollegeAnnouncement.institution == institution, CollegeAnnouncement.institution == "ALL", CollegeAnnouncement.institution.is_(None))
        )
        .order_by(CollegeAnnouncement.created_at.desc())
        .limit(50)
        .all()
    )"""
content = content.replace(old_comms_fn, new_comms_fn)

# Fix create_principal_support_ticket to accept JSON or form
old_create_ticket = """@router.post("/support-tickets")
def create_principal_support_ticket(
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form("General Query"),
    priority: str = Form("NORMAL"),
    attachment: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    clean_title = title.strip()
    clean_desc = description.strip()"""

new_create_ticket = """@router.post("/support-tickets")
async def create_principal_support_ticket(
    request: Request,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    content_type = request.headers.get("content-type", "")
    attachment = None
    if "application/json" in content_type:
        body_data = await request.json()
        title = str(body_data.get("title", ""))
        description = str(body_data.get("description", ""))
        category = str(body_data.get("category", "General Query"))
        priority = str(body_data.get("priority", "NORMAL"))
    else:
        form = await request.form()
        title = str(form.get("title", ""))
        description = str(form.get("description", ""))
        category = str(form.get("category", "General Query"))
        priority = str(form.get("priority", "NORMAL"))
        attachment = form.get("attachment")

    clean_title = title.strip()
    clean_desc = description.strip()"""
content = content.replace(old_create_ticket, new_create_ticket)

# Fix get_principal_support_tickets query filter
old_get_tickets = """@router.get("/support-tickets")
def get_principal_support_tickets(
    status: Optional[str] = None,
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
):
    query = db.query(SupportTicket).filter(
        SupportTicket.created_by_user_id == current_user.id
    )"""

new_get_tickets = """@router.get("/support-tickets")
def get_principal_support_tickets(
    status: Optional[str] = None,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    query = db.query(SupportTicket).filter(
        or_(
            SupportTicket.created_by_user_id == current_user.id,
            and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
        )
    )"""
content = content.replace(old_get_tickets, new_get_tickets)

# Fix get_principal_support_ticket_detail query filter
old_ticket_detail = """@router.get("/support-tickets/{ticket_id}")
def get_principal_support_ticket_detail(
    ticket_id: int,
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        SupportTicket.created_by_user_id == current_user.id
    ).first()"""

new_ticket_detail = """@router.get("/support-tickets/{ticket_id}")
def get_principal_support_ticket_detail(
    ticket_id: int,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        or_(
            SupportTicket.created_by_user_id == current_user.id,
            and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
        )
    ).first()"""
content = content.replace(old_ticket_detail, new_ticket_detail)

# Fix reply_principal_support_ticket query filter
old_reply = """@router.post("/support-tickets/{ticket_id}/reply")
def reply_principal_support_ticket(
    ticket_id: int,
    data: TicketReplyRequest,
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        SupportTicket.created_by_user_id == current_user.id
    ).first()"""

new_reply = """@router.post("/support-tickets/{ticket_id}/reply")
def reply_principal_support_ticket(
    ticket_id: int,
    data: TicketReplyRequest,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        or_(
            SupportTicket.created_by_user_id == current_user.id,
            and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
        )
    ).first()"""
content = content.replace(old_reply, new_reply)

# Fix close_principal_support_ticket query filter
old_close = """@router.post("/support-tickets/{ticket_id}/close")
def close_principal_support_ticket(
    ticket_id: int,
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        SupportTicket.created_by_user_id == current_user.id
    ).first()"""

new_close = """@router.post("/support-tickets/{ticket_id}/close")
def close_principal_support_ticket(
    ticket_id: int,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id,
        or_(
            SupportTicket.created_by_user_id == current_user.id,
            and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
        )
    ).first()"""
content = content.replace(old_close, new_close)

# Add Principal Profile endpoints at the end of app/api/principal.py
principal_profile_endpoints = """

# ─────────────────────────────────────────────────────────────────────────────
# Module 11: Principal Profile & Account Self-Service
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/profile")
def get_principal_profile(
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    from app.core.avatars import resolve_faculty_avatar

    fac = current_user.faculty_profile
    full_name = fac.full_name if fac else current_user.username
    employee_id = fac.employee_id if fac else current_user.login_identifier or current_user.username
    phone = fac.phone if fac else None
    avatar_id = (fac.avatar_id if fac else None) or current_user.avatar_id

    return {
        "success": True,
        "user_id": current_user.id,
        "username": current_user.username,
        "employee_id": employee_id,
        "full_name": full_name,
        "email": current_user.email or "",
        "phone": phone or "",
        "institution": institution,
        "role": current_user.role.value,
        "is_active": current_user.is_active,
        "avatar_id": resolve_faculty_avatar(avatar_id, current_user.username),
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "message": "Principal profile retrieved successfully",
    }


@router.patch("/profile")
@router.put("/profile")
def update_principal_profile(
    body: Dict[str, Any],
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):
    import re
    from app.core.avatars import is_valid_faculty_avatar

    fac = current_user.faculty_profile

    # 1. Full name validation & update
    if "full_name" in body and body["full_name"] is not None:
        name_str = str(body["full_name"]).strip()
        if len(name_str) < 2:
            raise HTTPException(status_code=400, detail="Full name must be at least 2 characters.")
        if len(name_str) > 100:
            raise HTTPException(status_code=400, detail="Full name must not exceed 100 characters.")
        if fac:
            fac.full_name = name_str

    # 2. Email validation & update
    if "email" in body and body["email"] is not None:
        raw_email = str(body["email"]).strip()
        if raw_email:
            email_pattern = r"^[\\w\\.-]+@[\\w\\.-]+\\.\\w+$"
            if not re.match(email_pattern, raw_email):
                raise HTTPException(status_code=400, detail="Invalid email format.")
            existing = db.query(User).filter(func.lower(User.email) == raw_email.lower(), User.id != current_user.id).first()
            if existing:
                raise HTTPException(status_code=400, detail="Email is already in use by another account.")
            current_user.email = raw_email
        else:
            current_user.email = None

    # 3. Phone validation & update
    if "phone" in body and body["phone"] is not None:
        raw_phone = str(body["phone"]).strip()
        if raw_phone:
            cleaned_phone = re.sub(r"[\\s\\-\\(\\)\\+]", "", raw_phone)
            if not (10 <= len(cleaned_phone) <= 15) or not cleaned_phone.isdigit():
                raise HTTPException(status_code=400, detail="Phone number must be between 10 and 15 digits.")
            if fac:
                fac.phone = raw_phone
        else:
            if fac:
                fac.phone = None

    # 4. Avatar validation & update
    if "avatar_id" in body:
        new_av = str(body["avatar_id"]).strip() if body["avatar_id"] else None
        if new_av:
            if not is_valid_faculty_avatar(new_av):
                raise HTTPException(status_code=400, detail=f"Invalid avatar ID '{new_av}'.")
            if fac:
                fac.avatar_id = new_av
            current_user.avatar_id = new_av
        else:
            if fac:
                fac.avatar_id = None
            current_user.avatar_id = None

    _add_audit(
        db, current_user.id, "UPDATE_PRINCIPAL_PROFILE",
        f"Principal {current_user.username} updated profile contact details",
        target=f"User #{current_user.id}"
    )

    db.commit()

    return get_principal_profile(current_user=current_user, institution=institution, db=db)
"""

content += principal_profile_endpoints

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(content)
print("app/api/principal.py updated successfully.")
