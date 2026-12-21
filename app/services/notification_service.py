import json
import logging
import re
from datetime import datetime, date, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, case

from app.models.notification import (
    DeviceToken, NotificationLog, NotificationType, NotificationChannel,
    NotificationDeliveryStatus, ScheduledNotification,
)
from app.models.policy import SystemSetting
from app.models.academic import TimetableEntry, Period, FacultyAssignment, ClassSection, Subject, assignment_authorized_faculty
from app.models.student import Student
from app.models.user import User, Faculty, UserRole
from app.models.attendance import ClassSession, AttendanceStatus
from app.models.audit import AuditLog
from app.services.fcm_service import FCMService
from app.services.sync_bus import sync_bus

logger = logging.getLogger(__name__)

TIMEZONE_KOLKATA = ZoneInfo("Asia/Kolkata")

# Default notification settings keys & values
DEFAULT_NOTIFICATION_SETTINGS = {
    "notification.student_next_class_enabled": ("true", "Enable automatic next-class reminders for students"),
    "notification.student_next_class_lead_minutes": ("10", "Minutes before class to notify students (e.g. 5, 10, 15, 20, 30)"),
    "notification.faculty_next_class_enabled": ("true", "Enable automatic next-class reminders for faculty"),
    "notification.faculty_next_class_lead_minutes": ("15", "Minutes before class to notify faculty (e.g. 5, 10, 15, 20, 30)"),
    "notification.attendance_status_enabled": ("true", "Enable notifications for attendance markings and updates"),
    "notification.admin_announcements_enabled": ("true", "Enable custom broadcast announcements from admin"),
}


def get_kolkata_now() -> datetime:
    """Returns the current datetime in Asia/Kolkata timezone."""
    return datetime.now(TIMEZONE_KOLKATA)


def format_time_12hr(time_str: str) -> str:
    """Converts 24-hr HH:MM string to readable 12-hr format (e.g., '09:10' -> '9:10 AM', '13:40' -> '1:40 PM')."""
    try:
        t = datetime.strptime(time_str.strip(), "%H:%M")
        # Format as e.g. '9:10 AM' without leading zero on hour
        hour = t.hour % 12 or 12
        ampm = "AM" if t.hour < 12 else "PM"
        return f"{hour}:{t.minute:02d} {ampm}"
    except Exception:
        return time_str


def parse_hhmm(time_str: str) -> Tuple[int, int]:
    """Parses 'HH:MM' string to (hour, minute) integers."""
    parts = time_str.strip().split(":")
    return int(parts[0]), int(parts[1])


def is_break_or_lunch(subject_name: Optional[str], subject_code: Optional[str]) -> bool:
    """
    Checks if a period represents a break, lunch, or non-teaching interval.
    These must NEVER be targeted for next-class reminders.
    """
    s_name = (subject_name or "").lower()
    s_code = (subject_code or "").lower()
    excluded_keywords = ["break", "lunch", "interval", "recess", "tea"]
    return any(k in s_name or k in s_code for k in excluded_keywords)


def substitute_template(
    template_str: str,
    context: Dict[str, str],
) -> str:
    """
    Safely substitutes {{variable}} tags using values from context dictionary.
    Unknown or missing tags are replaced with empty string or left benignly.
    """
    result = template_str
    for key, val in context.items():
        result = re.sub(r"\{\{\s*" + re.escape(key) + r"\s*\}\}", str(val), result)
    # Remove any unreplaced {{variable}} safely
    result = re.sub(r"\{\{\s*[\w.-]+\s*\}\}", "", result)
    return result.strip()


class NotificationService:
    @staticmethod
    def get_settings(db: Session) -> Dict[str, Any]:
        """Returns current notification settings from SystemSetting table."""
        res = {}
        for key, (default_val, desc) in DEFAULT_NOTIFICATION_SETTINGS.items():
            setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
            val = setting.value if setting else default_val
            short_key = key.replace("notification.", "")
            if "enabled" in short_key:
                res[short_key] = val.lower() == "true"
            elif "lead_minutes" in short_key:
                try:
                    res[short_key] = int(val)
                except ValueError:
                    res[short_key] = int(default_val)
            else:
                res[short_key] = val
        return res

    @staticmethod
    def update_settings(db: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Updates notification settings in SystemSetting table."""
        for key_suffix, new_val in updates.items():
            if new_val is None:
                continue
            full_key = f"notification.{key_suffix}"
            if full_key in DEFAULT_NOTIFICATION_SETTINGS:
                setting = db.query(SystemSetting).filter(SystemSetting.key == full_key).first()
                str_val = str(new_val).lower() if isinstance(new_val, bool) else str(new_val)
                if setting:
                    setting.value = str_val
                    setting.updated_at = datetime.now(timezone.utc)
                else:
                    setting = SystemSetting(
                        key=full_key,
                        value=str_val,
                        description=DEFAULT_NOTIFICATION_SETTINGS[full_key][1],
                    )
                    db.add(setting)
        db.commit()
        return NotificationService.get_settings(db)

    @staticmethod
    def register_device_token(
        db: Session,
        user_id: int,
        token: str,
        platform: str = "android",
        device_name: Optional[str] = None,
    ) -> DeviceToken:
        """
        Registers or updates an FCM device token for a user.
        If the token exists for another user or inactive, updates ownership and reactivates.
        """
        token = token.strip()
        existing = db.query(DeviceToken).filter(DeviceToken.token == token).first()
        if existing:
            existing.user_id = user_id
            existing.platform = platform
            if device_name:
                existing.device_name = device_name
            existing.is_active = True
            existing.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(existing)
            return existing

        dev = DeviceToken(
            user_id=user_id,
            token=token,
            platform=platform,
            device_name=device_name,
            is_active=True,
        )
        db.add(dev)
        db.commit()
        db.refresh(dev)
        return dev

    @staticmethod
    def deactivate_device_token(db: Session, token: str, user_id: Optional[int] = None) -> bool:
        """Deactivates a device token (e.g. on logout), enforcing user ownership if user_id is provided."""
        token = token.strip()
        query = db.query(DeviceToken).filter(DeviceToken.token == token)
        if user_id is not None:
            query = query.filter(DeviceToken.user_id == user_id)
        updated = query.update({"is_active": False})
        db.commit()
        return updated > 0

    @staticmethod
    def _active_filter():
        """Active notifications belonging to a user (non-deleted; NULL is_deleted treated as active)."""
        return or_(NotificationLog.is_deleted == False, NotificationLog.is_deleted.is_(None))

    @staticmethod
    def _unread_filter():
        """Unread condition treating NULL is_read defensively as unread."""
        return or_(NotificationLog.is_read == False, NotificationLog.is_read.is_(None))

    @staticmethod
    def get_user_notification_counts(db: Session, user_id: int) -> Dict[str, int]:
        """Single authoritative notification counting service for all roles & endpoints.

        Policy:
        - TOTAL = active notifications owned by `user_id` (`is_deleted = False OR is_deleted IS NULL`).
        - UNREAD = active notifications for `user_id` where `is_read = False OR is_read IS NULL`.
        - READ = TOTAL - UNREAD (guaranteed `0 <= UNREAD <= TOTAL`).
        """
        row = (
            db.query(
                func.count(NotificationLog.id),
                func.coalesce(
                    func.sum(
                        case(
                            (NotificationService._unread_filter(), 1),
                            else_=0,
                        )
                    ),
                    0,
                ),
            )
            .filter(
                NotificationLog.user_id == user_id,
                NotificationService._active_filter(),
            )
            .one()
        )
        total_count = int(row[0] or 0)
        unread_count = max(0, min(total_count, int(row[1] or 0)))
        read_count = max(0, total_count - unread_count)
        return {
            "total_count": total_count,
            "unread_count": unread_count,
            "read_count": read_count,
        }

    @staticmethod
    def get_unread_count(db: Session, user_id: int) -> int:
        """Returns authoritative unread count for `user_id`, treating NULL as unread and excluding deleted items."""
        return NotificationService.get_user_notification_counts(db=db, user_id=user_id)["unread_count"]

    @staticmethod
    def get_user_notification_history(
        db: Session,
        user_id: int,
        skip: int = 0,
        limit: int = 50,
        unread_only: bool = False,
    ) -> List[NotificationLog]:
        """
        Returns notifications for the user, strictly excluding soft-deleted items.
        Sorted deterministically:
        1. Pinned notifications first (ordered by pinned_at.desc(), then created_at.desc())
        2. Unpinned notifications (ordered by created_at.desc())
        """
        query = db.query(NotificationLog).filter(
            NotificationLog.user_id == user_id,
            NotificationService._active_filter(),
        )
        if unread_only:
            query = query.filter(NotificationService._unread_filter())
        return (
            query
            .order_by(
                NotificationLog.is_pinned.desc(),
                NotificationLog.pinned_at.desc(),
                NotificationLog.created_at.desc(),
                NotificationLog.id.desc(),
            )
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def soft_delete_notification(db: Session, log_id: int, user_id: int) -> bool:
        """
        Soft-deletes a notification for the authenticated user so it never reappears
        in the user's inbox, while preserving audit/admin history.
        Strictly preserves pinned notifications (returns False if pinned).
        """
        log = db.query(NotificationLog).filter(
            NotificationLog.id == log_id,
            NotificationLog.user_id == user_id,
            NotificationLog.is_deleted == False,
        ).first()
        if not log:
            return False
        if log.is_pinned:
            # Pinned notifications are strictly protected from deletion
            return False
        log.is_deleted = True
        log.deleted_at = datetime.now(timezone.utc)
        db.commit()
        return True

    @staticmethod
    def delete_all_unpinned_notifications(db: Session, user_id: int) -> dict:
        """
        Transactional bulk soft-deletion of all unpinned notifications for the authenticated user.
        Strictly preserves every pinned notification.
        Preserves administrative audit history while ensuring unpinned notifications
        never reappear in the user's inbox, counts, or history.
        """
        try:
            now = datetime.now(timezone.utc)
            pinned_count = db.query(NotificationLog).filter(
                NotificationLog.user_id == user_id,
                NotificationLog.is_deleted == False,
                NotificationLog.is_pinned == True,
            ).count()

            unpinned_query = db.query(NotificationLog).filter(
                NotificationLog.user_id == user_id,
                NotificationLog.is_deleted == False,
                NotificationLog.is_pinned == False,
            )

            deleted_count = unpinned_query.update(
                {
                    NotificationLog.is_deleted: True,
                    NotificationLog.deleted_at: now,
                },
                synchronize_session="fetch",
            )
            db.commit()

            return {
                "success": True,
                "deleted_count": deleted_count,
                "pinned_preserved_count": pinned_count,
                "message": f"Successfully deleted {deleted_count} unpinned notification(s). Kept {pinned_count} pinned notification(s).",
            }
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def delete_all_read_notifications(db: Session, user_id: int) -> dict:
        """
        Transactional bulk soft-deletion of all read notifications for the authenticated user.
        Strictly preserves pinned notifications (even if marked read).
        """
        try:
            now = datetime.now(timezone.utc)
            pinned_read_count = db.query(NotificationLog).filter(
                NotificationLog.user_id == user_id,
                NotificationLog.is_deleted == False,
                NotificationLog.is_read == True,
                NotificationLog.is_pinned == True,
            ).count()

            read_unpinned_query = db.query(NotificationLog).filter(
                NotificationLog.user_id == user_id,
                NotificationLog.is_deleted == False,
                NotificationLog.is_read == True,
                NotificationLog.is_pinned == False,
            )

            deleted_count = read_unpinned_query.update(
                {
                    NotificationLog.is_deleted: True,
                    NotificationLog.deleted_at: now,
                },
                synchronize_session="fetch",
            )
            db.commit()

            return {
                "success": True,
                "deleted_count": deleted_count,
                "pinned_preserved_count": pinned_read_count,
                "message": f"Successfully deleted {deleted_count} read notification(s)." + (f" Kept {pinned_read_count} pinned notification(s)." if pinned_read_count else ""),
            }
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def pin_notification(db: Session, log_id: int, user_id: int) -> bool:
        """
        Pins a notification to the top for the authenticated user.
        """
        log = db.query(NotificationLog).filter(
            NotificationLog.id == log_id,
            NotificationLog.user_id == user_id,
            NotificationLog.is_deleted == False,
        ).first()
        if not log:
            return False
        log.is_pinned = True
        log.pinned_at = datetime.now(timezone.utc)
        db.commit()
        return True

    @staticmethod
    def unpin_notification(db: Session, log_id: int, user_id: int) -> bool:
        """
        Unpins a notification for the authenticated user.
        """
        log = db.query(NotificationLog).filter(
            NotificationLog.id == log_id,
            NotificationLog.user_id == user_id,
            NotificationLog.is_deleted == False,
        ).first()
        if not log:
            return False
        log.is_pinned = False
        log.pinned_at = None
        db.commit()
        return True

    @staticmethod
    def mark_notification_as_read(db: Session, log_id: int, user_id: int) -> bool:
        """Marks a specific active notification as read for the authenticated user."""
        log = db.query(NotificationLog).filter(
            NotificationLog.id == log_id,
            NotificationLog.user_id == user_id,
            NotificationService._active_filter(),
        ).first()
        if not log:
            return False
        if log.is_read is not True:
            log.is_read = True
            log.read_at = datetime.now(timezone.utc)
            db.commit()
        return True

    @staticmethod
    def mark_all_notifications_as_read(db: Session, user_id: int) -> int:
        """Marks all active unread (including NULL is_read) notifications as read for a user."""
        now = datetime.now(timezone.utc)
        updated = db.query(NotificationLog).filter(
            NotificationLog.user_id == user_id,
            NotificationService._unread_filter(),
            NotificationService._active_filter(),
        ).update({"is_read": True, "read_at": now}, synchronize_session="fetch")
        db.commit()
        return updated

    @staticmethod
    def get_user_device_tokens(db: Session, user_id: int) -> List[DeviceToken]:
        """Returns all active device tokens for a given user."""
        return db.query(DeviceToken).filter(DeviceToken.user_id == user_id, DeviceToken.is_active == True).all()

    @staticmethod
    def _evaluate_user_push_results(push_res: List[Dict[str, Any]]) -> Tuple[str, Optional[str]]:
        """Maps per-device FCM results to a truthful NotificationLog status and error note."""
        if not push_res:
            return (
                NotificationDeliveryStatus.STORED.value,
                "No active device registered. Stored in notification history.",
            )
        if any(r.get("success", False) for r in push_res):
            return NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, None
        if any(r.get("simulated", False) for r in push_res):
            return NotificationDeliveryStatus.SIMULATED.value, "Simulated push dispatch."
        if any(r.get("status") == "NOT_CONFIGURED" for r in push_res):
            return (
                NotificationDeliveryStatus.STORED.value,
                "Push notifications not sent: Firebase Admin SDK is not configured on server. Notification stored in in-app inbox.",
            )
        err_msgs = [r.get("error") for r in push_res if not r.get("success") and r.get("error")]
        err_note = "; ".join(err_msgs[:2]) if err_msgs else "Push notification delivery failed for user device(s)."
        return NotificationDeliveryStatus.FAILED.value, err_note

    @staticmethod
    def _classify_multicast_for_user(
        user_tokens: List[str],
        multicast_res: Dict[str, Any],
        web_push_sent: bool = False,
    ) -> Tuple[str, Optional[str]]:
        """Maps multicast FCM and Web Push delivery results to truthful NotificationLog status."""
        if web_push_sent and not user_tokens:
            return NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, None
        if not user_tokens:
            return (
                NotificationDeliveryStatus.STORED.value,
                "No active device registered. Stored in notification history.",
            )
        if multicast_res.get("simulated", False):
            return NotificationDeliveryStatus.SIMULATED.value, "Simulated push dispatch."
        if multicast_res.get("status") == "NOT_CONFIGURED":
            if web_push_sent:
                return NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, None
            return (
                NotificationDeliveryStatus.STORED.value,
                "Push notifications not sent: Firebase Admin SDK is not configured on server. Notification stored in in-app inbox.",
            )
        successful_tokens_set = set(multicast_res.get("successful_tokens", []))
        failed_tokens_set = set(multicast_res.get("failed_tokens", []))
        devices_sent_count = multicast_res.get("sent_count", 0)
        if any(t in successful_tokens_set for t in user_tokens) or web_push_sent:
            return NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, None
        if all(t in failed_tokens_set for t in user_tokens):
            return NotificationDeliveryStatus.FAILED.value, "Push notification delivery failed for user device(s)."
        if devices_sent_count > 0:
            return NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, None
        return NotificationDeliveryStatus.FAILED.value, "Push delivery failed."

    @staticmethod
    def find_student_next_class(
        db: Session,
        student: Student,
        current_dt: Optional[datetime] = None,
    ) -> Optional[Tuple[TimetableEntry, Period, Subject, ClassSection]]:
        """
        Finds the next upcoming teaching period for a student today,
        excluding breaks, lunch, and active holiday exemptions.
        """
        if not student.class_id:
            return None

        from app.services.holiday_service import HolidayService

        current_dt = current_dt or get_kolkata_now()
        date_str = current_dt.strftime("%Y-%m-%d")
        day_name = current_dt.strftime("%A")  # e.g., 'Monday'
        current_minutes = current_dt.hour * 60 + current_dt.minute
        stu_dept = getattr(student, "department", None)

        # Fetch timetable entries for the student's class section today
        entries = (
            db.query(TimetableEntry, Period, Subject, ClassSection)
            .join(Period, TimetableEntry.period_id == Period.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Subject, FacultyAssignment.subject_id == Subject.id)
            .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
            .filter(
                FacultyAssignment.class_id == student.class_id,
                TimetableEntry.day_of_week == day_name,
            )
            .order_by(Period.start_time.asc())
            .all()
        )

        for entry, period, subject, class_section in entries:
            # Exclude break and lunch
            if is_break_or_lunch(subject.name, subject.code):
                continue

            is_holiday, _ = HolidayService.is_slot_holiday_exempt(
                db=db,
                date_str=date_str,
                department=stu_dept,
                period_number=getattr(period, "period_number", None),
            )
            if is_holiday:
                continue

            sh, sm = parse_hhmm(period.start_time)
            period_start_minutes = sh * 60 + sm

            # Next class must be in the future
            if period_start_minutes > current_minutes:
                return entry, period, subject, class_section

        return None

    @staticmethod
    def find_faculty_next_class(
        db: Session,
        faculty: Faculty,
        current_dt: Optional[datetime] = None,
    ) -> Optional[Tuple[Optional[TimetableEntry], Period, Subject, ClassSection]]:
        """
        Finds the next upcoming teaching period for a faculty member today,
        excluding breaks, lunch, holidays, and periods covered by a substitute,
        while including classes assigned via active FacultySubstitution.
        """
        from app.models.hod import FacultySubstitution, SubstitutionStatus
        from app.services.holiday_service import HolidayService

        current_dt = current_dt or get_kolkata_now()
        date_str = current_dt.strftime("%Y-%m-%d")
        day_name = current_dt.strftime("%A")
        current_minutes = current_dt.hour * 60 + current_dt.minute
        fac_dept = getattr(faculty, "department", None)

        subs_today = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == date_str,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
                or_(
                    FacultySubstitution.absent_faculty_id == faculty.id,
                    FacultySubstitution.substitute_faculty_id == faculty.id,
                ),
            )
            .all()
        )
        absent_slots = {
            (s.period_id, s.class_id)
            for s in subs_today
            if s.absent_faculty_id == faculty.id
        }

        candidates: List[Tuple[int, Optional[TimetableEntry], Period, Subject, ClassSection]] = []

        # Fetch regular timetable entries for this faculty's assignments today
        entries = (
            db.query(TimetableEntry, Period, Subject, ClassSection, FacultyAssignment)
            .join(Period, TimetableEntry.period_id == Period.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Subject, FacultyAssignment.subject_id == Subject.id)
            .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
            .filter(TimetableEntry.day_of_week == day_name)
            .order_by(Period.start_time.asc())
            .all()
        )

        for entry, period, subject, class_section, assignment in entries:
            if not assignment.is_faculty_authorized(faculty.id):
                continue
            if (period.id, class_section.id) in absent_slots:
                continue
            if is_break_or_lunch(subject.name, subject.code):
                continue
            is_holiday, _ = HolidayService.is_slot_holiday_exempt(
                db=db,
                date_str=date_str,
                department=fac_dept,
                period_number=getattr(period, "period_number", None),
            )
            if is_holiday:
                continue

            sh, sm = parse_hhmm(period.start_time)
            period_start_minutes = sh * 60 + sm
            if period_start_minutes > current_minutes:
                candidates.append((period_start_minutes, entry, period, subject, class_section))

        # Include upcoming substitution duties assigned to this faculty today
        for sub in subs_today:
            if sub.substitute_faculty_id != faculty.id:
                continue
            period = sub.period
            subject = sub.subject
            class_section = sub.class_section
            if not (period and subject and class_section):
                continue
            if is_break_or_lunch(subject.name, subject.code):
                continue
            is_holiday, _ = HolidayService.is_slot_holiday_exempt(
                db=db,
                date_str=date_str,
                department=sub.department or fac_dept,
                period_number=getattr(period, "period_number", None),
            )
            if is_holiday:
                continue
            sh, sm = parse_hhmm(period.start_time)
            period_start_minutes = sh * 60 + sm
            if period_start_minutes > current_minutes:
                sub_entry = sub.timetable_entry
                if sub_entry is None:
                    sub_entry = (
                        db.query(TimetableEntry)
                        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                        .filter(
                            FacultyAssignment.class_id == sub.class_id,
                            TimetableEntry.period_id == sub.period_id,
                            TimetableEntry.day_of_week == day_name,
                        )
                        .first()
                    )
                candidates.append((period_start_minutes, sub_entry, period, subject, class_section))

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0])
        _, next_entry, next_period, next_subject, next_class = candidates[0]
        return next_entry, next_period, next_subject, next_class

    @staticmethod
    def check_and_send_next_class_reminders(
        db: Session,
        reference_dt: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Authoritative engine that checks timetable for both Students and Faculty
        and sends reminders within the configured lead time windows.
        Idempotent: will never send duplicate notifications for the same user, date, and period/timetable slot.
        """
        now_dt = reference_dt or get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")
        current_minutes = now_dt.hour * 60 + now_dt.minute

        settings = NotificationService.get_settings(db)
        student_enabled = settings.get("student_next_class_enabled", True)
        student_lead = settings.get("student_next_class_lead_minutes", 10)
        faculty_enabled = settings.get("faculty_next_class_enabled", True)
        faculty_lead = settings.get("faculty_next_class_lead_minutes", 15)

        student_sent = 0
        student_skipped = 0
        faculty_sent = 0
        faculty_skipped = 0
        details = []

        # -------------------------------------------------------------
        # 1. PROCESS STUDENT NEXT-CLASS REMINDERS
        # -------------------------------------------------------------
        if student_enabled:
            students = (
                db.query(Student)
                .filter(Student.is_active == True, Student.user_id != None)
                .all()
            )

            for stu in students:
                next_class_info = NotificationService.find_student_next_class(db, stu, now_dt)
                if not next_class_info:
                    continue

                entry, period, subject, class_sec = next_class_info
                sh, sm = parse_hhmm(period.start_time)
                start_minutes = sh * 60 + sm
                window_start = start_minutes - student_lead

                if window_start <= current_minutes < start_minutes:
                    already_sent = (
                        db.query(NotificationLog)
                        .filter(
                            NotificationLog.user_id == stu.user_id,
                            NotificationLog.notification_type == NotificationType.NEXT_CLASS_STUDENT.value,
                            NotificationLog.reference_date == date_str,
                            NotificationLog.timetable_entry_id == entry.id,
                        )
                        .first()
                    )

                    if already_sent:
                        student_skipped += 1
                        continue

                    time_12 = format_time_12hr(period.start_time)
                    subj_display = subject.name or subject.code
                    if entry.room:
                        body_msg = f"Your next class is {subj_display} — {period.name} at {time_12} in Room {entry.room}."
                    else:
                        body_msg = f"Your next class is {subj_display} — {period.name} at {time_12}."

                    title_msg = "Go-On • Next Class"
                    channel_id = NotificationChannel.GO_ON_NEXT_CLASS.value
                    data_payload = {
                        "type": "next_class",
                        "route": "student_timetable",
                        "period_id": str(period.id),
                        "timetable_entry_id": str(entry.id),
                        "subject": subj_display,
                    }

                    log = NotificationLog(
                        user_id=stu.user_id,
                        notification_type=NotificationType.NEXT_CLASS_STUDENT.value,
                        channel_id=channel_id,
                        title=title_msg,
                        body=body_msg,
                        data_payload=json.dumps(data_payload),
                        reference_date=date_str,
                        period_id=period.id,
                        timetable_entry_id=entry.id,
                        status=NotificationDeliveryStatus.STORED.value,
                    )
                    db.add(log)
                    db.flush()
                    data_payload["id"] = str(log.id)
                    data_payload["notification_id"] = str(log.id)
                    log.data_payload = json.dumps(data_payload)

                    push_res = FCMService.send_push_to_user_devices(
                        db=db,
                        user_id=stu.user_id,
                        title=title_msg,
                        body=body_msg,
                        data=data_payload,
                        channel_id=channel_id,
                        high_importance=True,
                    )

                    del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
                    log.status = del_status
                    log.error_message = err_note
                    db.commit()
                    sync_bus.publish(entity="notifications", action="NEXT_CLASS_REMINDER", user_id=stu.user_id)

                    student_sent += 1
                    details.append({
                        "user_id": stu.user_id,
                        "role": "STUDENT",
                        "roll_number": stu.roll_number,
                        "subject": subj_display,
                        "period": period.name,
                        "time": time_12,
                        "devices_notified": len(push_res),
                    })

        # -------------------------------------------------------------
        # 2. PROCESS FACULTY NEXT-CLASS REMINDERS
        # -------------------------------------------------------------
        if faculty_enabled:
            faculty_members = (
                db.query(Faculty)
                .join(User, Faculty.user_id == User.id)
                .filter(User.is_active == True, User.is_deleted == False, Faculty.is_deleted == False)
                .all()
            )

            for fac in faculty_members:
                next_class_info = NotificationService.find_faculty_next_class(db, fac, now_dt)
                if not next_class_info:
                    continue

                entry, period, subject, class_sec = next_class_info
                entry_id = entry.id if entry else None
                room_str = entry.room if entry and entry.room else None
                sh, sm = parse_hhmm(period.start_time)
                start_minutes = sh * 60 + sm
                window_start = start_minutes - faculty_lead

                if window_start <= current_minutes < start_minutes:
                    dup_q = db.query(NotificationLog).filter(
                        NotificationLog.user_id == fac.user_id,
                        NotificationLog.notification_type == NotificationType.NEXT_CLASS_FACULTY.value,
                        NotificationLog.reference_date == date_str,
                    )
                    if entry_id is not None:
                        dup_q = dup_q.filter(NotificationLog.timetable_entry_id == entry_id)
                    else:
                        dup_q = dup_q.filter(NotificationLog.period_id == period.id)
                    already_sent = dup_q.first()

                    if already_sent:
                        faculty_skipped += 1
                        continue

                    time_12 = format_time_12hr(period.start_time)
                    subj_display = subject.name or subject.code
                    class_name = class_sec.name
                    if room_str:
                        body_msg = f"Your next class is {subj_display} for {class_name}, {period.name} at {time_12} in Room {room_str}."
                    else:
                        body_msg = f"Your next class is {subj_display} for {class_name}, {period.name} at {time_12}."

                    title_msg = "Go-On • Next Class"
                    channel_id = NotificationChannel.GO_ON_NEXT_CLASS.value
                    data_payload = {
                        "type": "next_class",
                        "route": "faculty_attendance",
                        "period_id": str(period.id),
                        "timetable_entry_id": str(entry_id or ""),
                        "class_id": str(class_sec.id),
                        "subject": subj_display,
                    }

                    log = NotificationLog(
                        user_id=fac.user_id,
                        notification_type=NotificationType.NEXT_CLASS_FACULTY.value,
                        channel_id=channel_id,
                        title=title_msg,
                        body=body_msg,
                        data_payload=json.dumps(data_payload),
                        reference_date=date_str,
                        period_id=period.id,
                        timetable_entry_id=entry_id,
                        status=NotificationDeliveryStatus.STORED.value,
                    )
                    db.add(log)
                    db.flush()
                    data_payload["id"] = str(log.id)
                    data_payload["notification_id"] = str(log.id)
                    log.data_payload = json.dumps(data_payload)

                    push_res = FCMService.send_push_to_user_devices(
                        db=db,
                        user_id=fac.user_id,
                        title=title_msg,
                        body=body_msg,
                        data=data_payload,
                        channel_id=channel_id,
                        high_importance=True,
                    )

                    del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
                    log.status = del_status
                    log.error_message = err_note
                    db.commit()
                    sync_bus.publish(entity="notifications", action="NEXT_CLASS_REMINDER", user_id=fac.user_id)

                    faculty_sent += 1
                    details.append({
                        "user_id": fac.user_id,
                        "role": "FACULTY",
                        "employee_id": fac.employee_id,
                        "subject": subj_display,
                        "class_section": class_name,
                        "period": period.name,
                        "time": time_12,
                        "devices_notified": len(push_res),
                    })

        try:
            last_run_setting = db.query(SystemSetting).filter(SystemSetting.key == "notification.last_reminder_check_at").first()
            if last_run_setting:
                last_run_setting.value = now_dt.isoformat()
            else:
                db.add(SystemSetting(
                    key="notification.last_reminder_check_at",
                    value=now_dt.isoformat(),
                    description="Last heartbeat timestamp of Next-Class Reminder Engine",
                ))
            db.commit()
        except Exception:
            pass

        return {
            "date": date_str,
            "current_time": now_dt.strftime("%H:%M"),
            "timezone": "Asia/Kolkata",
            "student_reminders_sent": student_sent,
            "faculty_reminders_sent": faculty_sent,
            "student_reminders_skipped": student_skipped,
            "faculty_reminders_skipped": faculty_skipped,
            "details": details,
        }

    @staticmethod
    def send_attendance_marking_notifications(
        db: Session,
        session_id: int,
        records_data: List[Any],
        faculty_id: Optional[int] = None,
        acting_user_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Dispatches attendance notification alerts and records in-app notification logs
        for students marked Present, Absent, or On-Duty in a class session.
        Respects the 'notification.attendance_status_enabled' setting.
        Ensures idempotent updates if attendance is modified or corrected.
        """
        if not records_data:
            return {"sent": 0, "status": "no_records"}

        settings = NotificationService.get_settings(db)
        if not settings.get("attendance_status_enabled", True):
            logger.info("Attendance notifications are disabled in notification settings.")
            return {"sent": 0, "status": "disabled"}

        session = db.query(ClassSession).filter(ClassSession.id == session_id).first()
        if not session:
            logger.warning(f"ClassSession #{session_id} not found for attendance notification dispatch.")
            return {"sent": 0, "status": "session_not_found"}

        entry = session.timetable_entry
        period = entry.period if entry else None
        subject = entry.assignment.subject if (entry and entry.assignment) else None

        subj_display = (subject.name or subject.code) if subject else "Class"
        period_name = period.name if period else (f"Period {entry.period_id}" if entry else "Period")
        date_str = session.date
        now_utc = datetime.now(timezone.utc)

        marking_faculty = None
        if faculty_id:
            marking_faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
        if not marking_faculty:
            marking_faculty = getattr(session, "submitted_by_faculty", None) or getattr(session, "faculty", None)
        if not marking_faculty and getattr(session, "faculty_id", None):
            marking_faculty = db.query(Faculty).filter(Faculty.id == session.faculty_id).first()
        faculty_name = marking_faculty.full_name if marking_faculty and marking_faculty.full_name else "Faculty"

        sent_count = 0
        skipped_count = 0

        for r in records_data:
            sid = None
            raw_status = None
            od_r = None

            if isinstance(r, dict):
                sid = r.get("student_id")
                raw_status = r.get("status")
                od_r = r.get("od_reason")
            elif hasattr(r, "student_id"):
                sid = getattr(r, "student_id")
                raw_status = getattr(r, "status")
                od_r = getattr(r, "od_reason", None)
            else:
                continue

            if hasattr(raw_status, "value"):
                st_val = str(raw_status.value).upper()
            else:
                st_val = str(raw_status).upper() if raw_status is not None else ""

            # Only notify on confirmed marked statuses: PRESENT, ABSENT, OD
            if st_val not in ("PRESENT", "ABSENT", "OD"):
                skipped_count += 1
                continue

            student = db.query(Student).filter(Student.id == sid).first()
            if not student or not student.user_id:
                skipped_count += 1
                continue

            user = student.user
            if not user or not user.is_active:
                skipped_count += 1
                continue

            if st_val == "PRESENT":
                status_label = "Present"
                body = f"{faculty_name} marked you Present for {subj_display} ({period_name}) on {date_str}."
                is_high = False
            elif st_val == "ABSENT":
                status_label = "Absent"
                body = f"{faculty_name} marked you Absent for {subj_display} ({period_name}) on {date_str}. If this is an error, please contact your faculty/class advisor."
                is_high = True
            elif st_val == "OD":
                status_label = "On-Duty"
                reason_str = f" Reason: {od_r}." if od_r else ""
                body = f"{faculty_name} marked you On-Duty for {subj_display} ({period_name}) on {date_str}.{reason_str}"
                is_high = False

            title = f"Go-On — Attendance: {status_label}"
            data_payload = {
                "type": "attendance",
                "route": "student_attendance",
                "status": st_val,
                "subject": subj_display,
                "period": period_name,
                "date": date_str,
                "student_id": str(student.id),
                "roll_number": str(student.roll_number or ""),
                "period_id": str(period.id) if period else "",
                "timetable_entry_id": str(entry.id) if entry else "",
                "session_id": str(session.id),
                "faculty_id": str(marking_faculty.id) if marking_faculty else (str(faculty_id) if faculty_id else ""),
                "faculty_name": faculty_name,
                "created_at_utc": now_utc.isoformat(),
            }

            # 1. Create or reuse NotificationLog first so push carries its ID for mark-as-read on tap
            existing_log = (
                db.query(NotificationLog)
                .filter(
                    NotificationLog.user_id == user.id,
                    NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
                    NotificationLog.reference_date == date_str,
                    NotificationLog.timetable_entry_id == (entry.id if entry else None),
                )
                .first()
            )
            if existing_log:
                target_log = existing_log
                target_log.title = title
                target_log.body = body
                target_log.is_read = False
                target_log.is_deleted = False
                target_log.created_at = now_utc
            else:
                target_log = NotificationLog(
                    user_id=user.id,
                    notification_type=NotificationType.ATTENDANCE.value,
                    channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
                    title=title,
                    body=body,
                    data_payload=json.dumps(data_payload),
                    reference_date=date_str,
                    period_id=period.id if period else None,
                    timetable_entry_id=entry.id if entry else None,
                    status=NotificationDeliveryStatus.STORED.value,
                    is_read=False,
                    created_at=now_utc,
                )
                db.add(target_log)
            db.flush()
            data_payload["id"] = str(target_log.id)
            data_payload["notification_id"] = str(target_log.id)
            target_log.data_payload = json.dumps(data_payload)

            # 2. Dispatch push notification via FCM (which also dispatches single deduplicated Web Push)
            push_res = FCMService.send_push_to_user_devices(
                db=db,
                user_id=user.id,
                title=title,
                body=body,
                data=data_payload,
                channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
                high_importance=is_high,
            )

            # 3. Determine truthful delivery status
            del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
            target_log.status = del_status
            target_log.error_message = err_note

            sent_count += 1

        db.commit()
        if sent_count > 0:
            sync_bus.publish(entity="notifications", action="ATTENDANCE_ALERT", entity_id=session_id)
        return {
            "sent": sent_count,
            "skipped": skipped_count,
            "session_id": session_id,
            "date": date_str,
        }

    @staticmethod
    def send_attendance_status_change_notification(
        db: Session,
        record: Any,
        old_status: Any,
        new_status: Any,
        actor_name: str = "Administrator",
    ) -> Optional[Dict[str, Any]]:
        """
        Sends an in-app NotificationLog + FCM push when a student's attendance
        record status changes (e.g. via Super Admin correction or edit).
        Respects 'notification.attendance_status_enabled'.
        """
        settings = NotificationService.get_settings(db)
        if not settings.get("attendance_status_enabled", True):
            return {"sent": 0, "skipped": 1, "reason": "disabled"}

        old_val = (old_status.value if hasattr(old_status, "value") else str(old_status)).upper().strip()
        new_val = (new_status.value if hasattr(new_status, "value") else str(new_status)).upper().strip()

        if not new_val or old_val == new_val:
            return {"sent": 0, "skipped": 1, "reason": "unchanged"}

        if new_val not in ("PRESENT", "ABSENT", "OD"):
            return {"sent": 0, "skipped": 1, "reason": f"non-notifiable target status: {new_val}"}

        student = getattr(record, "student", None)
        if not student:
            student = db.query(Student).filter(Student.id == getattr(record, "student_id", None)).first()
        if not student or not student.user_id:
            return {"sent": 0, "skipped": 1, "reason": "no_student_user"}

        user = getattr(student, "user", None) or db.query(User).filter(User.id == student.user_id).first()
        if not user or not user.is_active:
            return {"sent": 0, "skipped": 1, "reason": "inactive_user"}

        session = getattr(record, "session", None)
        if not session and getattr(record, "session_id", None):
            session = db.query(ClassSession).filter(ClassSession.id == record.session_id).first()

        date_str = session.date if session and session.date else get_kolkata_now().strftime("%Y-%m-%d")
        try:
            dt_obj = datetime.strptime(date_str, "%Y-%m-%d")
            friendly_date = f"{dt_obj.day} {dt_obj.strftime('%b')}"
        except Exception:
            friendly_date = date_str

        entry = getattr(session, "timetable_entry", None) if session else None
        period = getattr(entry, "period", None) if entry else None
        assignment = getattr(entry, "assignment", None) if entry else None
        subject = getattr(assignment, "subject", None) if assignment else None

        subj_display = (subject.code or subject.name) if subject else "Class"

        title_labels = {
            "PRESENT": "Present",
            "ABSENT": "Absent",
            "OD": "On-Duty",
        }
        body_labels = {
            "PRESENT": "Present",
            "ABSENT": "Absent",
            "OD": "OD",
            "UNCERTAIN": "Uncertain",
            "NOT_ENTERED": "Not Entered",
        }

        new_title_label = title_labels.get(new_val, new_val.title())
        old_body_label = body_labels.get(old_val, old_val)
        new_body_label = body_labels.get(new_val, new_val)

        title = f"Go-On • Attendance: {new_title_label}"
        body = (
            f"Your attendance for {subj_display} on {friendly_date} "
            f"has been updated from {old_body_label} to {new_body_label}."
        )
        od_reason = getattr(record, "od_reason", None)
        if new_val == "OD" and od_reason:
            body = f"{body} Reason: {od_reason}"

        now_utc = datetime.now(timezone.utc)
        is_high = new_val in ("ABSENT", "OD")
        data_payload = {
            "type": "attendance",
            "route": "student_attendance",
            "status": new_val,
            "previous_status": old_val,
            "subject": subj_display,
            "date": date_str,
            "record_id": str(getattr(record, "id", "")),
            "session_id": str(session.id) if session else "",
            "actor_name": actor_name or "Administrator",
        }

        target_log = NotificationLog(
            user_id=user.id,
            notification_type=NotificationType.ATTENDANCE.value,
            channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
            title=title,
            body=body,
            data_payload=json.dumps(data_payload),
            reference_date=date_str,
            period_id=period.id if period else None,
            timetable_entry_id=entry.id if entry else None,
            status=NotificationDeliveryStatus.STORED.value,
            is_read=False,
            created_at=now_utc,
        )
        db.add(target_log)
        db.flush()

        data_payload["id"] = str(target_log.id)
        data_payload["notification_id"] = str(target_log.id)
        target_log.data_payload = json.dumps(data_payload)

        push_res = FCMService.send_push_to_user_devices(
            db=db,
            user_id=user.id,
            title=title,
            body=body,
            data=data_payload,
            channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
            high_importance=is_high,
        )

        del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
        target_log.status = del_status
        target_log.error_message = err_note
        db.commit()
        sync_bus.publish(entity="notifications", action="ATTENDANCE_STATUS_CHANGE", entity_id=target_log.id, user_id=user.id)

        return {
            "sent": 1,
            "skipped": 0,
            "notification_id": target_log.id,
            "delivery_status": del_status,
        }

    @staticmethod
    def _resolve_department_recipient_users(
        db: Session,
        audience: str,
        target_id: Optional[str],
    ) -> List[User]:
        if not target_id or not str(target_id).strip():
            raise ValueError("Target department identifier required for DEPARTMENT target type")
        dept_clean = str(target_id).strip().lower()
        user_ids: Set[int] = set()

        if audience in ("STUDENT", "ALL"):
            stu_rows = (
                db.query(Student.user_id)
                .join(User, Student.user_id == User.id)
                .filter(
                    Student.is_deleted == False,
                    Student.is_active == True,
                    User.is_active == True,
                    User.is_deleted == False,
                    func.lower(Student.department) == dept_clean,
                )
                .all()
            )
            user_ids.update(r[0] for r in stu_rows if r[0])

        if audience in ("FACULTY", "HOD", "ALL"):
            fac_q = (
                db.query(Faculty.user_id)
                .join(User, Faculty.user_id == User.id)
                .filter(
                    Faculty.is_deleted == False,
                    User.is_active == True,
                    User.is_deleted == False,
                    func.lower(Faculty.department) == dept_clean,
                )
            )
            if audience == "FACULTY":
                fac_q = fac_q.filter(User.role == UserRole.FACULTY)
            elif audience == "HOD":
                fac_q = fac_q.filter(User.role == UserRole.HOD)
            user_ids.update(r[0] for r in fac_q.all() if r[0])

        if not user_ids:
            raise ValueError(f"No active {audience.lower()} recipients found in department '{target_id}'")

        return (
            db.query(User)
            .filter(User.id.in_(list(user_ids)), User.is_active == True, User.is_deleted == False)
            .all()
        )

    @staticmethod
    def _dispatch_notification_to_recipients(
        db: Session,
        admin_user: Optional[User],
        audience: str,
        target_type: str,
        target_id: Optional[str],
        title: str,
        body: str,
        channel: str = "GO_ON_ADMIN",
        priority: str = "NORMAL",
        route: Optional[str] = None,
        template_vars: Optional[Dict[str, str]] = None,
        extra_data: Optional[Dict[str, Any]] = None,
        defer_web_push: bool = False,
    ) -> Dict[str, Any]:
        """
        Internal dispatcher resolving recipients, performing template substitution,
        creating persistent in-app logs + idempotent Web Push outbox jobs, and dispatching pushes.
        """
        raw_aud = audience.strip().upper()
        if raw_aud in ("STUDENT", "STUDENTS"):
            audience = "STUDENT"
        elif raw_aud in ("FACULTY", "STAFF"):
            audience = "FACULTY"
        elif raw_aud in ("HOD", "HODS"):
            audience = "HOD"
        elif raw_aud in ("PRINCIPAL",):
            audience = "PRINCIPAL"
        elif raw_aud in ("ADMIN", "SUPER_ADMIN", "SUPERADMIN"):
            audience = "ADMIN"
        elif raw_aud in ("ALL", "COLLEGE", "EVERYONE"):
            audience = "ALL"
        else:
            audience = raw_aud
        target_type = target_type.strip().upper()
        channel = channel.strip()
        is_high = priority.strip().upper() == "HIGH"
        safe_route = route.strip() if route else "profile"

        allowed_routes = {
            "student_timetable", "student_attendance", "faculty_timetable", "faculty_attendance",
            "reports", "profile", "admin_biometrics", "announcements", "dashboard",
            "notifications", "support_tickets",
        }
        if safe_route not in allowed_routes:
            safe_route = "profile"

        recipient_users: List[User] = []

        if target_type == "DEPARTMENT":
            if audience in ("PRINCIPAL", "ADMIN"):
                raise ValueError(f"DEPARTMENT targeting is not applicable for audience '{audience}'")
            recipient_users = NotificationService._resolve_department_recipient_users(
                db=db, audience=audience, target_id=target_id
            )
        elif audience == "STUDENT":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.role == UserRole.STUDENT, User.is_active == True, User.is_deleted == False)
                    .all()
                )
            elif target_type == "CLASS":
                if not target_id:
                    raise ValueError("Target class identifier required for CLASS target type")
                target_clean = str(target_id).strip()
                students_query = db.query(Student).join(User, Student.user_id == User.id).filter(
                    Student.is_deleted == False,
                    Student.is_active == True,
                    User.is_active == True,
                    User.is_deleted == False,
                )
                if target_clean.isdigit():
                    students_query = students_query.filter(Student.class_id == int(target_clean))
                else:
                    students_query = students_query.join(ClassSection, Student.class_id == ClassSection.id).filter(
                        func.lower(ClassSection.name) == target_clean.lower()
                    )
                students = students_query.all()
                recipient_users = [s.user for s in students if s.user and s.user.is_active]
                if not recipient_users:
                    raise ValueError(f"No active students found in class '{target_id}'")
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                # 1. Match roll number or username (case-insensitive)
                u = (
                    db.query(User)
                    .join(Student, Student.user_id == User.id)
                    .filter(
                        User.role == UserRole.STUDENT,
                        User.is_active == True,
                        User.is_deleted == False,
                        Student.is_deleted == False,
                        or_(
                            func.lower(User.username) == target_clean.lower(),
                            func.lower(Student.roll_number) == target_clean.lower(),
                        )
                    )
                    .first()
                )
                # 2. If numeric, check User.id or Student.id
                if not u and target_clean.isdigit():
                    num_id = int(target_clean)
                    u = db.query(User).filter(
                        User.id == num_id,
                        User.role == UserRole.STUDENT,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                    if not u:
                        s = db.query(Student).filter(Student.id == num_id, Student.is_deleted == False).first()
                        if s and s.user and s.user.is_active and not s.user.is_deleted:
                            u = s.user
                if not u:
                    raise ValueError(f"Student user '{target_id}' not found")
                recipient_users = [u]

        elif audience == "FACULTY":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .join(Faculty, Faculty.user_id == User.id)
                    .filter(
                        User.role == UserRole.FACULTY,
                        User.is_active == True,
                        User.is_deleted == False,
                        Faculty.is_deleted == False,
                    )
                    .all()
                )
            elif target_type == "CLASS":
                if not target_id:
                    raise ValueError("Target class identifier required for CLASS target type")
                target_clean = str(target_id).strip()
                assignments_query = db.query(FacultyAssignment)
                if target_clean.isdigit():
                    assignments_query = assignments_query.filter(FacultyAssignment.class_id == int(target_clean))
                else:
                    assignments_query = assignments_query.join(ClassSection, FacultyAssignment.class_id == ClassSection.id).filter(
                        func.lower(ClassSection.name) == target_clean.lower()
                    )
                assignments = assignments_query.all()
                user_ids = set()
                for a in assignments:
                    if a.faculty and not a.faculty.is_deleted and a.faculty.user_id:
                        user_ids.add(a.faculty.user_id)
                    for f in a.authorized_faculty:
                        if not f.is_deleted and f.user_id:
                            user_ids.add(f.user_id)
                recipient_users = db.query(User).filter(
                    User.id.in_(user_ids),
                    User.is_active == True,
                    User.is_deleted == False,
                ).all()
                if not recipient_users:
                    raise ValueError(f"No active faculty assigned to class '{target_id}'")
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                # 1. Match employee_id or username (case-insensitive)
                u = (
                    db.query(User)
                    .join(Faculty, Faculty.user_id == User.id)
                    .filter(
                        User.role == UserRole.FACULTY,
                        User.is_active == True,
                        User.is_deleted == False,
                        Faculty.is_deleted == False,
                        or_(
                            func.lower(User.username) == target_clean.lower(),
                            func.lower(Faculty.employee_id) == target_clean.lower(),
                        )
                    )
                    .first()
                )
                # 2. If numeric, check User.id or Faculty.id
                if not u and target_clean.isdigit():
                    num_id = int(target_clean)
                    u = db.query(User).filter(
                        User.id == num_id,
                        User.role == UserRole.FACULTY,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                    if not u:
                        f = db.query(Faculty).filter(Faculty.id == num_id, Faculty.is_deleted == False).first()
                        if f and f.user and f.user.is_active and not f.user.is_deleted:
                            u = f.user
                if not u:
                    raise ValueError(f"Faculty user '{target_id}' not found")
                recipient_users = [u]

        elif audience == "HOD":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.role == UserRole.HOD, User.is_active == True, User.is_deleted == False)
                    .all()
                )
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                u = db.query(User).filter(
                    User.role == UserRole.HOD,
                    User.is_active == True,
                    User.is_deleted == False,
                    func.lower(User.username) == target_clean.lower()
                ).first()
                if not u and target_clean.isdigit():
                    u = db.query(User).filter(
                        User.id == int(target_clean),
                        User.role == UserRole.HOD,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                if u:
                    recipient_users = [u]
                else:
                    raise ValueError(f"HOD user '{target_id}' not found")
        elif audience == "PRINCIPAL":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.role == UserRole.PRINCIPAL, User.is_active == True, User.is_deleted == False)
                    .all()
                )
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                u = db.query(User).filter(
                    User.role == UserRole.PRINCIPAL,
                    User.is_active == True,
                    User.is_deleted == False,
                    func.lower(User.username) == target_clean.lower(),
                ).first()
                if not u and target_clean.isdigit():
                    u = db.query(User).filter(
                        User.id == int(target_clean),
                        User.role == UserRole.PRINCIPAL,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                if u:
                    recipient_users = [u]
                else:
                    raise ValueError(f"Principal user '{target_id}' not found")
        elif audience == "ADMIN":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.role == UserRole.ADMIN, User.is_active == True, User.is_deleted == False)
                    .all()
                )
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                u = db.query(User).filter(
                    User.role == UserRole.ADMIN,
                    User.is_active == True,
                    User.is_deleted == False,
                    func.lower(User.username) == target_clean.lower(),
                ).first()
                if not u and target_clean.isdigit():
                    u = db.query(User).filter(
                        User.id == int(target_clean),
                        User.role == UserRole.ADMIN,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                if u:
                    recipient_users = [u]
                else:
                    raise ValueError(f"Admin user '{target_id}' not found")
        elif audience == "ALL":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.is_active == True, User.is_deleted == False)
                    .all()
                )
            elif target_type == "CLASS":
                target_clean = str(target_id).strip()
                sq = db.query(Student).join(User, Student.user_id == User.id).filter(
                    Student.is_deleted == False,
                    Student.is_active == True,
                    User.is_active == True,
                    User.is_deleted == False,
                )
                if target_clean.isdigit():
                    sq = sq.filter(Student.class_id == int(target_clean))
                else:
                    sq = sq.join(ClassSection, Student.class_id == ClassSection.id).filter(
                        func.lower(ClassSection.name) == target_clean.lower()
                    )
                stus = sq.all()
                aq = db.query(FacultyAssignment)
                if target_clean.isdigit():
                    aq = aq.filter(FacultyAssignment.class_id == int(target_clean))
                else:
                    aq = aq.join(ClassSection, FacultyAssignment.class_id == ClassSection.id).filter(
                        func.lower(ClassSection.name) == target_clean.lower()
                    )
                assigns = aq.all()
                u_ids = {s.user_id for s in stus if s.user_id}
                for a in assigns:
                    if a.faculty and not a.faculty.is_deleted and a.faculty.user_id:
                        u_ids.add(a.faculty.user_id)
                    for f in a.authorized_faculty:
                        if not f.is_deleted and f.user_id:
                            u_ids.add(f.user_id)
                recipient_users = db.query(User).filter(
                    User.id.in_(u_ids),
                    User.is_active == True,
                    User.is_deleted == False,
                ).all()
                if not recipient_users:
                    raise ValueError(f"No active recipients found for class '{target_id}'")
            elif target_type == "USER" and target_id:
                target_clean = str(target_id).strip()
                u = db.query(User).filter(
                    func.lower(User.username) == target_clean.lower(),
                    User.is_active == True,
                    User.is_deleted == False,
                ).first()
                if not u:
                    u = (
                        db.query(User)
                        .join(Faculty, Faculty.user_id == User.id)
                        .filter(
                            func.lower(Faculty.employee_id) == target_clean.lower(),
                            User.is_active == True,
                            User.is_deleted == False,
                            Faculty.is_deleted == False,
                        )
                        .first()
                    )
                if not u:
                    u = (
                        db.query(User)
                        .join(Student, Student.user_id == User.id)
                        .filter(
                            func.lower(Student.roll_number) == target_clean.lower(),
                            User.is_active == True,
                            User.is_deleted == False,
                            Student.is_deleted == False,
                        )
                        .first()
                    )
                if not u and target_clean.isdigit():
                    num_id = int(target_clean)
                    u = db.query(User).filter(
                        User.id == num_id,
                        User.is_active == True,
                        User.is_deleted == False,
                    ).first()
                    if not u:
                        f = db.query(Faculty).filter(Faculty.id == num_id, Faculty.is_deleted == False).first()
                        if f and f.user and f.user.is_active and not f.user.is_deleted:
                            u = f.user
                    if not u:
                        s = db.query(Student).filter(Student.id == num_id, Student.is_deleted == False).first()
                        if s and s.user and s.user.is_active and not s.user.is_deleted:
                            u = s.user
                if not u:
                    raise ValueError(f"Target user '{target_id}' not found")
                recipient_users = [u]

        base_vars = template_vars or {}
        now_dt = get_kolkata_now()
        base_vars.setdefault("date", now_dt.strftime("%d-%m-%Y"))

        recipients_count = len(recipient_users)
        date_str = now_dt.strftime("%Y-%m-%d")

        devices_targeted_count = 0
        devices_sent_count = 0
        devices_failed_count = 0
        deactivated_tokens_count = 0
        is_simulated = False
        is_not_configured = False

        # Pre-fetch active native FCM device tokens AND Web Push subscriptions in bulk
        user_ids = [u.id for u in recipient_users]
        active_tokens = (
            db.query(DeviceToken)
            .filter(DeviceToken.user_id.in_(user_ids), DeviceToken.is_active == True)
            .all()
        )
        tokens_by_user: Dict[int, List[DeviceToken]] = {}
        for dev in active_tokens:
            tokens_by_user.setdefault(dev.user_id, []).append(dev)

        from app.models.notification import WebPushSubscription
        from app.services.push_outbox_service import PushOutboxService

        active_web_subs = (
            db.query(WebPushSubscription)
            .filter(WebPushSubscription.user_id.in_(user_ids), WebPushSubscription.is_active == True)
            .all()
        )
        web_subs_by_user: Dict[int, List[WebPushSubscription]] = {}
        for sub in active_web_subs:
            web_subs_by_user.setdefault(sub.user_id, []).append(sub)

        fcm_tokens_found_count = len({dev.token for dev in active_tokens if dev.token})
        web_subs_found_count = len(active_web_subs)
        fcm_attempted_count = 0
        fcm_accepted_count_raw = 0
        fcm_failed_count = 0
        web_push_attempted = 0
        web_push_accepted = 0
        web_push_failed = 0
        web_push_queued = 0
        outbox_batch_id: Optional[str] = None
        outbox_entries: List[Dict[str, Any]] = []

        # Check if personalized template substitution is needed
        has_per_user_vars = any(tag in title or tag in body for tag in ["{{name}}", "{{class_name}}", "{{roll_number}}", "{{employee_id}}"])

        logs_to_add: List[NotificationLog] = []

        if not has_per_user_vars:
            # Common broadcast message across all recipients
            resolved_title = substitute_template(title, base_vars)
            resolved_body = substitute_template(body, base_vars)

            data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
                "channel_id": channel,
                "event_created_at_utc": now_dt.isoformat(),
            }
            if extra_data:
                data_payload.update(extra_data)

            single_user_log = None
            if len(recipient_users) == 1:
                single_user_log = NotificationLog(
                    user_id=recipient_users[0].id,
                    notification_type=NotificationType.ADMIN.value,
                    channel_id=channel,
                    title=resolved_title,
                    body=resolved_body,
                    data_payload=json.dumps(data_payload),
                    reference_date=date_str,
                    status=NotificationDeliveryStatus.STORED.value,
                    is_read=False,
                )
                db.add(single_user_log)
                db.flush()
                data_payload["id"] = str(single_user_log.id)
                data_payload["notification_id"] = str(single_user_log.id)
                single_user_log.data_payload = json.dumps(data_payload)

            all_token_strings = list({dev.token for dev in active_tokens if dev.token})
            created_broadcast_logs: List[NotificationLog] = []
            payload_json_common = json.dumps(data_payload)
            for user in recipient_users:
                if single_user_log is not None and user.id == single_user_log.user_id:
                    created_broadcast_logs.append(single_user_log)
                else:
                    log = NotificationLog(
                        user_id=user.id,
                        notification_type=NotificationType.ADMIN.value,
                        channel_id=channel,
                        title=resolved_title,
                        body=resolved_body,
                        data_payload=payload_json_common,
                        reference_date=date_str,
                        status=NotificationDeliveryStatus.STORED.value,
                        is_read=False,
                    )
                    db.add(log)
                    created_broadcast_logs.append(log)
            db.commit()

            for log in created_broadcast_logs:
                db.flush()
                try:
                    p_obj = json.loads(log.data_payload or "{}")
                except Exception:
                    p_obj = dict(data_payload)
                p_obj["id"] = str(log.id)
                p_obj["notification_id"] = str(log.id)
                log.data_payload = json.dumps(p_obj)
                for sub in web_subs_by_user.get(log.user_id, []):
                    outbox_entries.append(
                        {
                            "notification_log_id": log.id,
                            "user_id": log.user_id,
                            "subscription_id": sub.id,
                            "title": resolved_title,
                            "body": resolved_body,
                            "data": p_obj,
                            "tag": f"goon-{log.id}",
                        }
                    )

            multicast_res = {
                "total_tokens": 0,
                "sent_count": 0,
                "failed_count": 0,
                "deactivated_tokens": 0,
                "simulated": False,
            }
            if all_token_strings:
                multicast_res = FCMService.send_multicast_push(
                    db=db,
                    tokens=all_token_strings,
                    title=resolved_title,
                    body=resolved_body,
                    data=data_payload,
                    channel_id=channel,
                    high_importance=is_high,
                )

            fcm_attempted_count = multicast_res.get("total_tokens", 0)
            fcm_accepted_count_raw = multicast_res.get("sent_count", 0)
            fcm_failed_count = multicast_res.get("failed_count", 0)
            deactivated_tokens_count = multicast_res.get("deactivated_tokens", 0)
            is_simulated = bool(multicast_res.get("simulated", False))
            if multicast_res.get("status") == "NOT_CONFIGURED":
                is_not_configured = True

            # Enqueue Web Push jobs into persistent outbox
            if outbox_entries:
                enq = PushOutboxService.enqueue_web_push_jobs(db=db, entries=outbox_entries)
                outbox_batch_id = enq.get("batch_id")
                if defer_web_push:
                    web_push_queued = enq.get("enqueued", 0)
                else:
                    drain = PushOutboxService.process_pending_jobs(
                        db=db,
                        batch_size=max(len(outbox_entries) + 10, 50),
                        batch_id=outbox_batch_id,
                    )
                    web_push_attempted = drain.get("attempted", 0)
                    web_push_accepted = drain.get("accepted", 0)
                    web_push_failed = drain.get("failed", 0) + drain.get("expired", 0)
                    deactivated_tokens_count += drain.get("expired", 0)

            for log in created_broadcast_logs:
                user_tokens = [dev.token for dev in tokens_by_user.get(log.user_id, []) if dev.token]
                del_status, err_note = NotificationService._classify_multicast_for_user(
                    user_tokens=user_tokens,
                    multicast_res=multicast_res,
                    web_push_sent=False,
                )
                if log.status == NotificationDeliveryStatus.STORED.value:
                    log.status = del_status
                    log.error_message = err_note

            devices_targeted_count = fcm_tokens_found_count + web_subs_found_count
            devices_sent_count = fcm_accepted_count_raw + web_push_accepted
            devices_failed_count = fcm_failed_count + web_push_failed
        else:
            # Personalized per-user messages
            base_data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
                "channel_id": channel,
                "event_created_at_utc": now_dt.isoformat(),
            }
            if extra_data:
                base_data_payload.update(extra_data)
            for user in recipient_users:
                user_vars = dict(base_vars)
                user_vars.setdefault("name", user.username)
                if user.role == UserRole.STUDENT and user.student_profile:
                    user_vars["name"] = user.student_profile.full_name
                    if user.student_profile.class_section:
                        user_vars.setdefault("class_name", user.student_profile.class_section.name)
                elif getattr(user, "faculty_profile", None) and user.faculty_profile.full_name:
                    user_vars["name"] = user.faculty_profile.full_name

                resolved_title = substitute_template(title, user_vars)
                resolved_body = substitute_template(body, user_vars)

                user_data = dict(base_data_payload)
                log = NotificationLog(
                    user_id=user.id,
                    notification_type=NotificationType.ADMIN.value,
                    channel_id=channel,
                    title=resolved_title,
                    body=resolved_body,
                    data_payload=json.dumps(user_data),
                    reference_date=date_str,
                    status=NotificationDeliveryStatus.STORED.value,
                    is_read=False,
                )
                db.add(log)
                db.flush()
                user_data["id"] = str(log.id)
                user_data["notification_id"] = str(log.id)
                log.data_payload = json.dumps(user_data)

                user_devices = tokens_by_user.get(user.id, [])
                push_results = []
                for dev in user_devices:
                    devices_targeted_count += 1
                    fcm_attempted_count += 1
                    res = FCMService.send_push_to_token(
                        db=db,
                        token=dev.token,
                        title=resolved_title,
                        body=resolved_body,
                        data=user_data,
                        channel_id=channel,
                        high_importance=is_high,
                    )
                    push_results.append(res)
                    if res.get("success"):
                        devices_sent_count += 1
                        fcm_accepted_count_raw += 1
                    elif res.get("status") == "NOT_CONFIGURED":
                        is_not_configured = True
                    else:
                        devices_failed_count += 1
                        fcm_failed_count += 1
                    if res.get("simulated", False):
                        is_simulated = True
                    if res.get("deactivated"):
                        deactivated_tokens_count += 1

                for sub in web_subs_by_user.get(user.id, []):
                    devices_targeted_count += 1
                    outbox_entries.append(
                        {
                            "notification_log_id": log.id,
                            "user_id": user.id,
                            "subscription_id": sub.id,
                            "title": resolved_title,
                            "body": resolved_body,
                            "data": user_data,
                            "tag": f"goon-{log.id}",
                        }
                    )

                delivery_status, error_msg = NotificationService._evaluate_user_push_results(push_results)
                log.status = delivery_status
                log.error_message = error_msg

            if outbox_entries:
                enq = PushOutboxService.enqueue_web_push_jobs(db=db, entries=outbox_entries)
                outbox_batch_id = enq.get("batch_id")
                if defer_web_push:
                    web_push_queued = enq.get("enqueued", 0)
                else:
                    drain = PushOutboxService.process_pending_jobs(
                        db=db,
                        batch_size=max(len(outbox_entries) + 10, 50),
                        batch_id=outbox_batch_id,
                    )
                    web_push_attempted = drain.get("attempted", 0)
                    web_push_accepted = drain.get("accepted", 0)
                    web_push_failed = drain.get("failed", 0) + drain.get("expired", 0)
                    devices_sent_count += web_push_accepted
                    devices_failed_count += web_push_failed
                    deactivated_tokens_count += drain.get("expired", 0)

        if logs_to_add:
            db.add_all(logs_to_add)
        db.commit()

        covered_user_ids = {u.id for u in recipient_users if tokens_by_user.get(u.id) or web_subs_by_user.get(u.id)}
        recipients_without_tokens_count = sum(1 for u in recipient_users if u.id not in covered_user_ids)
        active_subscriptions_found_total = fcm_tokens_found_count + web_subs_found_count
        total_push_attempted = fcm_attempted_count + web_push_attempted
        total_push_accepted = fcm_accepted_count_raw + web_push_accepted
        total_push_failed = fcm_failed_count + web_push_failed

        # Truthful aggregate status determination (distinguishes inbox creation vs active subscriptions vs queue vs accepted)
        if active_subscriptions_found_total == 0:
            overall_status = NotificationDeliveryStatus.NO_TOKEN.value
            overall_message = f"Created {recipients_count} in-app notification(s). No active push subscriptions or device tokens registered."
            fcm_accepted_count = 0
        elif web_push_queued > 0:
            overall_status = "QUEUED"
            overall_message = (
                f"Created {recipients_count} in-app notification(s). Queued {web_push_queued} Web Push job(s) "
                f"({active_subscriptions_found_total} active subscription(s), {recipients_without_tokens_count} recipient(s) without subscriptions)."
            )
            fcm_accepted_count = fcm_accepted_count_raw
        elif is_not_configured and web_subs_found_count == 0 and total_push_accepted == 0:
            overall_status = "NOT_CONFIGURED"
            overall_message = (
                f"Stored in in-app inbox for {recipients_count} recipient(s), "
                f"but push notifications were NOT sent: Firebase Admin SDK is not configured on server."
            )
            fcm_accepted_count = 0
        elif is_simulated:
            overall_status = NotificationDeliveryStatus.SIMULATED.value
            overall_message = f"Simulated push dispatch executed for {recipients_count} recipient(s) across {active_subscriptions_found_total} target(s) (Firebase credentials not configured)."
            fcm_accepted_count = 0
        elif total_push_accepted > 0 and (total_push_failed > 0 or recipients_without_tokens_count > 0):
            overall_status = NotificationDeliveryStatus.PARTIAL_FAILURE.value
            overall_message = (
                f"Partial delivery: created {recipients_count} inbox notification(s); push accepted for {total_push_accepted}/{active_subscriptions_found_total} "
                f"subscription(s), {total_push_failed} failed, {recipients_without_tokens_count} recipient(s) without active subscriptions."
            )
            fcm_accepted_count = fcm_accepted_count_raw
        elif total_push_accepted > 0 and total_push_failed == 0:
            overall_status = (
                NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
                if web_push_accepted > 0 and fcm_accepted_count_raw == 0
                else NotificationDeliveryStatus.FCM_ACCEPTED.value
            )
            overall_message = f"Created {recipients_count} inbox notification(s); push delivery accepted for {total_push_accepted} active subscription(s)."
            fcm_accepted_count = fcm_accepted_count_raw
        elif total_push_failed > 0 and total_push_accepted == 0:
            overall_status = NotificationDeliveryStatus.FAILED.value
            overall_message = f"Created {recipients_count} inbox notification(s), but push delivery failed for all {total_push_failed} active subscription(s)."
            fcm_accepted_count = 0
        else:
            overall_status = NotificationDeliveryStatus.RECORDED.value
            overall_message = f"Successfully processed notification for {recipients_count} recipient(s)."
            fcm_accepted_count = 0

        admin_id = admin_user.id if admin_user else None
        mode_str = "SIMULATED" if is_simulated else ("OUTBOX_QUEUED" if web_push_queued > 0 else "REAL_PUSH")
        audit = AuditLog(
            user_id=admin_id,
            action="SEND_ADMIN_NOTIFICATION",
            details=(
                f"Audience: {audience} | Target: {target_type} ({target_id or 'all'}) | "
                f"Mode: {mode_str} | Status: {overall_status} | "
                f"Recipients: {recipients_count} ({recipients_without_tokens_count} without subscriptions) | "
                f"Subscriptions: {active_subscriptions_found_total} active (WP:{web_subs_found_count}, FCM:{fcm_tokens_found_count}), "
                f"{total_push_attempted} attempted, {total_push_accepted} accepted, {total_push_failed} failed, {web_push_queued} queued | "
                f"Channel: {channel} | Title: {title[:50]}"
            ),
        )
        db.add(audit)
        db.commit()
        sync_bus.publish(entity="notifications", action="ADMIN_BROADCAST")

        return {
            "success": True,
            "recipients_count": recipients_count,
            "devices_targeted": active_subscriptions_found_total,
            "devices_sent": total_push_accepted,
            "devices_failed": total_push_failed,
            "deactivated_tokens": deactivated_tokens_count,
            "is_simulated": is_simulated,
            "tokens_found": active_subscriptions_found_total,
            "recipients_without_tokens": recipients_without_tokens_count,
            "fcm_accepted": fcm_accepted_count,
            "notifications_created": recipients_count,
            "active_subscriptions_found": active_subscriptions_found_total,
            "web_push_subscriptions_found": web_subs_found_count,
            "fcm_tokens_found": fcm_tokens_found_count,
            "push_attempted": total_push_attempted,
            "push_service_accepted": total_push_accepted,
            "failed": total_push_failed,
            "recipients_without_subscriptions": recipients_without_tokens_count,
            "queued_for_delivery": web_push_queued,
            "outbox_batch_id": outbox_batch_id,
            "notification_type": NotificationType.ADMIN.value,
            "channel": channel,
            "title": title,
            "body": body,
            "status": overall_status,
            "message": overall_message,
        }


    @staticmethod
    def send_custom_admin_notification(
        db: Session,
        admin_user: User,
        audience: str,
        target_type: str,
        target_id: Optional[str],
        title: str,
        body: str,
        channel: str = "GO_ON_ADMIN",
        priority: str = "NORMAL",
        route: Optional[str] = None,
        template_vars: Optional[Dict[str, str]] = None,
        scheduled_at: Optional[datetime] = None,
        defer_web_push: bool = False,
    ) -> Dict[str, Any]:
        """
        Sends an Admin custom notification immediately or schedules it for future delivery.
        """
        safe_route = route.strip() if route else "profile"
        if scheduled_at:
            now_utc = datetime.now(timezone.utc)
            target_utc = (
                scheduled_at.astimezone(timezone.utc)
                if scheduled_at.tzinfo
                else scheduled_at.replace(tzinfo=TIMEZONE_KOLKATA).astimezone(timezone.utc)
            )
            if target_utc > now_utc + timedelta(seconds=30):
                # Duplicate suppression for pending scheduled items
                existing_sched = (
                    db.query(ScheduledNotification)
                    .filter(
                        ScheduledNotification.admin_id == admin_user.id,
                        ScheduledNotification.audience == audience.strip().upper(),
                        ScheduledNotification.target_type == target_type.strip().upper(),
                        ScheduledNotification.target_id == target_id,
                        ScheduledNotification.title == title.strip(),
                        ScheduledNotification.body == body.strip(),
                        ScheduledNotification.status == "PENDING",
                        ScheduledNotification.scheduled_at == target_utc,
                    )
                    .first()
                )
                if existing_sched:
                    return {
                        "success": True,
                        "recipients_count": 0,
                        "notification_type": NotificationType.ADMIN.value,
                        "channel": channel,
                        "title": title,
                        "body": body,
                        "status": "SCHEDULED",
                        "scheduled_at": existing_sched.scheduled_at,
                        "message": f"Notification already scheduled for {target_utc.strftime('%Y-%m-%d %H:%M:%S UTC')} (duplicate suppressed)",
                    }

                sched = ScheduledNotification(
                    admin_id=admin_user.id,
                    audience=audience.strip().upper(),
                    target_type=target_type.strip().upper(),
                    target_id=target_id,
                    title=title,
                    body=body,
                    channel=channel.strip(),
                    priority=priority.strip().upper(),
                    route=safe_route,
                    scheduled_at=target_utc,
                    status="PENDING",
                )
                db.add(sched)
                audit = AuditLog(
                    user_id=admin_user.id,
                    action="SCHEDULE_ADMIN_NOTIFICATION",
                    details=f"Audience: {audience} | Target: {target_type} ({target_id or 'all'}) | Scheduled for: {target_utc.isoformat()} | Channel: {channel} | Title: {title[:50]}",
                )
                db.add(audit)
                db.commit()
                db.refresh(sched)
                return {
                    "success": True,
                    "recipients_count": 0,
                    "notification_type": NotificationType.ADMIN.value,
                    "channel": channel,
                    "title": title,
                    "body": body,
                    "status": "SCHEDULED",
                    "scheduled_at": sched.scheduled_at,
                    "message": f"Notification successfully scheduled for {target_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}",
                }

        # Duplicate broadcast suppression: check if an identical notification was sent by this admin within 10 seconds
        ten_seconds_ago = datetime.now(timezone.utc) - timedelta(seconds=10)
        recent_duplicate = (
            db.query(AuditLog)
            .filter(
                AuditLog.user_id == (admin_user.id if admin_user else None),
                AuditLog.action == "SEND_ADMIN_NOTIFICATION",
                AuditLog.timestamp >= ten_seconds_ago,
                AuditLog.details.like(f"%Audience: {audience.strip().upper()} | Target: {target_type.strip().upper()}%"),
                AuditLog.details.like(f"%Title: {title.strip()[:50]}%"),
            )
            .first()
        )
        if recent_duplicate:
            logger.info("Suppressed duplicate broadcast within 10s window: %s", recent_duplicate.details)
            return {
                "success": True,
                "recipients_count": 0,
                "devices_targeted": 0,
                "devices_sent": 0,
                "devices_failed": 0,
                "deactivated_tokens": 0,
                "notification_type": NotificationType.ADMIN.value,
                "channel": channel,
                "title": title,
                "body": body,
                "status": "DUPLICATE_SUPPRESSED",
                "message": "Duplicate broadcast suppressed within 10-second deduplication window.",
            }

        return NotificationService._dispatch_notification_to_recipients(
            db=db,
            admin_user=admin_user,
            audience=audience,
            target_type=target_type,
            target_id=target_id,
            title=title,
            body=body,
            channel=channel,
            priority=priority,
            route=route,
            template_vars=template_vars,
            defer_web_push=defer_web_push,
        )

    @staticmethod
    def process_due_scheduled_notifications(db: Session) -> int:
        """
        Processes and dispatches pending scheduled notifications whose scheduled_at time has arrived.
        Uses atomic state transition to prevent concurrent scheduler workers from duplicate dispatch.
        """
        now_utc = datetime.now(timezone.utc)
        now_utc_naive = now_utc.replace(tzinfo=None)
        due_items = (
            db.query(ScheduledNotification)
            .filter(
                ScheduledNotification.status == "PENDING",
                or_(
                    ScheduledNotification.scheduled_at <= now_utc,
                    ScheduledNotification.scheduled_at <= now_utc_naive,
                ),
            )
            .all()
        )
        if not due_items:
            return 0

        dispatched_count = 0
        for item in due_items:
            # Atomic lock: transition status from PENDING to PROCESSING to prevent duplicate dispatch
            updated = (
                db.query(ScheduledNotification)
                .filter(
                    ScheduledNotification.id == item.id,
                    ScheduledNotification.status == "PENDING",
                )
                .update({"status": "PROCESSING"})
            )
            db.commit()
            if updated == 0:
                continue  # Already claimed by another worker

            try:
                admin_user = item.admin or db.query(User).filter(User.role == UserRole.ADMIN).first()
                res = NotificationService._dispatch_notification_to_recipients(
                    db=db,
                    admin_user=admin_user,
                    audience=item.audience,
                    target_type=item.target_type,
                    target_id=item.target_id,
                    title=item.title,
                    body=item.body,
                    channel=item.channel,
                    priority=item.priority,
                    route=item.route,
                )
                item.status = "SENT"
                item.recipients_count = res.get("recipients_count", 0)
                dispatched_count += 1
            except Exception as e:
                logger.exception("Failed to dispatch scheduled notification ID %s: %s", item.id, e)
                item.status = "FAILED"
            db.commit()
        return dispatched_count


    @staticmethod
    def cancel_scheduled_notification(db: Session, sched_id: int, admin_user: User) -> bool:
        """Cancels a pending scheduled notification."""
        item = db.query(ScheduledNotification).filter(ScheduledNotification.id == sched_id).first()
        if not item or item.status != "PENDING":
            return False
        item.status = "CANCELLED"
        audit = AuditLog(
            user_id=admin_user.id,
            action="CANCEL_SCHEDULED_NOTIFICATION",
            details=f"Cancelled Scheduled Notification ID {sched_id} ({item.title[:40]})",
        )
        db.add(audit)
        db.commit()
        sync_bus.publish(entity="notifications", action="ADMIN_BROADCAST")
        return True

    @staticmethod
    def notify_system_user(
        db: Session,
        user_id: int,
        title: str,
        body: str,
        notif_type: str = "GENERAL",
        channel: str = NotificationChannel.GO_ON_ADMIN.value,
        route: Optional[str] = "notifications",
        flush_only: bool = False,
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> Optional[NotificationLog]:
        """
        Creates a persistent NotificationLog and dispatches real FCM + Web Push for a single user.
        Used by HOD, Principal, and system workflow triggers.
        """
        safe_channel = "GO_ON_ADMIN" if channel == "GO_ON_PRINCIPAL" else (channel or NotificationChannel.GO_ON_ADMIN.value)
        safe_route = (route or "notifications").strip() or "notifications"
        now_dt = get_kolkata_now()
        payload_data: Dict[str, Any] = {
            "type": str(notif_type or "general").lower(),
            "route": safe_route,
            "channel_id": safe_channel,
        }
        if extra_data:
            payload_data.update(extra_data)

        log = NotificationLog(
            user_id=user_id,
            notification_type=notif_type or NotificationType.GENERAL.value,
            channel_id=safe_channel,
            title=title,
            body=body,
            data_payload=json.dumps(payload_data),
            reference_date=now_dt.strftime("%Y-%m-%d"),
            status=NotificationDeliveryStatus.STORED.value,
            is_read=False,
            is_deleted=False,
            created_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.flush()

        payload_data["id"] = str(log.id)
        payload_data["notification_id"] = str(log.id)
        log.data_payload = json.dumps(payload_data)

        is_high = safe_channel in (
            NotificationChannel.GO_ON_ADMIN.value,
            NotificationChannel.GO_ON_ACCOUNT.value,
            NotificationChannel.GO_ON_NEXT_CLASS.value,
            NotificationChannel.GO_ON_ATTENDANCE.value,
        )
        push_res: List[Dict[str, Any]] = []
        try:
            push_res = FCMService.send_push_to_user_devices(
                db=db,
                user_id=user_id,
                title=title,
                body=body,
                data=payload_data,
                channel_id=safe_channel,
                high_importance=is_high,
            )
        except Exception as push_err:
            logger.warning("[NotificationService] notify_system_user FCM error for user %s: %s", user_id, push_err)

        del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
        log.status = del_status
        log.error_message = err_note

        if flush_only:
            db.flush()
        else:
            db.commit()
            sync_bus.publish(entity="notifications", action="SYSTEM_USER_ALERT", entity_id=log.id, user_id=user_id)
        return log

    @staticmethod
    def dispatch_college_announcement(
        db: Session,
        announcement: Any,
        sender_user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Dispatches a CollegeAnnouncement to its target audience (Students, Faculty, HOD, or All).
        Creates in-app NotificationLog entries for each eligible recipient and dispatches FCM and Web Push.
        Suppresses duplicate dispatch by checking announcement ID in data_payload.
        """
        if not announcement or not getattr(announcement, "is_active", True):
            return {"success": False, "message": "Announcement is inactive or invalid", "recipients_count": 0}

        ann_tag = f'"announcement_id": {announcement.id}'
        existing_log_count = (
            db.query(NotificationLog.id)
            .filter(
                NotificationLog.notification_type == NotificationType.ADMIN.value,
                NotificationLog.data_payload.like(f"%{ann_tag}%"),
                NotificationLog.is_deleted == False,
            )
            .count()
        )
        if existing_log_count > 0:
            logger.info("Announcement ID %s was already dispatched (%s logs exist). Skipping duplicate.", announcement.id, existing_log_count)
            return {
                "success": True,
                "recipients_count": existing_log_count,
                "already_dispatched": True,
                "message": f"Announcement #{announcement.id} was already dispatched."
            }

        priority_val = announcement.priority.value if hasattr(announcement.priority, "value") else str(announcement.priority)
        is_high = priority_val.upper() in ("URGENT", "IMPORTANT", "HIGH")
        priority_str = "HIGH" if is_high else "NORMAL"

        extra_data = {
            "type": "announcement",
            "announcement_id": announcement.id,
            "title": announcement.title,
            "priority": priority_val,
            "target_audience": announcement.target_audience,
            "institution": getattr(announcement, "institution", "Main Campus"),
            "route": "announcements",
        }

        res = NotificationService._dispatch_notification_to_recipients(
            db=db,
            admin_user=sender_user,
            audience=announcement.target_audience,
            target_type="ALL",
            target_id=None,
            title=announcement.title,
            body=announcement.content,
            channel=NotificationChannel.GO_ON_ADMIN.value,
            priority=priority_str,
            route="announcements",
            extra_data=extra_data,
        )

        sender_id = sender_user.id if sender_user else announcement.created_by_user_id
        if sender_id and not db.query(User.id).filter(User.id == sender_id).first():
            admin_u = db.query(User.id).filter(User.role == "ADMIN").first()
            sender_id = admin_u[0] if admin_u else None

        try:
            audit = AuditLog(
                user_id=sender_id,
                action="DISPATCH_COLLEGE_ANNOUNCEMENT",
                details=f"Announcement ID {announcement.id} '{announcement.title}' dispatched to {res.get('recipients_count', 0)} recipients (Target: {announcement.target_audience}).",
                timestamp=datetime.now(timezone.utc),
            )
            db.add(audit)
            db.commit()
        except Exception as audit_err:
            db.rollback()
            logger.warning("Audit log commit failed for announcement %s: %s", announcement.id, audit_err)

        logger.info("Successfully dispatched announcement ID %s to %s recipients.", announcement.id, res.get("recipients_count", 0))
        return res

    @staticmethod
    def sync_active_college_announcements(db: Session) -> int:
        """
        Dispatches any active CollegeAnnouncements that have not yet been dispatched to
        in-app notification logs (ensuring announcements like 'holiday' reach students).
        """
        from app.models.principal import CollegeAnnouncement
        active_announcements = (
            db.query(CollegeAnnouncement)
            .filter(CollegeAnnouncement.is_active == True)
            .order_by(CollegeAnnouncement.id.asc())
            .all()
        )
        synced_count = 0
        for ann in active_announcements:
            ann_tag = f'"announcement_id": {ann.id}'
            has_logs = (
                db.query(NotificationLog.id)
                .filter(
                    NotificationLog.notification_type == NotificationType.ADMIN.value,
                    NotificationLog.data_payload.like(f"%{ann_tag}%"),
                    NotificationLog.is_deleted == False,
                )
                .first()
            )
            if not has_logs:
                logger.info("Syncing active college announcement ID %s: '%s'", ann.id, ann.title)
                res = NotificationService.dispatch_college_announcement(db, ann)
                if res.get("recipients_count", 0) > 0:
                    synced_count += 1
        return synced_count

    @staticmethod
    def dispatch_department_message(
        db: Session,
        dept_msg: Any,
        sender_user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Dispatches a DepartmentAnnouncement to its target department recipients
        (Faculty, Students, Both, or Specific Class) strictly scoped to the HOD's department.
        Creates in-app NotificationLog entries, dispatches Web Push and FCM.
        Suppresses duplicate dispatch by checking department_message_id in data_payload.
        """
        if not dept_msg:
            return {"success": False, "message": "Message is invalid", "recipients_count": 0}

        msg_tag = f'"department_message_id": {dept_msg.id}'
        existing_log_count = (
            db.query(NotificationLog.id)
            .filter(
                NotificationLog.notification_type == NotificationType.ADMIN.value,
                NotificationLog.data_payload.like(f"%{msg_tag}%"),
                NotificationLog.is_deleted == False,
            )
            .count()
        )
        if existing_log_count > 0:
            logger.info("Department message ID %s was already dispatched (%s logs exist). Skipping duplicate.", dept_msg.id, existing_log_count)
            return {
                "success": True,
                "recipients_count": existing_log_count,
                "already_dispatched": True,
                "message": f"Message #{dept_msg.id} was already dispatched."
            }

        dept = dept_msg.department
        audience = dept_msg.target_audience.upper() if dept_msg.target_audience else "ALL"
        target_class_id = dept_msg.target_class_id

        # 1. Resolve eligible recipient users
        user_ids = set()

        # Students
        if audience in ("STUDENTS", "ALL"):
            sq = db.query(Student).join(User, Student.user_id == User.id).filter(
                Student.department == dept,
                Student.user_id.isnot(None),
                Student.is_deleted == False,
                User.is_active == True,
                User.is_deleted == False,
            )
            if target_class_id:
                sq = sq.filter(Student.class_id == target_class_id)
            students = sq.all()
            for s in students:
                if s.user_id and s.user and s.user.is_active:
                    user_ids.add(s.user_id)

        # Faculty
        if audience in ("FACULTY", "ALL"):
            if target_class_id:
                assignments = db.query(FacultyAssignment).filter(
                    FacultyAssignment.class_id == target_class_id
                ).all()
                for a in assignments:
                    if a.faculty and not a.faculty.is_deleted and a.faculty.department == dept and a.faculty.user_id and a.faculty.user and a.faculty.user.is_active and not a.faculty.user.is_deleted:
                        user_ids.add(a.faculty.user_id)
                    for af in a.authorized_faculty:
                        if not af.is_deleted and af.department == dept and af.user_id and af.user and af.user.is_active and not af.user.is_deleted:
                            user_ids.add(af.user_id)
            else:
                faculty_list = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(
                    Faculty.department == dept,
                    Faculty.is_deleted == False,
                    Faculty.user_id.isnot(None),
                    User.is_active == True,
                    User.is_deleted == False,
                ).all()
                for f in faculty_list:
                    if f.user_id and f.user and f.user.is_active and not f.user.is_deleted:
                        user_ids.add(f.user_id)

        # Exclude sender HOD
        sender_id = sender_user.id if sender_user else dept_msg.sender_user_id
        user_ids.discard(sender_id)

        if not user_ids:
            logger.warning("No active recipients found for department %s (audience: %s, class: %s)", dept, audience, target_class_id)
            dept_msg.recipients_count = 0
            db.commit()
            return {"success": True, "message": "Message saved, but no active recipients found to reach", "recipients_count": 0}

        recipient_users = db.query(User).filter(
            User.id.in_(list(user_ids)),
            User.is_active == True,
            User.is_deleted == False,
        ).all()

        # 2. Build title, body, priority, and metadata payload
        priority_str = dept_msg.priority.upper() if hasattr(dept_msg, "priority") and dept_msg.priority else "NORMAL"
        is_high = priority_str in ("URGENT", "IMPORTANT", "HIGH")

        sender_name = "HOD"
        if sender_user:
            if getattr(sender_user, "faculty_profile", None) and sender_user.faculty_profile.full_name:
                sender_name = sender_user.faculty_profile.full_name
            elif sender_user.username:
                sender_name = sender_user.username

        extra_data = {
            "type": "forwarded_announcement" if dept_msg.is_forwarded else "department_message",
            "department_message_id": dept_msg.id,
            "department": dept,
            "priority": priority_str,
            "target_audience": audience,
            "target_class_id": target_class_id,
            "sender_name": sender_name,
            "sender_role": "HOD",
            "is_forwarded": bool(dept_msg.is_forwarded),
            "forwarding_note": dept_msg.forwarding_note,
            "forwarded_by": f"{sender_name} (HOD - {dept})",
            "original_announcement_id": dept_msg.original_announcement_id,
            "original_sender": dept_msg.original_sender_name,
            "original_sender_role": dept_msg.original_sender_role,
            "original_title": dept_msg.original_title,
            "original_content": dept_msg.original_content,
            "original_created_at": dept_msg.original_created_at.isoformat() if dept_msg.original_created_at else None,
            "route": "notifications",
            "channel_id": NotificationChannel.GO_ON_ADMIN.value,
        }

        msg_title = dept_msg.title
        msg_body = dept_msg.content

        now_dt = get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")

        # Fetch device tokens for FCM
        active_tokens = (
            db.query(DeviceToken)
            .filter(DeviceToken.user_id.in_(list(user_ids)), DeviceToken.is_active == True)
            .all()
        )
        tokens_by_user = {}
        for dev in active_tokens:
            tokens_by_user.setdefault(dev.user_id, []).append(dev)

        all_tokens = list({dev.token for dev in active_tokens if dev.token})
        multicast_res = {}
        if all_tokens:
            multicast_res = FCMService.send_multicast_push(
                db=db,
                tokens=all_tokens,
                title=msg_title,
                body=msg_body,
                data=extra_data,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                high_importance=is_high,
                ttl_seconds=7 * 86400,
            )

        # Dispatch Web Push via persistent idempotent outbox
        web_sent_uids: Set[int] = set()
        web_subs_found = 0
        web_sent_total = 0
        try:
            from app.models.notification import WebPushSubscription
            from app.services.push_outbox_service import PushOutboxService

            subs = (
                db.query(WebPushSubscription)
                .filter(
                    WebPushSubscription.user_id.in_(list(user_ids)),
                    WebPushSubscription.is_active == True,
                )
                .all()
            )
            web_subs_found = len(subs)
            if subs:
                enq = PushOutboxService.enqueue_web_push_jobs(
                    db=db,
                    entries=[
                        {
                            "user_id": sub.user_id,
                            "subscription_id": sub.id,
                            "title": msg_title,
                            "body": msg_body,
                            "data": extra_data,
                            "tag": f"goon-dept-{dept_msg.id}",
                            "idempotency_key": f"wp:dept:{dept_msg.id}:{sub.id}",
                        }
                        for sub in subs
                    ],
                )
                drain = PushOutboxService.process_pending_jobs(
                    db=db,
                    batch_size=max(len(subs) + 5, 20),
                    batch_id=enq.get("batch_id"),
                )
                web_sent_total = drain.get("accepted", 0)
                if web_sent_total > 0:
                    from app.models.notification import PushDeliveryJob
                    accepted_jobs = (
                        db.query(PushDeliveryJob.user_id)
                        .filter(
                            PushDeliveryJob.batch_id == enq.get("batch_id"),
                            PushDeliveryJob.status == "ACCEPTED",
                        )
                        .all()
                    )
                    web_sent_uids = {row[0] for row in accepted_jobs if row[0]}
        except Exception as web_err:
            logger.warning("[NotificationService] Web push error during department message dispatch: %s", web_err)

        # 3. Create NotificationLog for each recipient
        logs_to_add = []
        for u in recipient_users:
            u_tokens = [dev.token for dev in tokens_by_user.get(u.id, []) if dev.token]
            del_status, err_note = NotificationService._classify_multicast_for_user(
                user_tokens=u_tokens,
                multicast_res=multicast_res,
                web_push_sent=(u.id in web_sent_uids),
            )

            log = NotificationLog(
                user_id=u.id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=msg_title,
                body=msg_body,
                data_payload=json.dumps(extra_data),
                reference_date=date_str,
                status=del_status,
                error_message=err_note,
                created_at=datetime.now(timezone.utc),
            )
            logs_to_add.append(log)

        db.bulk_save_objects(logs_to_add)

        # Update department message recipients count
        dept_msg.recipients_count = len(recipient_users)
        db.commit()

        # Audit log
        if sender_id and not db.query(User.id).filter(User.id == sender_id).first():
            sender_id = None
        audit = AuditLog(
            user_id=sender_id,
            action="DISPATCH_DEPARTMENT_MESSAGE",
            details=f"Department Message ID {dept_msg.id} '{dept_msg.title}' dispatched to {len(recipient_users)} recipients in {dept}.",
            timestamp=datetime.now(timezone.utc),
        )
        db.add(audit)
        db.commit()
        sync_bus.publish(entity="notifications", action="ADMIN_BROADCAST")

        sent_c = multicast_res.get("sent_count", 0) + web_sent_total
        failed_c = multicast_res.get("failed_count", 0)
        targeted_c = len(all_tokens) + web_subs_found
        if targeted_c == 0:
            dept_status = NotificationDeliveryStatus.NO_TOKEN.value
        elif multicast_res.get("status") == "NOT_CONFIGURED" and web_sent_total == 0:
            dept_status = "NOT_CONFIGURED"
        elif multicast_res.get("simulated", False):
            dept_status = NotificationDeliveryStatus.SIMULATED.value
        elif sent_c > 0 and failed_c == 0:
            dept_status = NotificationDeliveryStatus.FCM_ACCEPTED.value
        elif sent_c > 0:
            dept_status = NotificationDeliveryStatus.PARTIAL_FAILURE.value
        else:
            dept_status = NotificationDeliveryStatus.FAILED.value

        logger.info("Successfully dispatched department message ID %s to %s recipients (status=%s).", dept_msg.id, len(recipient_users), dept_status)
        return {
            "success": True,
            "recipients_count": len(recipient_users),
            "devices_targeted": targeted_c,
            "devices_sent": sent_c,
            "devices_failed": failed_c,
            "status": dept_status,
        }

    @staticmethod
    def _send_substitution_alert(
        db: Session,
        user_id: int,
        title: str,
        body: str,
        extra_data: Dict[str, Any],
        ref_date: str,
    ) -> None:
        """Creates NotificationLog, flushes its ID into payload, and sends FCM + Web Push."""
        payload = dict(extra_data)
        log = NotificationLog(
            user_id=user_id,
            notification_type=NotificationType.ADMIN.value,
            channel_id=NotificationChannel.GO_ON_ADMIN.value,
            title=title,
            body=body,
            data_payload=json.dumps(payload),
            reference_date=ref_date,
            status=NotificationDeliveryStatus.STORED.value,
            created_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.flush()
        payload["id"] = str(log.id)
        payload["notification_id"] = str(log.id)
        log.data_payload = json.dumps(payload)

        push_res: List[Dict[str, Any]] = []
        try:
            push_res = FCMService.send_push_to_user_devices(
                db=db,
                user_id=user_id,
                title=title,
                body=body,
                data=payload,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                high_importance=True,
            )
        except Exception as push_err:
            logger.debug("[NotificationService] Substitution push dispatch error: %s", push_err)

        del_status, err_note = NotificationService._evaluate_user_push_results(push_res)
        log.status = del_status
        log.error_message = err_note

    @staticmethod
    def dispatch_substitution_created(
        db: Session,
        substitution_ids: Any,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Dispatches in-app notifications and push alerts for newly created faculty substitutions.
        """
        from app.models.hod import FacultySubstitution
        if isinstance(substitution_ids, int):
            ids = [substitution_ids]
        elif isinstance(substitution_ids, (list, tuple, set)):
            ids = list(substitution_ids)
        else:
            ids = []

        if not ids:
            return {"success": True, "recipients_count": 0}

        subs = db.query(FacultySubstitution).filter(FacultySubstitution.id.in_(ids)).all()
        recipients_count = 0
        now_dt = get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")

        for s in subs:
            if s.substitute_faculty and s.substitute_faculty.user_id:
                sub_user = s.substitute_faculty.user
                if sub_user and sub_user.is_active:
                    subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                    cls_name = s.class_section.name if s.class_section else "Class"
                    abs_name = s.absent_faculty.full_name if s.absent_faculty else "Faculty"
                    extra_data = {
                        "type": "substitution_assigned",
                        "substitution_id": s.id,
                        "date": str(s.date),
                        "period_id": s.period_id,
                        "class_id": s.class_id,
                        "subject_id": s.subject_id,
                        "route": "faculty_timetable",
                        "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                    }
                    NotificationService._send_substitution_alert(
                        db=db,
                        user_id=sub_user.id,
                        title="Go-On — Substitution Duty Assigned",
                        body=f"You are assigned to cover {subj_name} for {cls_name} (Period {s.period_id}) on {s.date} for {abs_name}.",
                        extra_data=extra_data,
                        ref_date=str(s.date) or date_str,
                    )
                    recipients_count += 1

            if s.absent_faculty and s.absent_faculty.user_id:
                abs_user = s.absent_faculty.user
                if abs_user and abs_user.is_active:
                    subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                    cls_name = s.class_section.name if s.class_section else "Class"
                    sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute Faculty"
                    extra_data = {
                        "type": "substitution_covered",
                        "substitution_id": s.id,
                        "date": str(s.date),
                        "period_id": s.period_id,
                        "route": "faculty_timetable",
                        "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                    }
                    NotificationService._send_substitution_alert(
                        db=db,
                        user_id=abs_user.id,
                        title="Go-On — Class Substitution Arranged",
                        body=f"{sub_name} will cover your class {subj_name} ({cls_name}, Period {s.period_id}) on {s.date}.",
                        extra_data=extra_data,
                        ref_date=str(s.date) or date_str,
                    )
                    recipients_count += 1

        db.commit()
        return {"success": True, "recipients_count": recipients_count}

    @staticmethod
    def dispatch_substitution_cancelled(
        db: Session,
        substitution_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Dispatches in-app notifications and push alerts when a faculty substitution is cancelled.
        """
        from app.models.hod import FacultySubstitution
        s = db.query(FacultySubstitution).filter(FacultySubstitution.id == substitution_id).first()
        if not s:
            return {"success": False, "message": "Substitution not found", "recipients_count": 0}

        recipients_count = 0
        now_dt = get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")

        if s.substitute_faculty and s.substitute_faculty.user_id:
            sub_user = s.substitute_faculty.user
            if sub_user and sub_user.is_active:
                subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                extra_data = {
                    "type": "substitution_cancelled",
                    "substitution_id": s.id,
                    "date": str(s.date),
                    "period_id": s.period_id,
                    "route": "faculty_timetable",
                    "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                }
                NotificationService._send_substitution_alert(
                    db=db,
                    user_id=sub_user.id,
                    title="Substitution Duty Cancelled",
                    body=f"Your substitute duty for {subj_name} on {s.date} (Period {s.period_id}) has been cancelled.",
                    extra_data=extra_data,
                    ref_date=str(s.date) or date_str,
                )
                recipients_count += 1

        if s.absent_faculty and s.absent_faculty.user_id:
            abs_user = s.absent_faculty.user
            if abs_user and abs_user.is_active:
                subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                extra_data = {
                    "type": "substitution_cancelled",
                    "substitution_id": s.id,
                    "date": str(s.date),
                    "period_id": s.period_id,
                    "route": "faculty_timetable",
                    "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                }
                NotificationService._send_substitution_alert(
                    db=db,
                    user_id=abs_user.id,
                    title="Substitution Duty Cancelled",
                    body=f"The substitute arrangement for your class {subj_name} on {s.date} (Period {s.period_id}) was cancelled.",
                    extra_data=extra_data,
                    ref_date=str(s.date) or date_str,
                )
                recipients_count += 1

        db.commit()
        return {"success": True, "recipients_count": recipients_count}
