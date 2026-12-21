from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator, field_serializer


def serialize_utc_iso(v: Optional[datetime]) -> Optional[str]:
    """
    Serializes datetime values to UTC ISO-8601 with explicit 'Z' suffix.
    Naive datetimes from the database (which are stored in UTC) are treated as UTC.
    """
    if v is None:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class DeviceTokenCreate(BaseModel):
    token: str = Field(..., min_length=10, max_length=512, description="FCM device registration token")
    platform: str = Field(default="android", max_length=20, description="Client platform: android, ios, web")
    device_name: Optional[str] = Field(default=None, max_length=100, description="Device model or name")


class DeviceTokenOut(BaseModel):
    id: int
    user_id: int
    token: str
    platform: str
    device_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at", when_used="always")
    def _serialize_device_token_dates(self, v: Optional[datetime]) -> Optional[str]:
        return serialize_utc_iso(v)

    class Config:
        from_attributes = True


class NotificationSettingsOut(BaseModel):
    student_next_class_enabled: bool = True
    student_next_class_lead_minutes: int = 10
    faculty_next_class_enabled: bool = True
    faculty_next_class_lead_minutes: int = 15
    attendance_status_enabled: bool = True
    admin_announcements_enabled: bool = True


class NotificationSettingsUpdate(BaseModel):
    student_next_class_enabled: Optional[bool] = None
    student_next_class_lead_minutes: Optional[int] = Field(default=None, ge=1, le=120)
    faculty_next_class_enabled: Optional[bool] = None
    faculty_next_class_lead_minutes: Optional[int] = Field(default=None, ge=1, le=120)
    attendance_status_enabled: Optional[bool] = None
    admin_announcements_enabled: Optional[bool] = None

    @field_validator("student_next_class_lead_minutes", "faculty_next_class_lead_minutes")
    @classmethod
    def validate_lead_minutes(cls, v):
        if v is not None and (v < 1 or v > 120):
            raise ValueError("Lead time must be between 1 and 120 minutes")
        return v


class AdminCustomNotificationCreate(BaseModel):
    audience: str = Field(..., description="Target audience: STUDENT, FACULTY, HOD, PRINCIPAL, ADMIN, ALL")
    target_type: str = Field(default="ALL", description="Target scope: ALL, CLASS, DEPARTMENT, USER")
    target_id: Optional[str] = Field(default=None, description="Class, Department, or User identifier")
    channel: str = Field(default="GO_ON_ADMIN", description="Channel: GO_ON_ADMIN, GO_ON_GENERAL, GO_ON_ATTENDANCE, GO_ON_NEXT_CLASS")
    priority: str = Field(default="NORMAL", description="Priority level: NORMAL, HIGH")
    title: str = Field(..., min_length=1, max_length=200, description="Notification title")
    body: str = Field(..., min_length=1, max_length=1000, description="Notification body")
    route: Optional[str] = Field(default=None, description="Safe deep link internal route")
    scheduled_at: Optional[datetime] = Field(default=None, description="Scheduled delivery timestamp (Asia/Kolkata)")

    @field_validator("title", "body")
    @classmethod
    def validate_non_empty_text(cls, v: str, info):
        if not v or not v.strip():
            raise ValueError(f"{info.field_name.capitalize()} cannot be empty or blank")
        return v.strip()

    @field_validator("audience")
    @classmethod
    def validate_audience(cls, v):
        allowed = {"STUDENT", "FACULTY", "HOD", "PRINCIPAL", "ADMIN", "ALL"}
        v_upper = v.strip().upper()
        if v_upper in ("SUPER_ADMIN", "SUPERADMIN"):
            v_upper = "ADMIN"
        if v_upper not in allowed:
            raise ValueError(f"Audience must be one of {allowed}")
        return v_upper

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, v):
        allowed = {"ALL", "CLASS", "DEPARTMENT", "USER"}
        v_upper = v.strip().upper()
        if v_upper not in allowed:
            raise ValueError(f"Target type must be one of {allowed}")
        return v_upper

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v):
        allowed = {"NORMAL", "HIGH"}
        v_upper = v.strip().upper()
        if v_upper not in allowed:
            raise ValueError(f"Priority must be one of {allowed}")
        return v_upper


class AdminCustomNotificationResponse(BaseModel):
    success: bool
    recipients_count: int
    notification_type: str
    channel: str
    title: str
    body: str
    status: str
    message: str
    scheduled_at: Optional[datetime] = None
    devices_targeted: Optional[int] = 0
    devices_sent: Optional[int] = 0
    devices_failed: Optional[int] = 0
    deactivated_tokens: Optional[int] = 0
    is_simulated: Optional[bool] = False
    tokens_found: Optional[int] = 0
    recipients_without_tokens: Optional[int] = 0
    fcm_accepted: Optional[int] = 0
    notifications_created: int = 0
    active_subscriptions_found: int = 0
    web_push_subscriptions_found: int = 0
    fcm_tokens_found: int = 0
    push_attempted: int = 0
    push_service_accepted: int = 0
    failed: int = 0
    recipients_without_subscriptions: int = 0
    queued_for_delivery: int = 0
    outbox_batch_id: Optional[str] = None

    @field_serializer("scheduled_at", when_used="always")
    def _serialize_admin_resp_dates(self, v: Optional[datetime]) -> Optional[str]:
        return serialize_utc_iso(v)


class NotificationLogOut(BaseModel):
    id: int
    user_id: int
    recipient_name: Optional[str] = None
    recipient_role: Optional[str] = None
    recipient_identifier: Optional[str] = None
    notification_type: str
    channel_id: str
    title: str
    body: str
    data_payload: Optional[str] = None
    reference_date: Optional[str] = None
    period_id: Optional[int] = None
    timetable_entry_id: Optional[int] = None
    status: str
    error_message: Optional[str] = None
    is_read: bool = False
    read_at: Optional[datetime] = None
    is_pinned: bool = False
    pinned_at: Optional[datetime] = None
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None
    created_at: datetime

    @field_validator("is_read", "is_pinned", "is_deleted", mode="before")
    @classmethod
    def _coerce_null_bool(cls, v):
        return bool(v) if v is not None else False

    @field_serializer("created_at", "read_at", "pinned_at", "deleted_at", when_used="always")
    def _serialize_notif_log_dates(self, v: Optional[datetime]) -> Optional[str]:
        return serialize_utc_iso(v)

    class Config:
        from_attributes = True


class UnreadCountOut(BaseModel):
    unread_count: int
    total_count: int = 0
    read_count: int = 0


class NotificationActionResponse(BaseModel):
    success: bool
    id: Optional[int] = None
    count: Optional[int] = None
    unread_count: Optional[int] = None
    total_count: Optional[int] = None
    read_count: Optional[int] = None
    message: str


class BulkDeleteUnpinnedResponse(BaseModel):
    success: bool
    deleted_count: int
    pinned_preserved_count: int
    unread_count: Optional[int] = None
    total_count: Optional[int] = None
    read_count: Optional[int] = None
    message: str


class NextClassReminderCheckResult(BaseModel):
    date: str
    current_time: str
    timezone: str = "Asia/Kolkata"
    student_reminders_sent: int
    faculty_reminders_sent: int
    student_reminders_skipped: int
    faculty_reminders_skipped: int
    details: List[Dict[str, Any]] = []


class ScheduledNotificationOut(BaseModel):
    id: int
    admin_id: Optional[int] = None
    audience: str
    target_type: str
    target_id: Optional[str] = None
    title: str
    body: str
    channel: str
    priority: str
    route: Optional[str] = None
    scheduled_at: datetime
    status: str
    recipients_count: int
    created_at: datetime

    @field_serializer("scheduled_at", "created_at", when_used="always")
    def _serialize_scheduled_dates(self, v: Optional[datetime]) -> Optional[str]:
        return serialize_utc_iso(v)

    class Config:
        from_attributes = True


class WebPushKeys(BaseModel):
    p256dh: str
    auth: str


class WebPushSubscribeIn(BaseModel):
    endpoint: str = Field(..., min_length=10)
    keys: WebPushKeys
    user_agent: Optional[str] = None
    platform: Optional[str] = "web"


class WebPushUnsubscribeIn(BaseModel):
    endpoint: str


class WebPushStatusOut(BaseModel):
    has_active_subscription: bool
    active_count: int
    vapid_public_key: str


class WebPushTestIn(BaseModel):
    title: Optional[str] = "Go-On Test Notification"
    body: Optional[str] = "Web push notifications are active on this device!"
    route: Optional[str] = "/"

