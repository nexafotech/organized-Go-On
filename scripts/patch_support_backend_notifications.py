import sys
import os

filepath = "app/api/admin_hod_integration.py"
with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Imports
if "from app.services.sync_bus import sync_bus" not in content:
    import_target = "from app.services.account_deletion_service import ("
    import_replacement = (
        "from app.services.sync_bus import sync_bus\n"
        "from app.services.web_push_service import WebPushService\n"
        "from app.services.fcm_service import FCMService\n"
        "from app.services.account_deletion_service import ("
    )
    content = content.replace(import_target, import_replacement, 1)
    print("Added sync_bus and push imports to admin_hod_integration.py")

# 2. Enhance _notify_user to dispatch WebPush and FCM
old_notify = """def _notify_user(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN", data_payload: Optional[str] = None):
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
    db.add(log)"""

new_notify = """def _notify_user(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN", data_payload: Optional[str] = None):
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
        pass"""

if old_notify in content:
    content = content.replace(old_notify, new_notify, 1)
    print("Enhanced _notify_user with WebPush and FCM")
else:
    print("Warning: old_notify not found, might already be updated")

# 3. Enhance admin_reply_support_ticket with sync_bus publishing
old_reply_tail = """    db.commit()

    return {"message": "Admin reply sent successfully.", "message_id": msg.id}"""

new_reply_tail = """    db.commit()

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
            user_id=ticket.created_by_user_id,
            message=clean_msg,
            message_id=msg.id,
        )
        sync_bus.publish(
            entity="notifications",
            action="NEW",
            entity_id=ticket.id,
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            user_id=ticket.created_by_user_id,
            sender_name="Super Admin",
            title=f"Super Admin Replied: {ticket.ticket_number}",
            body=f"Admin responded to your ticket '{ticket.title}': {clean_msg[:120]}...",
            route="support_tickets",
            message_id=msg.id,
        )
    except Exception:
        pass

    return {"message": "Admin reply sent successfully.", "message_id": msg.id}"""

if old_reply_tail in content:
    content = content.replace(old_reply_tail, new_reply_tail, 1)
    print("Added sync_bus.publish to admin_reply_support_ticket")

# 4. Add POST /support-tickets for creating a new support conversation/ticket from admin
if "@router.post(\"/support-tickets\")" not in content:
    create_ticket_code = """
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
        "MEDIUM": TicketPriority.MEDIUM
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
"""
    # Insert right before class AdminTicketReplyRequest
    target_pos = content.find("class AdminTicketReplyRequest(BaseModel):")
    if target_pos != -1:
        content = content[:target_pos] + create_ticket_code + "\n\n" + content[target_pos:]
        print("Added POST /support-tickets endpoint")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(content)

print("Finished patching admin_hod_integration.py")
