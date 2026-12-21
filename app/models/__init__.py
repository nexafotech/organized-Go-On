from app.core.database import Base
from app.models.user import User, Faculty, UserRole, PasswordChangeScope, PasswordChangeWindow, AdminSupportSession
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry, assignment_authorized_faculty
from app.models.student import Student
from app.models.attendance import (
    ClassSession, AttendanceRecord, AttendanceAuditHistory, FaceEmbedding,
    SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus
)
from app.models.audit import AuditLog
from app.models.policy import AttendancePolicy, SystemSetting
from app.models.notification import (
    DeviceToken, NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus,
    ScheduledNotification, WebPushSubscription, PushDeliveryJob
)
from app.models.app_release import AppRelease
from app.models.hod import (
    FacultySubstitution, SubstitutionStatus,
    SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage,
    DepartmentAnnouncement
)
from app.models.principal import (
    PrincipalApprovalRequest, ApprovalRequestType, ApprovalStatus,
    CollegeAnnouncement, AnnouncementPriority,
    PrincipalPreference
)
from app.models.holiday import (
    Holiday, HolidayType, HolidayScope, HalfDayPeriod, HolidayStatus
)

__all__ = [
    "Base",
    "User", "Faculty", "UserRole", "PasswordChangeScope", "PasswordChangeWindow", "AdminSupportSession",
    "ClassSection", "Subject", "Period", "FacultyAssignment", "TimetableEntry", "assignment_authorized_faculty",
    "Student",
    "ClassSession", "AttendanceRecord", "AttendanceAuditHistory", "FaceEmbedding",
    "SessionStatus", "AttendanceStatus", "RecognitionSource", "ReviewStatus",
    "AuditLog",
    "AttendancePolicy", "SystemSetting",
    "DeviceToken", "NotificationLog", "NotificationType", "NotificationChannel", "NotificationDeliveryStatus",
    "ScheduledNotification", "WebPushSubscription", "PushDeliveryJob",
    "AppRelease",
    "FacultySubstitution", "SubstitutionStatus",
    "SupportTicket", "TicketCategory", "TicketPriority", "TicketStatus", "TicketMessage",
    "DepartmentAnnouncement",
    "PrincipalApprovalRequest", "ApprovalRequestType", "ApprovalStatus",
    "CollegeAnnouncement", "AnnouncementPriority",
    "PrincipalPreference",
    "Holiday", "HolidayType", "HolidayScope", "HalfDayPeriod", "HolidayStatus",
]
