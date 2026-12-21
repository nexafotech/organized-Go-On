import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.user import User, Faculty
from app.models.student import Student
from app.models.notification import NotificationLog, NotificationType, ScheduledNotification, DeviceToken, WebPushSubscription, PushDeliveryJob
from app.schemas.notification import (
    DeviceTokenCreate, DeviceTokenOut,
    NotificationSettingsOut, NotificationSettingsUpdate,
    AdminCustomNotificationCreate, AdminCustomNotificationResponse,
    NotificationLogOut, NextClassReminderCheckResult,
    ScheduledNotificationOut,
    UnreadCountOut, NotificationActionResponse,
    BulkDeleteUnpinnedResponse,
    WebPushSubscribeIn, WebPushUnsubscribeIn,
    WebPushStatusOut, WebPushTestIn,
)
from app.api.deps import get_current_user, require_admin
from app.services.notification_service import NotificationService, TIMEZONE_KOLKATA
from app.services.web_push_service import WebPushService
from app.services.push_outbox_service import PushOutboxService
from app.services.sync_bus import sync_bus
from datetime import timezone

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])
admin_router = APIRouter(prefix="/admin/notifications", tags=["Admin Notifications"], dependencies=[Depends(require_admin)])


# ─────────────────────────────────────────────────────────────────────────────
# User Device Token Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/device-token")
def register_device_token(
    payload: DeviceTokenCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Registers an FCM device token for the currently authenticated user.
    """
    dev = NotificationService.register_device_token(
        db=db,
        user_id=current_user.id,
        token=payload.token,
        platform=payload.platform,
        device_name=payload.device_name,
    )
    return {
        "success": True,
        "token_id": dev.id,
        "platform": dev.platform,
        "device_name": dev.device_name,
        "message": "Device token successfully registered",
    }


@router.delete("/device-token")
def unregister_device_token(
    token: str = Query(..., min_length=10),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deactivates a device token upon logout, securely scoped to the current authenticated user.
    """
    success = NotificationService.deactivate_device_token(db=db, token=token, user_id=current_user.id)
    return {
        "success": success,
        "message": "Device token deactivated" if success else "Token not found or not owned by user",
    }


@router.get("/web-push/vapid-public-key")
def get_vapid_public_key():
    """
    Returns the VAPID public key required for browser PushManager subscription.
    """
    return {"public_key": WebPushService.get_public_key()}


@router.post("/web-push/subscribe")
def subscribe_web_push(
    payload: WebPushSubscribeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Registers or updates a Web Push subscription for the currently authenticated user.
    """
    endpoint = payload.endpoint.strip()
    p256dh = payload.keys.p256dh.strip()
    auth = payload.keys.auth.strip()

    if not endpoint or not p256dh or not auth:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Endpoint, p256dh, and auth key are required.",
        )

    sub = (
        db.query(WebPushSubscription)
        .filter(WebPushSubscription.endpoint == endpoint)
        .first()
    )
    now_utc = datetime.now(timezone.utc)
    if sub:
        sub.user_id = current_user.id
        sub.p256dh = p256dh
        sub.auth = auth
        sub.platform = payload.platform or "web"
        sub.user_agent = (payload.user_agent or "")[:500]
        sub.is_active = True
        sub.updated_at = now_utc
    else:
        sub = WebPushSubscription(
            user_id=current_user.id,
            endpoint=endpoint,
            p256dh=p256dh,
            auth=auth,
            platform=payload.platform or "web",
            user_agent=(payload.user_agent or "")[:500],
            is_active=True,
            created_at=now_utc,
            updated_at=now_utc,
        )
        db.add(sub)
    db.commit()
    db.refresh(sub)
    logger.info(
        "[WebPush] User %s subscribed on platform %s (sub_id=%s)",
        current_user.id, sub.platform, sub.id
    )
    return {
        "success": True,
        "subscription_id": sub.id,
        "platform": sub.platform,
        "message": "Web push subscription successfully registered",
    }


@router.post("/web-push/unsubscribe")
def unsubscribe_web_push(
    payload: WebPushUnsubscribeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deactivates a Web Push subscription for the currently authenticated user upon logout or toggle off.
    """
    endpoint = payload.endpoint.strip()
    sub = (
        db.query(WebPushSubscription)
        .filter(
            WebPushSubscription.endpoint == endpoint,
            WebPushSubscription.user_id == current_user.id,
        )
        .first()
    )
    if sub:
        sub.is_active = False
        sub.updated_at = datetime.now(timezone.utc)
        db.commit()
        return {"success": True, "message": "Web push subscription deactivated"}
    return {"success": False, "message": "Subscription not found for this user"}


@router.get("/web-push/status", response_model=WebPushStatusOut)
def get_web_push_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Checks if the currently authenticated user has any active Web Push subscriptions.
    """
    active_count = (
        db.query(WebPushSubscription)
        .filter(
            WebPushSubscription.user_id == current_user.id,
            WebPushSubscription.is_active == True,
        )
        .count()
    )
    return WebPushStatusOut(
        has_active_subscription=active_count > 0,
        active_count=active_count,
        vapid_public_key=WebPushService.get_public_key(),
    )


@router.post("/web-push/test")
def test_web_push(
    payload: Optional[WebPushTestIn] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Dispatches a test push notification to all active web push subscriptions of the current user.
    """
    title = (payload.title if payload and payload.title else "Go-On Test Push").strip()
    body = (payload.body if payload and payload.body else "Web push notifications are working properly on your device!").strip()
    route = payload.route if payload and payload.route else "/"

    result = WebPushService.send_to_user(
        db=db,
        user_id=current_user.id,
        title=title,
        body=body,
        data={"route": route, "test": True, "source": "user_test_action"},
        tag="goon-test-push",
    )
    return {
        "success": True,
        "result": result,
        "message": f"Dispatched to {result.get('sent', 0)} subscription(s)",
    }


@router.get("/my-devices", response_model=List[DeviceTokenOut])
def get_my_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns all active registered devices for the current user.
    """
    return NotificationService.get_user_device_tokens(db=db, user_id=current_user.id)


@router.get("", response_model=List[NotificationLogOut])
@router.get("/", response_model=List[NotificationLogOut])
@router.get("/history", response_model=List[NotificationLogOut])
def get_my_notification_history(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    unread_only: bool = Query(False, description="Filter only unread notifications"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns recent notifications delivered to the current authenticated user.
    Excludes deleted notifications, sorts pinned notifications to top.
    Strictly isolated: never exposes notifications from another user.
    """
    return NotificationService.get_user_notification_history(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        unread_only=unread_only,
    )


@router.get("/unread-count", response_model=UnreadCountOut)
def get_my_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns authoritative total, unread, and read counts for the current authenticated user.
    """
    return NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)


@router.post("/{log_id}/read", response_model=NotificationActionResponse)
def mark_notification_read(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Marks a notification as read if it belongs to current authenticated user.
    """
    success = NotificationService.mark_notification_as_read(db=db, log_id=log_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied",
        )
    sync_bus.publish(entity="notifications", action="READ", entity_id=log_id, user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {
        "success": True,
        "id": log_id,
        **counts,
        "message": "Notification marked as read",
    }


@router.post("/read-all", response_model=NotificationActionResponse)
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Marks all notifications for the current authenticated user as read.
    """
    count = NotificationService.mark_all_notifications_as_read(db=db, user_id=current_user.id)
    sync_bus.publish(entity="notifications", action="READ_ALL", user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {
        "success": True,
        "count": count,
        **counts,
        "message": f"{count} notifications marked as read",
    }


@router.delete("/unpinned", response_model=BulkDeleteUnpinnedResponse)
@router.post("/delete-unpinned", response_model=BulkDeleteUnpinnedResponse)
def delete_all_unpinned_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deletes all unpinned notifications for the currently authenticated user.
    Pinned notifications are strictly preserved and remain in the active inbox.
    Scope is limited strictly to the authenticated user's records.
    """
    res = NotificationService.delete_all_unpinned_notifications(db=db, user_id=current_user.id)
    sync_bus.publish(entity="notifications", action="DELETE_UNPINNED", user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    res.update(counts)
    return res


@router.delete("/read", response_model=dict)
@router.post("/delete-read", response_model=dict)
def delete_all_read_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deletes all read notifications for the currently authenticated user.
    Pinned notifications are strictly preserved even if marked read.
    """
    res = NotificationService.delete_all_read_notifications(db=db, user_id=current_user.id)
    sync_bus.publish(entity="notifications", action="DELETE_READ", user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    res.update(counts)
    return res


@router.delete("/{log_id}", response_model=NotificationActionResponse)
@router.post("/{log_id}/delete", response_model=NotificationActionResponse)
def delete_notification(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Soft-deletes a notification for the current authenticated user.
    Pinned notifications are strictly protected and cannot be deleted until unpinned.
    The notification will no longer appear in the user's inbox or unread count.
    """
    log = db.query(NotificationLog).filter(
        NotificationLog.id == log_id,
        NotificationLog.user_id == current_user.id,
        NotificationService._active_filter(),
    ).first()
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied",
        )
    if log.is_pinned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pinned notifications cannot be deleted. Please unpin before deleting.",
        )

    success = NotificationService.soft_delete_notification(db=db, log_id=log_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete notification or notification is pinned",
        )
    sync_bus.publish(entity="notifications", action="DELETE", entity_id=log_id, user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {
        "success": True,
        "id": log_id,
        **counts,
        "message": "Notification deleted successfully",
    }


@router.post("/{log_id}/pin", response_model=NotificationActionResponse)
def pin_notification(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Pins a notification to the top for the current authenticated user.
    """
    success = NotificationService.pin_notification(db=db, log_id=log_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied",
        )
    sync_bus.publish(entity="notifications", action="PIN", entity_id=log_id, user_id=current_user.id)
    return {
        "success": True,
        "id": log_id,
        "message": "Notification pinned to top",
    }


@router.post("/{log_id}/unpin", response_model=NotificationActionResponse)
def unpin_notification(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Unpins a notification for the current authenticated user.
    """
    success = NotificationService.unpin_notification(db=db, log_id=log_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied",
        )
    sync_bus.publish(entity="notifications", action="UNPIN", entity_id=log_id, user_id=current_user.id)
    return {
        "success": True,
        "id": log_id,
        "message": "Notification unpinned",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Admin Notification Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@admin_router.get("/metrics")
def get_notification_metrics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Retrieves summary metrics for the Admin Notification Center:
    Active registered device tokens, total dispatched logs, pending scheduled items,
    and reminder configuration state.
    """
    active_tokens = db.query(DeviceToken).filter(DeviceToken.is_active == True).count()
    active_users_count = db.query(DeviceToken.user_id).filter(DeviceToken.is_active == True).distinct().count()
    student_active_tokens = (
        db.query(DeviceToken)
        .join(User, DeviceToken.user_id == User.id)
        .filter(DeviceToken.is_active == True, User.role == "STUDENT")
        .count()
    )
    faculty_active_tokens = (
        db.query(DeviceToken)
        .join(User, DeviceToken.user_id == User.id)
        .filter(DeviceToken.is_active == True, User.role == "FACULTY")
        .count()
    )
    total_logs = db.query(NotificationLog).count()
    pending_scheduled = db.query(ScheduledNotification).filter(ScheduledNotification.status == "PENDING").count()
    settings = NotificationService.get_settings(db)
    from app.models.policy import SystemSetting
    last_heartbeat = db.query(SystemSetting).filter(SystemSetting.key == "notification.last_reminder_check_at").first()
    return {
        "active_device_tokens": active_tokens,
        "active_users_count": active_users_count,
        "student_active_tokens": student_active_tokens,
        "faculty_active_tokens": faculty_active_tokens,
        "total_dispatched_logs": total_logs,
        "pending_scheduled": pending_scheduled,
        "last_scheduler_heartbeat": last_heartbeat.value if last_heartbeat else None,
        "student_next_class_enabled": bool(settings.get("student_next_class_enabled", True)),
        "student_next_class_lead_minutes": int(settings.get("student_next_class_lead_minutes", 10)),
        "faculty_next_class_enabled": bool(settings.get("faculty_next_class_enabled", True)),
        "faculty_next_class_lead_minutes": int(settings.get("faculty_next_class_lead_minutes", 15)),
        "attendance_status_enabled": bool(settings.get("attendance_status_enabled", True)),
        "admin_announcements_enabled": bool(settings.get("admin_announcements_enabled", True)),
    }


@admin_router.get("/settings", response_model=NotificationSettingsOut)
def get_notification_settings(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Retrieves current Admin notification configuration.
    """
    settings = NotificationService.get_settings(db)
    return NotificationSettingsOut(**settings)


@admin_router.put("/settings", response_model=NotificationSettingsOut)
def update_notification_settings(
    payload: NotificationSettingsUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Updates Admin notification configuration (independent student/faculty lead times and switches).
    """
    updates = payload.model_dump(exclude_unset=True)
    updated = NotificationService.update_settings(db, updates)
    return NotificationSettingsOut(**updated)


@admin_router.get("/departments")
def get_notification_departments(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Returns distinct active departments for notification composer DEPARTMENT targeting."""
    stu_depts = db.query(Student.department).filter(Student.is_deleted == False, Student.department.isnot(None)).distinct().all()
    fac_depts = db.query(Faculty.department).filter(Faculty.is_deleted == False, Faculty.department.isnot(None)).distinct().all()
    names = sorted({str(r[0]).strip() for r in (stu_depts + fac_depts) if r[0] and str(r[0]).strip()})
    return {"departments": names}


@admin_router.get("/outbox/{batch_id}")
def get_push_outbox_batch_status(
    batch_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Returns real-time status of a background Web Push delivery batch."""
    return PushOutboxService.get_batch_status(db=db, batch_id=batch_id)


@admin_router.post("/send", response_model=AdminCustomNotificationResponse)
def send_custom_notification(
    payload: AdminCustomNotificationCreate,
    background_tasks: BackgroundTasks,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Admin sends custom notification targeting Students, Faculty, HODs, Principals, or All users.
    Supports targeting by ALL, CLASS, DEPARTMENT, or USER with persistent Web Push outbox dispatch.
    """
    try:
        res = NotificationService.send_custom_admin_notification(
            db=db,
            admin_user=admin,
            audience=payload.audience,
            target_type=payload.target_type,
            target_id=payload.target_id,
            title=payload.title,
            body=payload.body,
            channel=payload.channel,
            priority=payload.priority,
            route=payload.route,
            scheduled_at=payload.scheduled_at,
            defer_web_push=True,
        )
        batch_id = res.get("outbox_batch_id")
        if batch_id and int(res.get("queued_for_delivery") or 0) > 0:
            background_tasks.add_task(PushOutboxService.drain_batch_in_background, batch_id)
        return AdminCustomNotificationResponse(**res)
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))
    except Exception as exc:
        logger.exception("Failed to send custom notification: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Notification sending failed: {str(exc)}",
        )


@admin_router.get("/scheduled", response_model=List[ScheduledNotificationOut])
def get_scheduled_notifications(
    status_filter: Optional[str] = Query(None, description="Optional status filter (PENDING, SENT, CANCELLED)"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Retrieves pending or past scheduled notifications created by administrators.
    """
    query = db.query(ScheduledNotification)
    if status_filter:
        query = query.filter(ScheduledNotification.status == status_filter.upper())
    return query.order_by(ScheduledNotification.scheduled_at.desc()).limit(100).all()


@admin_router.delete("/scheduled/{schedule_id}")
def cancel_scheduled_notification(
    schedule_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Cancels a pending scheduled notification.
    """
    success = NotificationService.cancel_scheduled_notification(db=db, sched_id=schedule_id, admin_user=admin)
    if not success:
        raise HTTPException(status_code=404, detail="Scheduled notification not found or already processed")
    return {"success": True, "message": f"Scheduled notification {schedule_id} cancelled"}


@admin_router.post("/trigger-reminders", response_model=NextClassReminderCheckResult)
def trigger_next_class_reminders(
    reference_time: Optional[str] = Query(None, description="Optional ISO or HH:MM reference time for simulation"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Triggers an on-demand check of the Next-Class Reminder Engine.
    Uses Asia/Kolkata timezone and timetable source of truth.
    """
    ref_dt = None
    if reference_time:
        try:
            if "T" in reference_time:
                ref_dt = datetime.fromisoformat(reference_time).replace(tzinfo=TIMEZONE_KOLKATA)
            elif ":" in reference_time:
                now_k = datetime.now(TIMEZONE_KOLKATA)
                parts = reference_time.split(":")
                ref_dt = now_k.replace(hour=int(parts[0]), minute=int(parts[1]), second=0)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid reference_time format: {e}")

    result = NotificationService.check_and_send_next_class_reminders(db=db, reference_dt=ref_dt)
    return NextClassReminderCheckResult(**result)


@admin_router.get("/logs", response_model=List[NotificationLogOut])
def get_notification_logs(
    notification_type: Optional[str] = Query(None, description="Filter by notification type"),
    delivery_status: Optional[str] = Query(None, description="Filter by delivery status"),
    date_filter: Optional[str] = Query(None, description="Filter by reference date (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0, description="Offset for pagination"),
    limit: int = Query(100, ge=1, le=500, description="Page limit"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Retrieves system notification logs for Admin inspection and verification.
    Supports filtering by type, status, date, and pagination via skip/limit.
    """
    query = (
        db.query(NotificationLog)
        .options(
            joinedload(NotificationLog.user).joinedload(User.student_profile),
            joinedload(NotificationLog.user).joinedload(User.faculty_profile),
        )
    )
    if notification_type:
        query = query.filter(NotificationLog.notification_type == notification_type)
    if delivery_status:
        query = query.filter(NotificationLog.status == delivery_status)
    if date_filter:
        query = query.filter(NotificationLog.reference_date == date_filter)
    return query.order_by(NotificationLog.created_at.desc(), NotificationLog.id.desc()).offset(skip).limit(limit).all()

