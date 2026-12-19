import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
try:
    from pywebpush import webpush, WebPushException
except ImportError:
    webpush = None
    class WebPushException(Exception): pass

from app.core.vapid_config import get_vapid_private_key_path, get_vapid_claims, get_vapid_public_key
from app.models.notification import WebPushSubscription

logger = logging.getLogger(__name__)


class WebPushService:
    @staticmethod
    def get_public_key() -> str:
        """Returns the base64url-encoded VAPID public key for PushManager subscription."""
        return get_vapid_public_key()

    @staticmethod
    def send_web_push(
        subscription: WebPushSubscription,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
        tag: Optional[str] = None,
        ttl: int = 86400,
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        """
        Sends an encrypted RFC 8291 Web Push notification with VAPID authentication.
        If the push service returns 404 or 410 Gone, marks the subscription as inactive.
        """
        clean_title = (title or "").strip()
        clean_body = (body or "").strip()

        if not clean_title or not clean_body:
            logger.warning("[WebPush] Rejecting empty notification payload: title='%s', body='%s'", clean_title, clean_body)
            return {"success": False, "error": "Title and body must not be empty"}

        if not subscription.endpoint or not subscription.p256dh or not subscription.auth:
            logger.warning("[WebPush] Subscription %s has missing keys or endpoint", subscription.id)
            return {"success": False, "error": "Invalid subscription data"}

        subscription_info = {
            "endpoint": subscription.endpoint,
            "keys": {
                "p256dh": subscription.p256dh,
                "auth": subscription.auth,
            },
        }

        # Relative asset paths so Service Worker resolves correctly under /app/ or / scopes
        payload_data = {
            "title": clean_title,
            "body": clean_body,
            "icon": "icons/Icon-192.png",
            "badge": "favicon.png",
            "data": data or {},
            "timestamp": int(datetime.now(timezone.utc).timestamp() * 1000),
        }
        if tag:
            payload_data["tag"] = tag

        json_payload = json.dumps(payload_data)

        # RFC Web Push limit is 4096 bytes total ciphertext
        if len(json_payload.encode("utf-8")) > 3800:
            logger.warning("[WebPush] Payload too large (%d bytes), truncating data", len(json_payload))
            payload_data["data"] = {"truncated": True}
            json_payload = json.dumps(payload_data)

        private_key_path = get_vapid_private_key_path()
        claims = get_vapid_claims()

        try:
            response = webpush(
                subscription_info=subscription_info,
                data=json_payload,
                vapid_private_key=private_key_path,
                vapid_claims=claims,
                ttl=ttl,
            )
            status_code = getattr(response, "status_code", 201) if response else 201

            if db:
                try:
                    subscription.last_used_at = datetime.now(timezone.utc)
                    db.commit()
                except Exception as commit_err:
                    logger.debug("[WebPush] Error updating last_used_at: %s", commit_err)

            logger.info(
                "[WebPush] Delivered push notification to subscription %s (platform: %s, status: %s)",
                subscription.id, subscription.platform, status_code
            )
            return {"success": True, "status_code": status_code}

        except WebPushException as ex:
            status_code = getattr(ex.response, "status_code", None) if getattr(ex, "response", None) is not None else None
            response_text = ""
            if getattr(ex, "response", None) is not None and hasattr(ex.response, "text"):
                try:
                    response_text = ex.response.text
                except Exception:
                    pass

            logger.warning(
                "[WebPush] WebPushException for subscription %s: code=%s, text=%s",
                subscription.id, status_code, response_text
            )

            # 404 Not Found or 410 Gone indicates the user revoked permission or the browser expired the endpoint
            if status_code in (404, 410):
                if db:
                    try:
                        subscription.is_active = False
                        db.commit()
                        logger.info("[WebPush] Deactivated expired subscription %s (HTTP %s)", subscription.id, status_code)
                    except Exception as deact_err:
                        logger.error("[WebPush] Error deactivating subscription %s: %s", subscription.id, deact_err)
                return {"success": False, "status_code": status_code, "expired": True, "error": f"Subscription expired (HTTP {status_code})"}

            return {"success": False, "status_code": status_code, "error": str(ex)}

        except Exception as ex:
            if db and ("EC key" in str(ex) or "curve" in str(ex).lower()):
                try:
                    subscription.is_active = False
                    db.commit()
                    logger.info("[WebPush] Deactivated malformed subscription %s", subscription.id)
                except Exception:
                    pass
            logger.warning("[WebPush] Error sending to subscription %s: %s", subscription.id, ex)
            return {"success": False, "error": str(ex)}

    @classmethod
    def send_to_user(
        cls,
        db: Session,
        user_id: int,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
        tag: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Dispatches web push notifications to all active subscriptions of a given user.
        """
        subscriptions = (
            db.query(WebPushSubscription)
            .filter(
                WebPushSubscription.user_id == user_id,
                WebPushSubscription.is_active == True,
            )
            .all()
        )

        if not subscriptions:
            return {"user_id": user_id, "sent": 0, "failed": 0, "subscriptions_found": 0}

        sent_count = 0
        failed_count = 0
        deactivated_count = 0

        for sub in subscriptions:
            res = cls.send_web_push(sub, title=title, body=body, data=data, tag=tag, db=db)
            if res.get("success"):
                sent_count += 1
            else:
                failed_count += 1
                if res.get("expired"):
                    deactivated_count += 1

        return {
            "user_id": user_id,
            "sent": sent_count,
            "failed": failed_count,
            "deactivated": deactivated_count,
            "subscriptions_found": len(subscriptions),
        }

    @classmethod
    def send_to_users(
        cls,
        db: Session,
        user_ids: List[int],
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
        tag: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Dispatches web push notifications to all active subscriptions of multiple users.
        """
        if not user_ids:
            return {"total_users": 0, "sent": 0, "failed": 0}

        subscriptions = (
            db.query(WebPushSubscription)
            .filter(
                WebPushSubscription.user_id.in_(user_ids),
                WebPushSubscription.is_active == True,
            )
            .all()
        )

        sent_count = 0
        failed_count = 0
        deactivated_count = 0
        sent_user_ids = set()
        failed_user_ids = set()

        for sub in subscriptions:
            res = cls.send_web_push(sub, title=title, body=body, data=data, tag=tag, db=db)
            if res.get("success"):
                sent_count += 1
                sent_user_ids.add(sub.user_id)
            else:
                failed_count += 1
                failed_user_ids.add(sub.user_id)
                if res.get("expired"):
                    deactivated_count += 1

        return {
            "total_users": len(user_ids),
            "subscriptions_found": len(subscriptions),
            "sent": sent_count,
            "failed": failed_count,
            "deactivated": deactivated_count,
            "sent_user_ids": sorted(sent_user_ids),
            "failed_user_ids": sorted(failed_user_ids),
        }
