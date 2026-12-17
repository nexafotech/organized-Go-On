"""
Super Admin HOD Management and Support Inbox Integration API.
Allows Super Admin to provision HOD accounts and manage Support Tickets across departments.
"""
from __future__ import annotations
import secrets
import json
import string
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, desc

from app.core.database import get_db
from app.core.security import get_password_hash
from app.api.deps import require_admin
from app.models.user import User, Faculty, UserRole
from app.models.academic import ClassSection, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord
from app.models.audit import AuditLog
from app.models.notification import NotificationLog, DeviceToken
from app.schemas.notification import serialize_utc_iso
from app.models.hod import (
    SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage, FacultySubstitution
)
from app.models.principal import PrincipalApprovalRequest, CollegeAnnouncement, PrincipalPreference
from app.services.sync_bus import sync_bus
from app.services.web_push_service import WebPushService
from app.services.fcm_service import FCMService
from app.services.account_deletion_service import (
    get_user_deletion_diagnostics,
    safe_delete_user_account,
    deactivate_user_account,
    reactivate_user_account,
)

router = APIRouter(prefix="/admin", tags=["Admin HOD Integration"], dependencies=[Depends(require_admin)])


def _generate_temporary_password(length: int = 10) -> str:
    safe_symbols = "!@#$%^&*"
    chars = string.ascii_letters + string.digits + safe_symbols
    pwd = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(safe_symbols)
    ]
    if length > 4:
        pwd += [secrets.choice(chars) for _ in range(length - 4)]
    secrets.SystemRandom().shuffle(pwd)
    return "".join(pwd[:length])


def _add_audit(db: Session, actor_user_id: int, action: str, details: str, target: Optional[str] = None):
    log = AuditLog(user_id=actor_user_id, action=action, target=target, details=details)
    db.add(log)


def _notify_user(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN", data_payload: Optional[str] = None):
    log = NotificationLog(
        user_id=user_id,
        notification_type="ADMIN",
        channel_id=channel,
        title=title,
        body=body,
        data_payload=data_payload,
        status="SENT",
        is_read=False,
        is_deleted=False,
    )
    db.add(log)
    db.flush()

    # Web Push
    try:
        data_dict = json.loads(data_payload) if data_payload else {}
        WebPushService.send_to_users(
            db=db,
            user_ids=[user_id],
            title=title,
            body=body,
            data=data_dict,
            tag=channel,
        )
    except Exception:
        pass

    # FCM Push (Android / iOS)
    try:
        dev_tokens = (
            db.query(DeviceToken)
            .filter(DeviceToken.user_id == user_id, DeviceToken.is_active == True)
            .all()
        )
        token_strings = [d.token for d in dev_tokens if d.token]
        if token_strings:
            data_dict = json.loads(data_payload) if data_payload else {}
            FCMService.send_multicast_push(
                db=db,
                tokens=token_strings,
                title=title,
                body=body,
                data=data_dict,
                channel_id=channel,
                high_importance=True,
            )
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# HOD Account Provisioning
# ─────────────────────────────────────────────────────────────────────────────

class CreateHODAccountRequest(BaseModel):
    username: str
    email: Optional[str] = None
    employee_id: str
    full_name: str
    department: str
    phone: Optional[str] = None
    password: Optional[str] = None
    force_password_change: bool = True


@router.post("/hod-accounts")
def create_hod_account(
    data: CreateHODAccountRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    clean_username = data.username.strip()
    clean_emp_id = data.employee_id.strip()
    clean_dept = data.department.strip()

    if not clean_username or not clean_emp_id or not clean_dept or not data.full_name.strip():
        raise HTTPException(status_code=400, detail="Username, employee ID, full name, and department are required.")

    # Check uniqueness
    if db.query(User).filter(func.lower(User.username) == clean_username.lower()).first():
        raise HTTPException(status_code=400, detail="Username is already taken.")
    if data.email and db.query(User).filter(func.lower(User.email) == data.email.strip().lower()).first():
        raise HTTPException(status_code=400, detail="Email is already registered.")
    if db.query(Faculty).filter(func.lower(Faculty.employee_id) == clean_emp_id.lower()).first():
        raise HTTPException(status_code=400, detail="Employee ID is already registered.")

    raw_pw = data.password
    temp_pw = None
    force_change = data.force_password_change
    if not raw_pw:
        raw_pw = _generate_temporary_password()
        temp_pw = raw_pw
        force_change = True

    hashed_pw = get_password_hash(raw_pw)

    user = User(
        username=clean_username,
        email=data.email.strip() if data.email else None,
        hashed_password=hashed_pw,
        role=UserRole.HOD,
        is_active=True,
        force_password_change=force_change,
        login_identifier=clean_emp_id,
    )
    db.add(user)
    db.flush()

    faculty = Faculty(
        user_id=user.id,
        employee_id=clean_emp_id,
        full_name=data.full_name.strip(),
        department=clean_dept,
        phone=data.phone.strip() if data.phone else None,
    )
    db.add(faculty)
    db.flush()

    _add_audit(
        db, current_user.id, "PROVISION_HOD",
        f"Provisioned HOD account: {faculty.full_name} ({clean_emp_id}) for department '{clean_dept}'",
        target=f"User #{user.id}"
    )
    db.commit()

    return {
        "message": f"HOD account for {faculty.full_name} created successfully.",
        "user_id": user.id,
        "faculty_id": faculty.id,
        "username": user.username,
        "email": user.email,
        "employee_id": faculty.employee_id,
        "full_name": faculty.full_name,
        "department": faculty.department,
        "role": user.role.value,
        "temporary_password": temp_pw,
    }


@router.get("/hod-accounts")
def list_hod_accounts(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    hods = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.HOD, User.is_deleted == False)
        .order_by(User.id.asc())
        .all()
    )

    return [{
        "user_id": u.id,
        "faculty_id": f.id if f else None,
        "username": u.username,
        "email": u.email,
        "employee_id": f.employee_id if f else (u.username.upper()),
        "full_name": f.full_name if f else u.username,
        "department": (f.department if f and f.department else "General"),
        "phone": f.phone if f else None,
        "is_active": u.is_active,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u, f in hods]


class ReassignDepartmentRequest(BaseModel):
    department: str


@router.post("/hod-accounts/{user_id}/reassign-department")
@router.put("/hod-accounts/{user_id}/reassign-department")
def reassign_hod_department(
    user_id: int,
    data: ReassignDepartmentRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user or not user.faculty_profile:
        raise HTTPException(status_code=404, detail="HOD account not found.")

    old_dept = user.faculty_profile.department
    clean_dept = data.department.strip()
    if not clean_dept:
        raise HTTPException(status_code=400, detail="Department cannot be empty.")

    user.faculty_profile.department = clean_dept
    _add_audit(
        db, current_user.id, "REASSIGN_HOD_DEPT",
        f"Reassigned HOD {user.faculty_profile.full_name} from '{old_dept}' to '{clean_dept}'",
        target=f"User #{user.id}"
    )
    db.commit()

    return {"message": f"Department reassigned to {clean_dept} successfully."}


@router.post("/hod-accounts/{user_id}/reassign")
@router.put("/hod-accounts/{user_id}/reassign")
def reassign_hod_department_alias(
    user_id: int,
    data: ReassignDepartmentRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return reassign_hod_department(user_id=user_id, data=data, current_user=current_user, db=db)


@router.post("/hod-accounts/{user_id}/toggle-active")
def toggle_hod_active(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own active session account.")

    user.is_active = not user.is_active
    status_str = "activated" if user.is_active else "deactivated"
    if not user.is_active:
        user.session_token = "REVOKED"
        db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)

    _add_audit(
        db, current_user.id, "TOGGLE_HOD_ACTIVE",
        f"Super Admin {status_str} HOD account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()

    return {"message": f"HOD account successfully {status_str}.", "is_active": user.is_active, "user_id": user.id}


@router.post("/hod-accounts/{user_id}/deactivate")
def deactivate_hod_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own active session account.")

    user.is_active = False
    user.session_token = "REVOKED"
    db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)

    _add_audit(
        db, current_user.id, "DEACTIVATE_HOD",
        f"Super Admin deactivated HOD account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": f"HOD account for {user.username} deactivated successfully.", "is_active": False, "user_id": user.id}


@router.post("/hod-accounts/{user_id}/enable")
def enable_hod_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    user.is_active = True
    user.session_token = None

    _add_audit(
        db, current_user.id, "ENABLE_HOD",
        f"Super Admin enabled HOD account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": f"HOD account for {user.username} enabled successfully.", "is_active": True, "user_id": user.id}


class UpdateHODAccountRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None


@router.get("/hod-accounts/{user_id}")
def get_hod_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    fac = user.faculty_profile
    return {
        "user_id": user.id,
        "faculty_id": fac.id if fac else None,
        "username": user.username,
        "email": user.email,
        "employee_id": fac.employee_id if fac else None,
        "full_name": fac.full_name if fac else user.username,
        "department": fac.department if fac else None,
        "phone": fac.phone if fac else None,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.put("/hod-accounts/{user_id}")
def update_hod_account(
    user_id: int,
    data: UpdateHODAccountRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    fac = user.faculty_profile
    if data.email is not None:
        clean_email = data.email.strip()
        if clean_email:
            existing = db.query(User).filter(func.lower(User.email) == clean_email.lower(), User.id != user.id).first()
            if existing:
                raise HTTPException(status_code=400, detail="Email is already in use by another account.")
            user.email = clean_email
        else:
            user.email = None

    if fac:
        if data.full_name is not None and data.full_name.strip():
            fac.full_name = data.full_name.strip()
        if data.phone is not None:
            fac.phone = data.phone.strip() if data.phone.strip() else None
        if data.department is not None and data.department.strip():
            fac.department = data.department.strip()

    _add_audit(
        db, current_user.id, "UPDATE_HOD",
        f"Super Admin updated profile for HOD: {user.username} ({fac.full_name if fac else ''})",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": "HOD account updated successfully.", "user_id": user.id}


@router.get("/hod-accounts/{user_id}/deletion-check")
def check_hod_deletion(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    return get_user_deletion_diagnostics(db, user, current_user)


@router.delete("/hod-accounts/{user_id}")
def delete_hod_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.HOD).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.HOD:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="HOD account not found.")

    return safe_delete_user_account(db, user, current_user)


# ─────────────────────────────────────────────────────────────────────────────
# Super Admin Support Inbox
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/support-tickets")
def admin_get_support_tickets(
    department: Optional[str] = None,
    creator_role: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = db.query(SupportTicket)

    if department:
        query = query.filter(SupportTicket.department == department)
    if creator_role:
        query = query.filter(SupportTicket.creator_role == creator_role.upper())
    if status:
        query = query.filter(SupportTicket.status == status.upper())
    if priority:
        query = query.filter(SupportTicket.priority == priority.upper())
    if category:
        query = query.filter(SupportTicket.category == category)
    if search:
        search_term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(SupportTicket.title).like(search_term),
                func.lower(SupportTicket.ticket_number).like(search_term),
                func.lower(SupportTicket.department).like(search_term),
                func.lower(SupportTicket.description).like(search_term)
            )
        )

    tickets = query.order_by(SupportTicket.updated_at.desc()).all()

    items = []
    for t in tickets:
        # Check unread client messages
        role = t.creator_role or ("PRINCIPAL" if (t.creator and t.creator.role == UserRole.PRINCIPAL) else "HOD")
        institution = t.institution or (t.creator.faculty_profile.department if t.creator and t.creator.faculty_profile else t.department)

        unread_client_msgs = (
            db.query(TicketMessage)
            .filter(
                TicketMessage.ticket_id == t.id,
                TicketMessage.sender_role.in_(["HOD", "PRINCIPAL"]),
                TicketMessage.is_read == False
            )
            .count()
        )

        creator_name = t.creator.faculty_profile.full_name if (t.creator and t.creator.faculty_profile) else (t.creator.username if t.creator else "Unknown")

        items.append({
            "id": t.id,
            "ticket_number": t.ticket_number,
            "title": t.title,
            "department": t.department,
            "institution": institution,
            "creator_role": role,
            "creator_name": creator_name,
            "category": t.category,
            "priority": t.priority.value if hasattr(t.priority, "value") else str(t.priority),
            "status": t.status.value if hasattr(t.status, "value") else str(t.status),
            "created_at": serialize_utc_iso(t.created_at),
            "updated_at": serialize_utc_iso(t.updated_at),
            "unread_hod_messages": unread_client_msgs,
            "unread_messages": unread_client_msgs,
        })

    return items


@router.get("/support-tickets/{ticket_id}")
def admin_get_support_ticket_detail(
    ticket_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    # Mark HOD and Principal messages as read
    db.query(TicketMessage).filter(
        TicketMessage.ticket_id == ticket.id,
        TicketMessage.sender_role.in_(["HOD", "PRINCIPAL"]),
        TicketMessage.is_read == False
    ).update({
        TicketMessage.is_read: True,
        TicketMessage.read_at: datetime.now(timezone.utc)
    }, synchronize_session=False)
    db.commit()

    messages = (
        db.query(TicketMessage)
        .filter(TicketMessage.ticket_id == ticket.id)
        .order_by(TicketMessage.created_at.asc())
        .all()
    )

    creator_name = ticket.creator.faculty_profile.full_name if (ticket.creator and ticket.creator.faculty_profile) else (ticket.creator.username if ticket.creator else "Unknown")
    role = ticket.creator_role or ("PRINCIPAL" if (ticket.creator and ticket.creator.role == UserRole.PRINCIPAL) else "HOD")
    institution = ticket.institution or (ticket.creator.faculty_profile.department if ticket.creator and ticket.creator.faculty_profile else ticket.department)

    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "title": ticket.title,
        "description": ticket.description,
        "category": ticket.category,
        "priority": ticket.priority.value if hasattr(ticket.priority, "value") else str(ticket.priority),
        "status": ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status),
        "department": ticket.department,
        "institution": institution,
        "creator_role": role,
        "creator_name": creator_name,
        "attachment_name": ticket.attachment_name,
        "created_at": serialize_utc_iso(ticket.created_at),
        "updated_at": serialize_utc_iso(ticket.updated_at),
        "resolved_at": serialize_utc_iso(ticket.resolved_at),
        "closed_at": serialize_utc_iso(ticket.closed_at),
        "messages": [{
            "id": m.id,
            "sender_role": m.sender_role,
            "sender_name": m.sender.username if m.sender else m.sender_role,
            "message": m.message,
            "attachment_name": m.attachment_name,
            "is_read": m.is_read,
            "created_at": serialize_utc_iso(m.created_at),
        } for m in messages]
    }



class CreateAdminTicketRequest(BaseModel):
    recipient_user_id: int
    title: str
    message: str
    category: str = "General Query"
    priority: str = "NORMAL"
    department: Optional[str] = None


@router.post("/support-tickets")
def admin_create_support_ticket(
    data: CreateAdminTicketRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    recipient = db.query(User).filter(User.id == data.recipient_user_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient user not found.")

    clean_title = data.title.strip()
    clean_msg = data.message.strip()
    if not clean_title or not clean_msg:
        raise HTTPException(status_code=400, detail="Title and message cannot be empty.")

    year = datetime.now(timezone.utc).year
    prefix = "ADM"
    like_pattern = f"{prefix}-{year}-%"
    last = (
        db.query(SupportTicket.ticket_number)
        .filter(SupportTicket.ticket_number.like(like_pattern))
        .order_by(desc(SupportTicket.id))
        .first()
    )
    if last and last[0]:
        try:
            seq = int(last[0].split("-")[-1]) + 1
        except Exception:
            seq = secrets.randbelow(89999) + 10000
    else:
        seq = 1
    ticket_number = f"{prefix}-{year}-{seq:05d}"

    dept = data.department or (recipient.faculty_profile.department if recipient.faculty_profile else "Administration")
    p_map = {
        "NORMAL": TicketPriority.NORMAL,
        "HIGH": TicketPriority.HIGH,
        "URGENT": TicketPriority.URGENT,
        "LOW": TicketPriority.LOW,
        "MEDIUM": TicketPriority.NORMAL
    }
    priority_enum = p_map.get(data.priority.upper(), TicketPriority.NORMAL)

    ticket = SupportTicket(
        ticket_number=ticket_number,
        title=clean_title,
        description=clean_msg,
        category=data.category,
        priority=priority_enum,
        status=TicketStatus.IN_PROGRESS,
        department=dept,
        creator_role="ADMIN",
        created_by_user_id=current_user.id,
        assigned_to_user_id=recipient.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(ticket)
    db.flush()

    msg = TicketMessage(
        ticket_id=ticket.id,
        sender_user_id=current_user.id,
        sender_role="ADMIN",
        message=clean_msg,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    db.flush()

    _add_audit(
        db, current_user.id, "CREATE_ADMIN_TICKET",
        f"Super Admin created support ticket {ticket.ticket_number} for {recipient.username}",
        target=ticket.ticket_number
    )

    payload = json.dumps({
        "route": "support_tickets",
        "ticket_id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "sender_name": "Super Admin",
        "type": "support_message"
    })

    _notify_user(
        db, recipient.id,
        f"Super Admin Support Message: {ticket.ticket_number}",
        f"{clean_title}: {clean_msg[:120]}...",
        channel="GO_ON_ADMIN",
        data_payload=payload
    )

    db.commit()

    try:
        sync_bus.publish(
            entity="support_tickets",
            action="CREATE",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            ticket_title=ticket.title,
            sender_name="Super Admin",
            sender_role="ADMIN",
            sender_id=current_user.id,
            user_id=recipient.id,
            message=clean_msg,
            message_id=msg.id,
        )
        sync_bus.publish(
            entity="notifications",
            action="NEW",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            user_id=recipient.id,
            sender_name="Super Admin",
            title=f"Super Admin Support Message: {ticket.ticket_number}",
            body=f"{clean_title}: {clean_msg[:120]}...",
            route="support_tickets",
            message_id=msg.id,
        )
    except Exception:
        pass

    return {
        "message": "Support ticket created and dispatched successfully.",
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "title": ticket.title,
    }


class AdminTicketReplyRequest(BaseModel):
    message: str


@router.post("/support-tickets/{ticket_id}/reply")
def admin_reply_support_ticket(
    ticket_id: int,
    data: AdminTicketReplyRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    clean_msg = data.message.strip()
    if not clean_msg:
        raise HTTPException(status_code=400, detail="Reply message cannot be empty.")

    msg = TicketMessage(
        ticket_id=ticket.id,
        sender_user_id=current_user.id,
        sender_role="ADMIN",
        message=clean_msg,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)

    # State transition: if NEW or OPEN, mark as WAITING_FOR_HOD/PRINCIPAL or IN_PROGRESS
    role = ticket.creator_role or ("PRINCIPAL" if (ticket.creator and ticket.creator.role == UserRole.PRINCIPAL) else "HOD")
    if ticket.status in [TicketStatus.NEW, TicketStatus.OPEN]:
        ticket.status = TicketStatus.IN_PROGRESS
    ticket.updated_at = datetime.now(timezone.utc)

    _add_audit(
        db, current_user.id, "REPLY_TICKET_ADMIN",
        f"Super Admin replied to support ticket {ticket.ticket_number}",
        target=ticket.ticket_number
    )

    # Resolve recipient (if admin-created ticket, notify assigned user; otherwise notify creator)
    target_recipient_id = ticket.assigned_to_user_id if ticket.creator_role == "ADMIN" else ticket.created_by_user_id
    if target_recipient_id:
        payload = json.dumps({
            "route": "support_tickets",
            "ticket_id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "sender_name": "Super Admin",
            "type": "support_reply"
        })
        _notify_user(
            db, target_recipient_id,
            f"Super Admin Replied: {ticket.ticket_number}",
            f"Admin responded to ticket '{ticket.title}': {clean_msg[:120]}...",
            channel="GO_ON_ADMIN",
            data_payload=payload
        )

    db.commit()

    # Publish to Central SyncBus so all active windows/profiles receive popup without refresh
    try:
        sync_bus.publish(
            entity="support_tickets",
            action="REPLY",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            ticket_title=ticket.title,
            sender_name="Super Admin",
            sender_role="ADMIN",
            sender_id=current_user.id,
            user_id=target_recipient_id,
            message=clean_msg,
            message_id=msg.id,
        )
        sync_bus.publish(
            entity="notifications",
            action="NEW",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            user_id=target_recipient_id,
            sender_name="Super Admin",
            title=f"Super Admin Replied: {ticket.ticket_number}",
            body=f"Admin responded to ticket '{ticket.title}': {clean_msg[:120]}...",
            route="support_tickets",
            message_id=msg.id,
        )
    except Exception:
        pass

    return {"message": "Admin reply sent successfully.", "message_id": msg.id}


class UpdateTicketStatusRequest(BaseModel):
    status: str
    resolution_notes: Optional[str] = None


@router.put("/support-tickets/{ticket_id}/status")
def admin_update_ticket_status(
    ticket_id: int,
    data: UpdateTicketStatusRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    target_status = data.status.upper()
    valid_statuses = [s.value for s in TicketStatus]
    if target_status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status '{data.status}'. Valid: {valid_statuses}")

    old_status = ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status)

    # Enforce valid workflow transitions
    allowed_transitions = {
        "NEW": ["OPEN", "IN_PROGRESS", "CLOSED"],
        "OPEN": ["IN_PROGRESS", "WAITING_FOR_HOD", "WAITING_FOR_PRINCIPAL", "RESOLVED", "CLOSED"],
        "IN_PROGRESS": ["WAITING_FOR_HOD", "WAITING_FOR_PRINCIPAL", "RESOLVED", "CLOSED"],
        "WAITING_FOR_HOD": ["IN_PROGRESS", "RESOLVED", "CLOSED"],
        "WAITING_FOR_PRINCIPAL": ["IN_PROGRESS", "RESOLVED", "CLOSED"],
        "RESOLVED": ["CLOSED", "OPEN"],  # Reopen
        "CLOSED": ["OPEN"],              # Reopen
    }

    if target_status != old_status and target_status not in allowed_transitions.get(old_status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition ticket from '{old_status}' to '{target_status}'. Allowed: {allowed_transitions.get(old_status, [])}"
        )

    ticket.status = TicketStatus(target_status)
    ticket.updated_at = datetime.now(timezone.utc)

    if target_status == "RESOLVED":
        ticket.resolved_at = datetime.now(timezone.utc)
    elif target_status == "CLOSED":
        ticket.closed_at = datetime.now(timezone.utc)

    if data.resolution_notes and data.resolution_notes.strip():
        # Add system/admin message with resolution notes
        res_msg = TicketMessage(
            ticket_id=ticket.id,
            sender_user_id=current_user.id,
            sender_role="ADMIN",
            message=f"[Status changed to {target_status}]: {data.resolution_notes.strip()}",
            is_read=False,
            created_at=datetime.now(timezone.utc),
        )
        db.add(res_msg)

    _add_audit(
        db, current_user.id, "UPDATE_TICKET_STATUS",
        f"Updated ticket {ticket.ticket_number} status from {old_status} to {target_status}",
        target=ticket.ticket_number
    )

    # Notify HOD
    if ticket.creator:
        _notify_user(
            db, ticket.creator.id,
            f"Ticket Status Updated: {ticket.ticket_number}",
            f"Your ticket '{ticket.title}' is now {target_status}.",
            channel="GO_ON_ADMIN"
        )

    db.commit()

    return {
        "message": f"Ticket status successfully updated to {target_status}.",
        "ticket_number": ticket.ticket_number,
        "status": target_status
    }


# ─────────────────────────────────────────────────────────────────────────────
# Principal Account Provisioning
# ─────────────────────────────────────────────────────────────────────────────

class CreatePrincipalAccountRequest(BaseModel):
    username: str
    email: Optional[str] = None
    employee_id: str
    full_name: str
    institution: str = "Main Campus"
    phone: Optional[str] = None
    password: Optional[str] = None
    force_password_change: bool = True


@router.post("/principal-accounts")
def create_principal_account(
    data: CreatePrincipalAccountRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    clean_username = data.username.strip()
    clean_emp_id = data.employee_id.strip()
    clean_inst = data.institution.strip() or "Main Campus"
    clean_name = data.full_name.strip()

    if not clean_username or not clean_emp_id or not clean_name:
        raise HTTPException(status_code=400, detail="Username, employee ID, and full name are required.")

    # Check uniqueness
    if db.query(User).filter(func.lower(User.username) == clean_username.lower()).first():
        raise HTTPException(status_code=400, detail="Username is already taken.")
    if data.email and db.query(User).filter(func.lower(User.email) == data.email.strip().lower()).first():
        raise HTTPException(status_code=400, detail="Email is already registered.")
    if db.query(Faculty).filter(func.lower(Faculty.employee_id) == clean_emp_id.lower()).first():
        raise HTTPException(status_code=400, detail="Employee ID is already registered.")

    raw_pw = data.password.strip() if data.password else _generate_temporary_password(10)
    if len(raw_pw) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    new_user = User(
        username=clean_username,
        email=data.email.strip() if data.email else None,
        hashed_password=get_password_hash(raw_pw),
        role=UserRole.PRINCIPAL,
        is_active=True,
        force_password_change=data.force_password_change,
        login_identifier=clean_emp_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_user)
    db.flush()

    # Link Faculty profile for Principal
    faculty_profile = Faculty(
        user_id=new_user.id,
        employee_id=clean_emp_id,
        full_name=clean_name,
        department=clean_inst,  # Stores the institution/college name
        phone=data.phone.strip() if data.phone else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(faculty_profile)

    _add_audit(
        db, current_user.id, "CREATE_PRINCIPAL_ACCOUNT",
        f"Super Admin provisioned Principal account for '{clean_name}' ({clean_username}) at '{clean_inst}'",
        target=f"User #{new_user.id}"
    )

    db.commit()
    db.refresh(new_user)

    return {
        "message": f"Principal account created successfully for {clean_name}.",
        "user_id": new_user.id,
        "username": new_user.username,
        "employee_id": clean_emp_id,
        "institution": clean_inst,
        "temporary_password": raw_pw if (not data.password or data.force_password_change) else None,
        "force_password_change": new_user.force_password_change,
    }


@router.get("/principal-accounts")
def list_principal_accounts(
    institution: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.PRINCIPAL, User.is_deleted == False)
    )

    if institution:
        query = query.filter(Faculty.department == institution)

    principals = query.order_by(User.id.desc()).all()

    return [{
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "employee_id": f.employee_id if f else None,
        "full_name": f.full_name if f else u.username,
        "institution": f.department if f else "Main Campus",
        "phone": f.phone if f else None,
        "is_active": u.is_active,
        "force_password_change": u.force_password_change,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u, f in principals]


class ReassignInstitutionRequest(BaseModel):
    institution: str


@router.post("/principal-accounts/{user_id}/reassign-institution")
@router.put("/principal-accounts/{user_id}/reassign-institution")
@router.post("/principal-accounts/{user_id}/reassign")
@router.put("/principal-accounts/{user_id}/reassign")
def reassign_principal_institution(
    user_id: int,
    data: ReassignInstitutionRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user or not user.faculty_profile:
        raise HTTPException(status_code=404, detail="Principal account not found.")

    old_inst = user.faculty_profile.department
    clean_inst = data.institution.strip()
    if not clean_inst:
        raise HTTPException(status_code=400, detail="Institution cannot be empty.")

    user.faculty_profile.department = clean_inst
    _add_audit(
        db, current_user.id, "REASSIGN_PRINCIPAL_INSTITUTION",
        f"Reassigned Principal {user.faculty_profile.full_name} from '{old_inst}' to '{clean_inst}'",
        target=f"User #{user.id}"
    )
    db.commit()

    return {"message": f"Institution reassigned to '{clean_inst}' successfully."}


@router.post("/principal-accounts/{user_id}/toggle-active")
def toggle_principal_active(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own active session account.")

    user.is_active = not user.is_active
    status_str = "activated" if user.is_active else "deactivated"
    if not user.is_active:
        user.session_token = "REVOKED"
        db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)

    _add_audit(
        db, current_user.id, "TOGGLE_PRINCIPAL_ACTIVE",
        f"Super Admin {status_str} Principal account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()

    return {"message": f"Principal account successfully {status_str}.", "is_active": user.is_active, "user_id": user.id}


@router.post("/principal-accounts/{user_id}/deactivate")
def deactivate_principal_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own active session account.")

    user.is_active = False
    user.session_token = "REVOKED"
    db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)

    _add_audit(
        db, current_user.id, "DEACTIVATE_PRINCIPAL",
        f"Super Admin deactivated Principal account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": f"Principal account for {user.username} deactivated successfully.", "is_active": False, "user_id": user.id}


@router.post("/principal-accounts/{user_id}/enable")
def enable_principal_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    user.is_active = True
    user.session_token = None

    _add_audit(
        db, current_user.id, "ENABLE_PRINCIPAL",
        f"Super Admin enabled Principal account for {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": f"Principal account for {user.username} enabled successfully.", "is_active": True, "user_id": user.id}


class UpdatePrincipalAccountRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    institution: Optional[str] = None


@router.get("/principal-accounts/{user_id}")
def get_principal_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    fac = user.faculty_profile
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "employee_id": fac.employee_id if fac else None,
        "full_name": fac.full_name if fac else user.username,
        "institution": fac.department if fac else "Main Campus",
        "phone": fac.phone if fac else None,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.put("/principal-accounts/{user_id}")
def update_principal_account(
    user_id: int,
    data: UpdatePrincipalAccountRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    fac = user.faculty_profile
    if data.email is not None:
        clean_email = data.email.strip()
        if clean_email:
            existing = db.query(User).filter(func.lower(User.email) == clean_email.lower(), User.id != user.id).first()
            if existing:
                raise HTTPException(status_code=400, detail="Email is already in use by another account.")
            user.email = clean_email
        else:
            user.email = None

    if fac:
        if data.full_name is not None and data.full_name.strip():
            fac.full_name = data.full_name.strip()
        if data.phone is not None:
            fac.phone = data.phone.strip() if data.phone.strip() else None
        if data.institution is not None and data.institution.strip():
            fac.department = data.institution.strip()

    _add_audit(
        db, current_user.id, "UPDATE_PRINCIPAL",
        f"Super Admin updated profile for Principal: {user.username} ({fac.full_name if fac else ''})",
        target=f"User #{user.id}"
    )
    db.commit()
    return {"message": "Principal account updated successfully.", "user_id": user.id}


@router.get("/principal-accounts/{user_id}/deletion-check")
def check_principal_deletion(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    return get_user_deletion_diagnostics(db, user, current_user)


@router.delete("/principal-accounts/{user_id}")
def delete_principal_account(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        fac = db.query(Faculty).filter(Faculty.id == user_id).first()
        if fac and fac.user and fac.user.role == UserRole.PRINCIPAL:
            user = fac.user
        else:
            raise HTTPException(status_code=404, detail="Principal account not found.")

    return safe_delete_user_account(db, user, current_user)


class AdminResetPrincipalPasswordRequest(BaseModel):
    new_password: Optional[str] = None


@router.post("/principal-accounts/{user_id}/reset-password")
def reset_principal_password(
    user_id: int,
    data: Optional[AdminResetPrincipalPasswordRequest] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.role == UserRole.PRINCIPAL).first()
    if not user:
        raise HTTPException(status_code=404, detail="Principal account not found.")

    raw_pw = data.new_password.strip() if (data and data.new_password) else _generate_temporary_password(10)
    user.hashed_password = get_password_hash(raw_pw)
    user.force_password_change = True
    user.session_token = "REVOKED"  # Invalidate existing active sessions

    _add_audit(
        db, current_user.id, "RESET_PRINCIPAL_PASSWORD",
        f"Super Admin reset password for Principal {user.username}",
        target=f"User #{user.id}"
    )
    db.commit()

    return {
        "message": f"Password reset successfully for {user.username}.",
        "temporary_password": raw_pw,
        "force_password_change": True
    }

