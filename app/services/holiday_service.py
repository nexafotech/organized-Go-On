"""
Holiday Service
Provides centralized business logic, conflict detection, role permission enforcement,
attendance exemption evaluation, and cross-platform notification dispatch for Holidays.
"""
import logging
from datetime import datetime, date, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func

from app.models.holiday import Holiday, HolidayType, HolidayScope, HalfDayPeriod, HolidayStatus
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import Period
from app.models.notification import NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus
from app.services.web_push_service import WebPushService
from app.services.fcm_service import FCMService

logger = logging.getLogger(__name__)


class HolidayService:

    @staticmethod
    def validate_role_permissions(
        current_user: User,
        user_dept: Optional[str],
        scope: str,
        target_dept: Optional[str],
        action: str = "create",
        target_holiday: Optional[Holiday] = None,
    ) -> Tuple[bool, str]:
        """
        Enforces server-side permissions:
        - Super Admin & Principal: Institution + Any Department.
        - HOD: Own Department ONLY. Never Institution. Never other department.
        """
        role = current_user.role
        role_val = role.value if hasattr(role, "value") else str(role)

        if role_val in (UserRole.ADMIN.value, UserRole.PRINCIPAL.value, "ADMIN", "PRINCIPAL"):
            return True, ""

        if role_val in (UserRole.HOD.value, "HOD"):
            if scope == HolidayScope.INSTITUTION.value:
                return False, "HODs are not authorized to create or manage institution-wide holidays."

            if not user_dept:
                return False, "HOD account is not assigned to any authorized department."

            if target_dept and target_dept.strip().lower() != user_dept.strip().lower():
                return False, f"HOD can only manage holidays for their own department ('{user_dept}'), not '{target_dept}'."

            if target_holiday:
                if target_holiday.scope == HolidayScope.INSTITUTION:
                    return False, "HODs cannot modify or cancel institution-wide holidays."
                if target_holiday.department and target_holiday.department.strip().lower() != user_dept.strip().lower():
                    return False, f"HOD cannot modify holidays for other departments ('{target_holiday.department}')."

            return True, ""

        return False, f"Role '{role_val}' is not authorized to manage holidays."

    @staticmethod
    def check_conflict(
        db: Session,
        start_date: str,
        end_date: str,
        scope: str,
        department: Optional[str] = None,
        holiday_type: str = HolidayType.FULL_DAY.value,
        half_day_period: Optional[str] = None,
        exclude_holiday_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Detects overlapping existing ACTIVE holidays.
        Rules:
        - Dates overlap: (start_date <= existing.end_date) and (end_date >= existing.start_date)
        - Scope overlap:
          - Both INSTITUTION -> overlap
          - One INSTITUTION, one DEPARTMENT -> overlap
          - Both DEPARTMENT -> overlap only if departments match
        - Type overlap:
          - Full day vs Full day -> overlap
          - Full day vs Half day -> overlap
          - Half day vs Half day -> overlap if same half_day_period
        """
        query = db.query(Holiday).filter(
            Holiday.status == HolidayStatus.ACTIVE,
            Holiday.start_date <= end_date,
            Holiday.end_date >= start_date,
        )
        if exclude_holiday_id:
            query = query.filter(Holiday.id != exclude_holiday_id)

        candidates = query.all()

        for h in candidates:
            # Check scope overlap
            scopes_overlap = False
            if h.scope == HolidayScope.INSTITUTION or scope == HolidayScope.INSTITUTION.value:
                scopes_overlap = True
            elif h.department and department and h.department.strip().lower() == department.strip().lower():
                scopes_overlap = True

            if not scopes_overlap:
                continue

            # Check period overlap
            h_type_val = h.holiday_type.value if hasattr(h.holiday_type, "value") else str(h.holiday_type)
            h_period_val = h.half_day_period.value if hasattr(h.half_day_period, "value") and h.half_day_period else (str(h.half_day_period) if h.half_day_period else None)

            is_period_conflict = False
            if h_type_val == HolidayType.FULL_DAY.value or holiday_type == HolidayType.FULL_DAY.value:
                is_period_conflict = True
            else:
                # Both are half day
                if h_period_val == half_day_period or not h_period_val or not half_day_period:
                    is_period_conflict = True

            if is_period_conflict:
                scope_str = "Institution-wide" if h.scope == HolidayScope.INSTITUTION else f"Department '{h.department}'"
                type_str = "Full-Day" if h_type_val == HolidayType.FULL_DAY.value else f"Half-Day ({h_period_val or 'Session'})"
                dates_str = h.start_date if h.start_date == h.end_date else f"{h.start_date} to {h.end_date}"

                return {
                    "has_conflict": True,
                    "message": f"Conflicts with existing {scope_str} {type_str} holiday '{h.title}' ({dates_str}).",
                    "conflicting_holiday": {
                        "id": h.id,
                        "title": h.title,
                        "scope": h.scope.value if hasattr(h.scope, "value") else str(h.scope),
                        "department": h.department,
                        "holiday_type": h_type_val,
                        "start_date": h.start_date,
                        "end_date": h.end_date,
                        "half_day_period": h_period_val,
                        "status": h.status.value if hasattr(h.status, "value") else str(h.status),
                    }
                }

        return {"has_conflict": False, "message": "No conflicts detected."}

    @staticmethod
    def match_slot_holiday_exempt(
        holidays: List[Holiday],
        date_str: str,
        department: Optional[str],
        period_number: Optional[int] = None,
    ) -> Tuple[bool, Optional[Holiday]]:
        """Checks preloaded active holidays for a date, department scope, and period."""
        for h in holidays:
            h_status = h.status.value if hasattr(h.status, "value") else str(h.status)
            if h_status != HolidayStatus.ACTIVE.value:
                continue
            if not (h.start_date <= date_str <= h.end_date):
                continue
            h_scope = h.scope.value if hasattr(h.scope, "value") else str(h.scope)
            if h_scope != HolidayScope.INSTITUTION.value:
                if not department or (h.department or "").strip().lower() != department.strip().lower():
                    continue

            h_type_val = h.holiday_type.value if hasattr(h.holiday_type, "value") else str(h.holiday_type)
            if h_type_val == HolidayType.FULL_DAY.value:
                return True, h

            h_period_val = h.half_day_period.value if hasattr(h.half_day_period, "value") and h.half_day_period else str(h.half_day_period)
            if period_number is not None:
                if h_period_val == HalfDayPeriod.MORNING.value and period_number in (1, 2, 3, 4):
                    return True, h
                if h_period_val == HalfDayPeriod.AFTERNOON.value and period_number in (5, 6, 7):
                    return True, h
            else:
                return True, h

        return False, None

    @staticmethod
    def is_slot_holiday_exempt(
        db: Session,
        date_str: str,
        department: Optional[str],
        period_number: Optional[int] = None,
    ) -> Tuple[bool, Optional[Holiday]]:
        """
        Determines whether a specific class session/slot on date_str is exempt due to an active holiday.
        Period mapping:
        - Morning: Period 1, 2, 3, 4
        - Afternoon: Period 5, 6, 7
        """
        query = db.query(Holiday).filter(
            Holiday.status == HolidayStatus.ACTIVE,
            Holiday.start_date <= date_str,
            Holiday.end_date >= date_str,
        )
        if department:
            norm_dept = department.strip().lower()
            query = query.filter(
                or_(
                    Holiday.scope == HolidayScope.INSTITUTION,
                    func.lower(func.trim(Holiday.department)) == norm_dept,
                )
            )
        else:
            query = query.filter(Holiday.scope == HolidayScope.INSTITUTION)

        return HolidayService.match_slot_holiday_exempt(
            query.all(),
            date_str=date_str,
            department=department,
            period_number=period_number,
        )

    @staticmethod
    def get_holidays_for_date(
        db: Session,
        date_str: str,
        department: Optional[str] = None,
    ) -> List[Holiday]:
        """
        Returns all active holidays applicable to date_str and optional department.
        """
        query = db.query(Holiday).filter(
            Holiday.status == HolidayStatus.ACTIVE,
            Holiday.start_date <= date_str,
            Holiday.end_date >= date_str,
        )
        if department:
            norm_dept = department.strip().lower()
            query = query.filter(
                or_(
                    Holiday.scope == HolidayScope.INSTITUTION,
                    func.lower(func.trim(Holiday.department)) == norm_dept,
                )
            )
        else:
            query = query.filter(Holiday.scope == HolidayScope.INSTITUTION)

        return query.all()

    @staticmethod
    def dispatch_holiday_notifications(
        db: Session,
        holiday: Holiday,
        action: str = "DECLARED",  # DECLARED, CANCELLED, UPDATED
        cancellation_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Dispatches targeted in-app notifications and Web Push / FCM notifications
        to all users affected by the holiday.
        """
        now_utc = datetime.now(timezone.utc)
        h_type_val = holiday.holiday_type.value if hasattr(holiday.holiday_type, "value") else str(holiday.holiday_type)
        h_scope_val = holiday.scope.value if hasattr(holiday.scope, "value") else str(holiday.scope)
        h_period_val = holiday.half_day_period.value if hasattr(holiday.half_day_period, "value") and holiday.half_day_period else (str(holiday.half_day_period) if holiday.half_day_period else None)

        date_text = holiday.start_date if holiday.start_date == holiday.end_date else f"{holiday.start_date} to {holiday.end_date}"
        scope_text = "Institution" if h_scope_val == HolidayScope.INSTITUTION.value else holiday.department

        if action == "DECLARED":
            if h_type_val == HolidayType.FULL_DAY.value:
                title = f"Holiday Declared — {scope_text} ({date_text})"
                body = f"Holiday declared for {scope_text} on {date_text}. Reason: {holiday.description or holiday.title}. Attendance is exempt."
            else:
                session_text = "Morning sessions" if h_period_val == HalfDayPeriod.MORNING.value else "Afternoon sessions"
                other_text = "Afternoon sessions follow timetable." if h_period_val == HalfDayPeriod.MORNING.value else "Morning sessions follow timetable."
                title = f"Half-Day Holiday — {scope_text} ({session_text})"
                body = f"{scope_text} has a holiday for {session_text} on {date_text}. {other_text} Reason: {holiday.description or holiday.title}."
        elif action == "CANCELLED":
            title = f"Holiday Cancelled — {scope_text} ({date_text})"
            reason_part = f" Reason: {cancellation_reason}." if cancellation_reason else ""
            body = f"The holiday previously declared for {scope_text} on {date_text} has been cancelled.{reason_part} Regular classes will resume according to timetable."
        else:
            title = f"Holiday Updated — {scope_text} ({date_text})"
            body = f"The holiday '{holiday.title}' has been updated. Applicable dates: {date_text}."

        # Determine target recipient user IDs
        target_user_ids = set()

        if h_scope_val == HolidayScope.INSTITUTION.value:
            # All active users
            users = db.query(User.id).filter(User.is_active == True).all()
            target_user_ids = {u[0] for u in users}
        else:
            # Department-specific users
            dept = holiday.department
            # 1. Students of department
            students = (
                db.query(Student.user_id)
                .join(User, Student.user_id == User.id)
                .filter(Student.department == dept, Student.is_deleted == False, User.is_active == True)
                .all()
            )
            for s in students:
                if s[0]:
                    target_user_ids.add(s[0])

            # 2. Faculty of department
            faculty = (
                db.query(Faculty.user_id)
                .join(User, Faculty.user_id == User.id)
                .filter(Faculty.department == dept, Faculty.is_deleted == False, User.is_active == True)
                .all()
            )
            for f in faculty:
                if f[0]:
                    target_user_ids.add(f[0])

            # 3. Admins and Principal also notified for visibility
            admins = (
                db.query(User.id)
                .filter(User.role.in_([UserRole.ADMIN, UserRole.PRINCIPAL]), User.is_active == True)
                .all()
            )
            for a in admins:
                target_user_ids.add(a[0])

        if not target_user_ids:
            return {"recipients_count": 0, "message": "No active recipients found."}

        # Payload data for deep-linking
        data_payload = {
            "type": "holiday",
            "action": action,
            "holiday_id": holiday.id,
            "title": holiday.title,
            "scope": h_scope_val,
            "department": holiday.department,
            "start_date": holiday.start_date,
            "end_date": holiday.end_date,
            "holiday_type": h_type_val,
            "half_day_period": h_period_val,
            "route": "attendance",
        }

        import json
        payload_json = json.dumps(data_payload)

        # Batch insert NotificationLog
        logs_to_add = []
        for uid in target_user_ids:
            log_item = NotificationLog(
                user_id=uid,
                notification_type=NotificationType.ADMIN,
                channel_id="GO_ON_HOLIDAY",
                title=title,
                body=body,
                data_payload=payload_json,
                reference_date=holiday.start_date,
                status=NotificationDeliveryStatus.SENT,
                created_at=now_utc,
            )
            logs_to_add.append(log_item)

        db.bulk_save_objects(logs_to_add)
        db.commit()

        # Web Push dispatch
        devices_sent = 0
        tag = f"goon-holiday-{holiday.id}-{action.lower()}"
        for uid in target_user_ids:
            try:
                res = WebPushService.send_to_user(
                    db=db,
                    user_id=uid,
                    title=title,
                    body=body,
                    data={"route": "/attendance", "holiday_id": holiday.id},
                    tag=tag,
                )
                if res.get("sent", 0) > 0:
                    devices_sent += res["sent"]
            except Exception as e:
                logger.debug("[Holiday Notification] Push error for user %s: %s", uid, e)

        # FCM dispatch
        try:
            fcm_tokens = FCMService.get_active_tokens_for_users(db, list(target_user_ids))
            if fcm_tokens:
                FCMService.send_multicast(
                    tokens=fcm_tokens,
                    title=title,
                    body=body,
                    data={"route": "attendance", "holiday_id": str(holiday.id)},
                )
        except Exception as fcm_err:
            logger.debug("[Holiday Notification] FCM multicast error: %s", fcm_err)

        logger.info(
            "[Holiday Notification] Dispatched %s notification for holiday #%s to %s users.",
            action, holiday.id, len(target_user_ids)
        )

        return {
            "recipients_count": len(target_user_ids),
            "devices_sent": devices_sent,
            "title": title,
            "body": body,
        }
