"""
Comprehensive Account Deletion, Removal & Lifecycle Management Service.
Provides referential integrity diagnostics, retention policy enforcement,
safe permanent deletion, immediate session revocation, historical preservation,
and tamper-evident audit logging.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import os
import shutil
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.models.user import User, Faculty, UserRole, AdminSupportSession
from app.models.student import Student
from app.models.academic import ClassSection, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord, FaceEmbedding
from app.models.audit import AuditLog
from app.models.notification import DeviceToken, NotificationLog
from app.models.hod import SupportTicket, TicketMessage, FacultySubstitution, TicketStatus
from app.models.principal import PrincipalApprovalRequest, CollegeAnnouncement, PrincipalPreference
from app.core.config import settings
from app.services.recognition_index import recognition_index
from app.services.face_dataset_service import clear_student_photos_dir


def _add_audit(db: Session, actor_user_id: int, action: str, details: str, target: Optional[str] = None):
    log = AuditLog(user_id=actor_user_id, action=action, target=target, details=details)
    db.add(log)


def get_user_deletion_diagnostics(db: Session, user: User, current_user: User) -> Dict[str, Any]:
    """
    Evaluates whether an account can be removed or permanently erased.
    Super Admin is authorized to remove any managed account.
    If historical records exist, they will be preserved under college governance.
    """
    is_self = (user.id == current_user.id)
    is_last_admin = False
    if user.role == UserRole.ADMIN:
        active_admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active == True,
            User.is_deleted == False,
            User.id != user.id
        ).count()
        if active_admins == 0:
            is_last_admin = True

    dependencies: List[str] = []

    # 1. Student dependencies: Attendance records
    student = user.student_profile
    if student:
        att_count = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == student.id).count()
        if att_count > 0:
            dependencies.append(f"{att_count} student attendance record(s)")

    # 2. Faculty / Staff dependencies (applies to FACULTY, HOD, PRINCIPAL)
    faculty = user.faculty_profile
    if faculty:
        fac_id = faculty.id
        sess_count = db.query(ClassSession).filter(
            or_(ClassSession.faculty_id == fac_id, ClassSession.submitted_by_faculty_id == fac_id)
        ).count()
        if sess_count > 0:
            dependencies.append(f"{sess_count} class session reference(s)")

        as_count = db.query(FacultyAssignment).filter(FacultyAssignment.faculty_id == fac_id).count()
        if as_count > 0:
            dependencies.append(f"{as_count} course assignment(s)")

        adv_count = db.query(ClassSection).filter(ClassSection.class_advisor_id == fac_id).count()
        if adv_count > 0:
            dependencies.append(f"assigned as class advisor to {adv_count} class section(s)")

        sub_count = db.query(FacultySubstitution).filter(
            or_(FacultySubstitution.absent_faculty_id == fac_id, FacultySubstitution.substitute_faculty_id == fac_id)
        ).count()
        if sub_count > 0:
            dependencies.append(f"{sub_count} substitution record(s)")

    # 3. Attendance records marked or modified by this user
    marked_count = db.query(AttendanceRecord).filter(
        or_(AttendanceRecord.marked_by_user_id == user.id, AttendanceRecord.last_modified_by_user_id == user.id)
    ).count()
    if marked_count > 0:
        dependencies.append(f"marked or modified {marked_count} attendance record(s)")

    # 4. Support Tickets & Messages (Helpdesk History)
    tkt_count = db.query(SupportTicket).filter(
        or_(SupportTicket.created_by_user_id == user.id, SupportTicket.assigned_to_user_id == user.id)
    ).count()
    if tkt_count > 0:
        dependencies.append(f"{tkt_count} support ticket(s)")

    msg_count = db.query(TicketMessage).filter(TicketMessage.sender_user_id == user.id).count()
    if msg_count > 0:
        dependencies.append(f"{msg_count} support ticket message(s)")

    # 5. Faculty substitutions created or cancelled by this user
    sub_action_count = db.query(FacultySubstitution).filter(
        or_(FacultySubstitution.created_by_user_id == user.id, FacultySubstitution.cancelled_by_user_id == user.id)
    ).count()
    if sub_action_count > 0:
        dependencies.append(f"{sub_action_count} faculty substitution action(s)")

    # 6. Principal approvals & announcements
    appr_count = db.query(PrincipalApprovalRequest).filter(
        or_(PrincipalApprovalRequest.submitted_by_user_id == user.id, PrincipalApprovalRequest.reviewed_by_user_id == user.id)
    ).count()
    if appr_count > 0:
        dependencies.append(f"{appr_count} institutional approval request(s)")

    ann_count = db.query(CollegeAnnouncement).filter(CollegeAnnouncement.created_by_user_id == user.id).count()
    if ann_count > 0:
        dependencies.append(f"{ann_count} published announcement(s)")

    # Authorized Super Admin can remove any account they manage (except self or last admin)
    can_remove = (not is_self and not is_last_admin)
    can_delete = can_remove  # Unified flag so frontend enables removal action
    can_erase_permanently = (len(dependencies) == 0 and can_remove)
    can_deactivate = (not is_self and not is_last_admin and user.is_active and not user.is_deleted)
    can_reactivate = (not user.is_active and not user.is_deleted)

    full_name = faculty.full_name if faculty else (student.full_name if student else user.username)
    identifier = faculty.employee_id if faculty else (student.roll_number if student else (user.login_identifier or f"#{user.id}"))
    department_or_inst = faculty.department if faculty else (student.department if student else "Main Campus")

    if is_self:
        reason = "Cannot remove or delete your own active administrative account session."
        action_type = "BLOCKED_SELF"
    elif is_last_admin:
        reason = "Cannot remove or delete the last remaining active Administrator account."
        action_type = "BLOCKED_LAST_ADMIN"
    elif dependencies:
        reason = (
            f"Account for '{full_name}' ({identifier}) is linked to active institutional records: "
            f"{', '.join(dependencies)}. Removing this account will immediately revoke all login credentials and session tokens, "
            f"unassign active duties, and remove the account from active listings while preserving historical attendance, "
            f"session logs, announcements, and support tickets for institutional compliance."
        )
        action_type = "REMOVE_WITH_PRESERVATION"
    else:
        reason = "No historical dependencies found. Permanent deletion will completely erase the account from the database."
        action_type = "SAFE_DELETE"

    return {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": full_name,
        "identifier": identifier,
        "department": department_or_inst,
        "role": user.role.value if hasattr(user.role, 'value') else str(user.role),
        "is_active": user.is_active,
        "is_deleted": getattr(user, 'is_deleted', False),
        "is_self": is_self,
        "is_last_admin": is_last_admin,
        "can_remove": can_remove,
        "can_delete": can_delete,
        "can_erase_permanently": can_erase_permanently,
        "can_deactivate": can_deactivate,
        "can_reactivate": can_reactivate,
        "has_historical_records": len(dependencies) > 0,
        "action_type": action_type,
        "dependencies": dependencies,
        "reason": reason,
        "recommended_action": "REMOVE_ACCOUNT",
        "retention_policy": (
            "Institutional academic records, attendance marks, course allocations, and helpdesk histories "
            "remain preserved under college governance rules. Account removal immediately terminates login "
            "privileges and revokes all active session tokens while maintaining 100% data integrity."
        )
    }


def remove_user_account(
    db: Session,
    user: User,
    current_user: User,
    force_erase: bool = False
) -> Dict[str, Any]:
    """
    Executes the authorized account removal workflow:
    - If 0 historical dependencies: permanently erases the account physically.
    - If historical dependencies exist: safely removes account access, revokes sessions,
      unassigns active duties, purges biometrics, and preserves historical records with an archived tombstone.
    """
    diag = get_user_deletion_diagnostics(db, user, current_user)
    if not diag["can_remove"]:
        raise HTTPException(status_code=400, detail=diag["reason"])

    role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)
    full_name = diag["full_name"]
    emp_id = diag["identifier"]
    orig_username = user.username
    dependencies = diag["dependencies"]
    affected_class_id = user.student_profile.class_id if user.student_profile else None

    # 1. If zero historical records exist, perform a clean physical purge
    if len(dependencies) == 0:
        db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)
        db.query(NotificationLog).filter(NotificationLog.user_id == user.id).delete(synchronize_session=False)
        db.query(AdminSupportSession).filter(
            or_(AdminSupportSession.admin_user_id == user.id, AdminSupportSession.target_user_id == user.id)
        ).delete(synchronize_session=False)

        if user.student_profile:
            db.query(FaceEmbedding).filter(FaceEmbedding.student_id == user.student_profile.id).delete(synchronize_session=False)
            clear_student_photos_dir(user.student_profile.roll_number)
            db.delete(user.student_profile)

        if user.faculty_profile:
            db.delete(user.faculty_profile)

        db.query(PrincipalPreference).filter(PrincipalPreference.user_id == user.id).delete(synchronize_session=False)

        _add_audit(
            db, current_user.id, f"DELETE_{role_str}",
            f"Super Admin permanently deleted {role_str} account: {full_name} ({emp_id}, username: {orig_username}) with 0 historical dependencies.",
            target=orig_username
        )

        db.delete(user)
        db.commit()
        if affected_class_id is not None:
            recognition_index.invalidate(affected_class_id)

        return {
            "message": f"{role_str} account for '{full_name}' ({emp_id}) was permanently erased from the database.",
            "action": "PERMANENT_ERASE",
            "user_id": user.id,
            "records_retained": 0
        }

    # 2. Historical records exist: Execute removal with historical preservation (Tombstone Archival)
    now_utc = datetime.now(timezone.utc)

    # A. Immediately revoke all sessions and disable login permanently
    user.is_active = False
    user.is_deleted = True
    user.deleted_at = now_utc
    user.session_token = "REVOKED"
    user.hashed_password = "DELETED_ACCOUNT_LOGIN_DISABLED"

    # B. Terminate push tokens and personal preferences
    db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)
    db.query(PrincipalPreference).filter(PrincipalPreference.user_id == user.id).delete(synchronize_session=False)

    # C. Handle Student removal
    if user.student_profile:
        st = user.student_profile
        st.is_active = False
        st.is_deleted = True
        st.deleted_at = now_utc
        # Permanently purge biometrics so deleted student never appears as enrolled or matches camera
        db.query(FaceEmbedding).filter(FaceEmbedding.student_id == st.id).delete(synchronize_session=False)
        clear_student_photos_dir(st.roll_number)
        recognition_index.invalidate(st.class_id)

    # D. Handle Faculty / HOD / Principal removal
    if user.faculty_profile:
        fac = user.faculty_profile
        fac.is_deleted = True
        fac.deleted_at = now_utc
        # Unassign active class advisor duties
        db.query(ClassSection).filter(ClassSection.class_advisor_id == fac.id).update({"class_advisor_id": None})
        # Unassign active teaching course assignments
        db.query(FacultyAssignment).filter(FacultyAssignment.faculty_id == fac.id).update({"faculty_id": None})
        # Label profile as archived for historical reporting clarity
        if not fac.full_name.endswith("(Archived)"):
            fac.full_name = f"{fac.full_name} (Archived)"

    # E. Reassign open support tickets so they don't remain stuck
    db.query(SupportTicket).filter(
        SupportTicket.assigned_to_user_id == user.id,
        SupportTicket.status.in_([TicketStatus.NEW, TicketStatus.IN_PROGRESS])
    ).update({"assigned_to_user_id": None})

    # F. Tombstone login credentials to free up original username/email for future re-provisioning
    user.username = f"{orig_username}_archived_{user.id}"
    if user.email:
        user.email = f"archived_{user.id}_{user.email}"
    if user.login_identifier:
        user.login_identifier = f"archived_{user.id}_{user.login_identifier}"

    # G. Tamper-evident audit logging
    _add_audit(
        db, current_user.id, f"REMOVE_{role_str}",
        f"Super Admin removed {role_str} account: {full_name} ({emp_id}, original username: {orig_username}). Historical records preserved: {', '.join(dependencies)}.",
        target=orig_username
    )

    db.commit()
    if affected_class_id is not None:
        recognition_index.invalidate(affected_class_id)

    return {
        "message": f"{role_str} account for '{full_name}' was removed successfully. Historical records ({', '.join(dependencies)}) have been preserved for compliance.",
        "action": "REMOVED_WITH_PRESERVATION",
        "user_id": user.id,
        "records_retained": len(dependencies),
        "dependencies": dependencies
    }


def safe_delete_user_account(db: Session, user: User, current_user: User) -> Dict[str, Any]:
    """Convenience alias routing directly to the unified remove_user_account handler."""
    return remove_user_account(db, user, current_user)


def deactivate_user_account(db: Session, user: User, current_user: User) -> Dict[str, Any]:
    """
    Safely deactivates an account, immediately revokes active session tokens,
    clears device push tokens, and preserves all historical academic and audit data.
    """
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own administrative account.")

    if user.role == UserRole.ADMIN and user.is_active:
        active_admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active == True,
            User.is_deleted == False,
            User.id != user.id
        ).count()
        if active_admins == 0:
            raise HTTPException(status_code=400, detail="Cannot deactivate the last remaining active Administrator account.")

    user.is_active = False
    user.session_token = "REVOKED"
    db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete(synchronize_session=False)

    affected_class_id = user.student_profile.class_id if user.student_profile else None
    if user.student_profile:
        user.student_profile.is_active = False

    role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)
    _add_audit(
        db, current_user.id, f"DEACTIVATE_{role_str}",
        f"Super Admin deactivated {role_str} account: {user.username} (ID {user.id}). Active sessions revoked.",
        target=user.username
    )
    db.commit()
    if affected_class_id is not None:
        recognition_index.invalidate(affected_class_id)

    return {
        "message": f"{role_str} account for {user.username} deactivated successfully. Sessions revoked.",
        "user_id": user.id,
        "is_active": False
    }


def reactivate_user_account(db: Session, user: User, current_user: User) -> Dict[str, Any]:
    """Restores active status to a previously deactivated account."""
    if user.is_deleted:
        raise HTTPException(status_code=400, detail="Cannot reactivate a removed/deleted account.")

    user.is_active = True
    user.session_token = None

    affected_class_id = user.student_profile.class_id if user.student_profile else None
    if user.student_profile:
        user.student_profile.is_active = True

    role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)
    _add_audit(
        db, current_user.id, f"ENABLE_{role_str}",
        f"Super Admin reactivated {role_str} account: {user.username} (ID {user.id}).",
        target=user.username
    )
    db.commit()
    if affected_class_id is not None:
        recognition_index.invalidate(affected_class_id)

    return {
        "message": f"{role_str} account for {user.username} reactivated successfully.",
        "user_id": user.id,
        "is_active": True
    }
