import enum
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class NotificationType(str, enum.Enum):
    NEXT_CLASS_STUDENT = "NEXT_CLASS_STUDENT"
    NEXT_CLASS_FACULTY = "NEXT_CLASS_FACULTY"
    ATTENDANCE = "ATTENDANCE"
    ACCOUNT = "ACCOUNT"
    ADMIN = "ADMIN"
    GENERAL = "GENERAL"


class NotificationChannel(str, enum.Enum):
    GO_ON_NEXT_CLASS = "GO_ON_NEXT_CLASS"
    GO_ON_ATTENDANCE = "GO_ON_ATTENDANCE"
    GO_ON_ACCOUNT = "GO_ON_ACCOUNT"
    GO_ON_ADMIN = "GO_ON_ADMIN"
    GO_ON_GENERAL = "GO_ON_GENERAL"


class NotificationDeliveryStatus(str, enum.Enum):
    SENT = "SENT"
    STORED = "STORED"
    SIMULATED = "SIMULATED"
    PROVIDER_ACCEPTED = "PROVIDER_ACCEPTED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    # Truthful statuses (honest audit reporting)
    FCM_ACCEPTED = "FCM_ACCEPTED"
    NO_TOKEN = "NO_TOKEN"
    RECORDED = "RECORDED"
    DELIVERY_CONFIRMED = "DELIVERY_CONFIRMED"
    PARTIAL_FAILURE = "PARTIAL_FAILURE"


class DeviceToken(Base):
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(512), nullable=False, index=True)
    platform = Column(String(20), default="android", nullable=False)  # android, ios, web
    device_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", backref="device_tokens")

    __table_args__ = (
        Index("ix_device_token_user_active", "user_id", "is_active"),
    )


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    notification_type = Column(String(50), nullable=False)
    channel_id = Column(String(50), nullable=False, default=NotificationChannel.GO_ON_GENERAL.value)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    data_payload = Column(Text, nullable=True)  # JSON string
    reference_date = Column(String(10), nullable=True)  # YYYY-MM-DD (Asia/Kolkata)
    period_id = Column(Integer, nullable=True)
    timetable_entry_id = Column(Integer, nullable=True)
    status = Column(String(20), default=NotificationDeliveryStatus.SENT.value, nullable=False)
    error_message = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    read_at = Column(DateTime, nullable=True)
    is_pinned = Column(Boolean, default=False, nullable=False, index=True)
    pinned_at = Column(DateTime, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = relationship("User", backref="notification_logs")

    @property
    def recipient_name(self) -> Optional[str]:
        if not self.user:
            return None
        if getattr(self.user, "student_profile", None) and self.user.student_profile.full_name:
            return self.user.student_profile.full_name
        if getattr(self.user, "faculty_profile", None) and self.user.faculty_profile.full_name:
            return self.user.faculty_profile.full_name
        return self.user.username

    @property
    def recipient_role(self) -> Optional[str]:
        if not self.user:
            return None
        role = self.user.role
        return role.value if hasattr(role, "value") else str(role)

    @property
    def recipient_identifier(self) -> Optional[str]:
        if not self.user:
            return None
        if getattr(self.user, "student_profile", None) and self.user.student_profile.roll_number:
            return self.user.student_profile.roll_number
        if getattr(self.user, "faculty_profile", None) and self.user.faculty_profile.employee_id:
            return self.user.faculty_profile.employee_id
        return self.user.username

    __table_args__ = (
        Index("ix_notif_log_idempotency", "user_id", "notification_type", "reference_date", "timetable_entry_id"),
        Index("ix_notif_log_user_read", "user_id", "is_read"),
        Index("ix_notif_log_user_deleted", "user_id", "is_deleted"),
        Index("ix_notif_log_user_pinned", "user_id", "is_pinned"),
        Index("ix_notif_logs_type_created", "notification_type", "created_at"),
    )


class ScheduledNotification(Base):
    __tablename__ = "scheduled_notifications"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    audience = Column(String(20), nullable=False)  # STUDENT, FACULTY, ALL
    target_type = Column(String(20), nullable=False)  # ALL, CLASS, USER
    target_id = Column(String(100), nullable=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    channel = Column(String(50), nullable=False, default=NotificationChannel.GO_ON_ADMIN.value)
    priority = Column(String(20), nullable=False, default="NORMAL")
    route = Column(String(100), nullable=True)
    scheduled_at = Column(DateTime, nullable=False, index=True)
    status = Column(String(20), default="PENDING", nullable=False)  # PENDING, SENT, CANCELLED, FAILED
    recipients_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    admin = relationship("User", backref="scheduled_notifications")


class WebPushSubscription(Base):
    __tablename__ = "web_push_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint = Column(Text, nullable=False)
    p256dh = Column(Text, nullable=False)
    auth = Column(Text, nullable=False)
    user_agent = Column(String(500), nullable=True)
    platform = Column(String(50), default="web", nullable=False)  # android_web, ios_pwa, desktop_web
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", backref="web_push_subscriptions")

    __table_args__ = (
        Index("ix_web_push_user_active", "user_id", "is_active"),
        Index("ix_web_push_endpoint", "endpoint"),
    )


class PushDeliveryJob(Base):
    """
    Persistent outbox queue for asynchronous, idempotent Web Push delivery with retries.
    """
    __tablename__ = "push_delivery_jobs"

    id = Column(Integer, primary_key=True, index=True)
    idempotency_key = Column(String(128), unique=True, nullable=False, index=True)
    batch_id = Column(String(64), nullable=True, index=True)
    notification_log_id = Column(Integer, ForeignKey("notification_logs.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(20), nullable=False, default="web_push")
    subscription_id = Column(Integer, ForeignKey("web_push_subscriptions.id", ondelete="SET NULL"), nullable=True, index=True)
    payload_json = Column(Text, nullable=False)
    status = Column(String(30), nullable=False, default="PENDING", index=True)  # PENDING, RETRYING, ACCEPTED, EXPIRED, FAILED
    attempt_count = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=4)
    next_attempt_at = Column(DateTime, nullable=False, index=True)
    last_http_status = Column(Integer, nullable=True)
    last_error = Column(Text, nullable=True)
    accepted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_push_jobs_status_next", "status", "next_attempt_at"),
    )

