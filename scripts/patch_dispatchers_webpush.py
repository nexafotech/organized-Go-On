import re

# 1. Patch fcm_service.py
with open("app/services/fcm_service.py", "r", encoding="utf-8") as f:
    fcm_code = f.read()

web_push_fcm_block = """
        # Dispatch to any active Web Push subscriptions for this user (cross-platform web push)
        try:
            from app.services.web_push_service import WebPushService
            web_res = WebPushService.send_to_user(
                db=db,
                user_id=user_id,
                title=title,
                body=body,
                data=data,
                tag=collapse_key or channel_id,
            )
            if web_res.get("sent", 0) > 0:
                results.append({"platform": "web_push", "status": "SENT", "sent_count": web_res["sent"]})
        except Exception as web_err:
            logger.debug("[FCMService] Web push dispatch exception: %s", web_err)
"""

if "from app.services.web_push_service import WebPushService" not in fcm_code:
    # insert before 'return results' inside send_push_to_user_devices
    fcm_code = fcm_code.replace("        return results", web_push_fcm_block + "\n        return results", 1)
    with open("app/services/fcm_service.py", "w", encoding="utf-8") as f:
        f.write(fcm_code)
    print("Patched fcm_service.py successfully!")
else:
    print("fcm_service.py already patched.")

# 2. Patch notification_service.py
with open("app/services/notification_service.py", "r", encoding="utf-8") as f:
    notif_code = f.read()

web_push_broadcast_block = """
        # Dispatch Web Push to all targeted recipient users (cross-platform web push)
        try:
            from app.services.web_push_service import WebPushService
            recip_ids = [u.id for u in recipient_users]
            if recip_ids:
                web_broadcast_res = WebPushService.send_to_users(
                    db=db,
                    user_ids=recip_ids,
                    title=resolved_title,
                    body=resolved_body,
                    data=data_payload,
                    tag=channel,
                )
                logger.info("[NotificationService] Web push broadcast to %d recipients: sent=%s", len(recip_ids), web_broadcast_res.get("sent", 0))
        except Exception as web_broadcast_err:
            logger.warning("[NotificationService] Web push broadcast error: %s", web_broadcast_err)
"""

if "WebPushService.send_to_users" not in notif_code:
    # insert right after multicast_res assignment in _dispatch_notification_to_recipients
    marker = "devices_targeted_count = multicast_res.get(\"total_tokens\", 0)"
    if marker in notif_code:
        notif_code = notif_code.replace(marker, web_push_broadcast_block + "\n            " + marker, 1)
        with open("app/services/notification_service.py", "w", encoding="utf-8") as f:
            f.write(notif_code)
        print("Patched notification_service.py successfully!")
    else:
        print("Could not find marker in notification_service.py!")
else:
    print("notification_service.py already patched.")
