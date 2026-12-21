import json



import logging



import os



import time



import uuid

import hashlib



from datetime import datetime, timezone, timedelta



from typing import Dict, Any, List, Optional, Tuple, Set



from sqlalchemy.orm import Session



from app.models.notification import DeviceToken, NotificationDeliveryStatus







logger = logging.getLogger(__name__)







try:



    from dotenv import load_dotenv



    load_dotenv()



except ImportError:



    pass







# Firebase Admin SDK initialization state



_firebase_initialized = False



_firebase_app = None







# FCM Maximum Multicast Batch Size according to Firebase specifications



FCM_BATCH_SIZE = 500











def get_firebase_app():



    """



    Lazily initialize Firebase Admin SDK if credentials exist.



    Looks for:



      1. FIREBASE_CREDENTIALS_PATH (path to serviceAccountKey.json)



      2. GOOGLE_APPLICATION_CREDENTIALS (path to serviceAccountKey.json)



      3. FIREBASE_CREDENTIALS_JSON (raw JSON string)



    If none are configured, defaults to mock/simulated dispatch mode.



    """



    global _firebase_initialized, _firebase_app



    if _firebase_initialized and _firebase_app is not None:



        return _firebase_app







    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")



    if not cred_path:



        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))



        candidate_paths = [



            os.path.join(base_dir, "secrets", "firebase_service_account.json"),



            os.path.join(base_dir, "secrets", "serviceAccountKey.json"),



            os.path.join(base_dir, "firebase_service_account.json"),



            os.path.join(base_dir, "serviceAccountKey.json"),



        ]



        # Dynamically discover any service account or adminsdk JSON in secrets/



        secrets_dir = os.path.join(base_dir, "secrets")



        if os.path.isdir(secrets_dir):



            try:



                for fname in sorted(os.listdir(secrets_dir)):



                    if fname.endswith(".json") and any(k in fname.lower() for k in ["adminsdk", "service_account", "serviceaccount", "firebase"]):



                        candidate_paths.append(os.path.join(secrets_dir, fname))



            except Exception:



                pass







        # Also check project root for downloaded adminsdk keys



        try:



            for fname in sorted(os.listdir(base_dir)):



                if fname.endswith(".json") and any(k in fname.lower() for k in ["adminsdk", "serviceaccount"]):



                    candidate_paths.append(os.path.join(base_dir, fname))



        except Exception:



            pass







        for p in candidate_paths:



            if os.path.exists(p) and os.path.getsize(p) > 50:



                cred_path = p



                break







    cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")







    try:



        import firebase_admin



        from firebase_admin import credentials







        if cred_path and os.path.exists(cred_path):



            cred = credentials.Certificate(cred_path)



            if not firebase_admin._apps:



                _firebase_app = firebase_admin.initialize_app(cred)



            else:



                _firebase_app = firebase_admin.get_app()



            _firebase_initialized = True



            logger.info("Firebase Admin SDK successfully initialized from certificate path: %s", cred_path)



        elif cred_json and len(cred_json.strip()) > 50:



            cred_dict = json.loads(cred_json)



            cred = credentials.Certificate(cred_dict)



            if not firebase_admin._apps:



                _firebase_app = firebase_admin.initialize_app(cred)



            else:



                _firebase_app = firebase_admin.get_app()



            _firebase_initialized = True



            logger.info("Firebase Admin SDK successfully initialized from JSON string environment variable")



        else:



            logger.info("No Firebase credentials provided. FCM service operating in unconfigured mode.")



            _firebase_initialized = False



            _firebase_app = None



    except Exception as exc:



        logger.warning("Could not initialize Firebase Admin SDK: %s. Operating in unconfigured mode.", exc)



        _firebase_initialized = False



        _firebase_app = None







    return _firebase_app











def reset_firebase_app():



    """Reset Firebase Admin SDK state (used primarily in test fixtures)."""



    global _firebase_initialized, _firebase_app



    try:



        import firebase_admin



        if _firebase_app is not None:



            firebase_admin.delete_app(_firebase_app)



    except Exception:



        pass



    _firebase_initialized = False



    _firebase_app = None











def mask_token(token: Optional[str]) -> str:



    """Masks device tokens to protect credentials in log files."""



    if not token:



        return "<empty>"



    clean = token.strip()



    if len(clean) <= 12:



        return f"{clean[:4]}...***"



    return f"{clean[:6]}...{clean[-4:]}"











def is_token_unregistered_error(exc: Exception) -> bool:



    """



    Detects if an exception indicates a permanent token failure:



    e.g. UnregisteredError, SenderIdMismatchError, InvalidArgumentError,



    or unregistered/invalid token strings.



    """



    err_str = str(exc).lower()



    exc_type = type(exc).__name__.lower()



    code_str = str(getattr(exc, "code", "")).lower()







    permanent_keywords = [



        "unregistered",



        "registration-token-not-registered",



        "invalid-registration-token",



        "not found",



        "not_found",



        "invalid_argument",



        "invalid-argument",



        "mismatch",



        "sender_id_mismatch",



        "senderidmismatch",



        "entity was not found",



    ]



    return any(k in err_str or k in exc_type or k in code_str for k in permanent_keywords)











def is_transient_error(exc: Exception) -> bool:



    """



    Detects if an exception indicates a transient failure suitable for retry:



    e.g. timeouts, rate limiting / quota, server unavailable, network resets.



    """



    err_str = str(exc).lower()



    exc_type = type(exc).__name__.lower()







    transient_keywords = [



        "unavailable",



        "deadline_exceeded",



        "deadline exceeded",



        "timeout",



        "timed out",



        "quota",



        "resource_exhausted",



        "too many requests",



        "internal",



        "connection reset",



    ]



    return any(k in err_str or k in exc_type for k in transient_keywords)











def sanitize_payload(

    title: str,

    body: str,

    data: Optional[Dict[str, Any]] = None,

) -> Tuple[str, str, Dict[str, str]]:

    """

    Sanitizes push notification contents according to FCM constraints:

    - Enforces title max length 200

    - Enforces body max length 1000

    - Strictly forbids empty notifications and generic 'Go-On' title fallback

    - Resolves contextual event-specific titles (e.g. Attendance Update, Next Class Reminder)

    - Injects deterministic 31-bit integer ID, correlation_id, and UTC timestamps

    """

    clean_title = (title or "").strip()[:200]

    clean_body = (body or "").strip()[:1000]



    raw_data = data or {}

    str_data: Dict[str, str] = {}

    for k, v in raw_data.items():

        if v is not None:

            str_data[str(k)] = str(v)



    clean_channel = str_data.get("channel_id", "")

    clean_type = str_data.get("type", "")



    # 1. Reject plain generic 'Go-On' or blank title in favor of descriptive event title

    if not clean_title or clean_title.strip() == "Go-On":

        if "attendance" in clean_channel.lower() or "attendance" in clean_type.lower():

            clean_title = "Attendance Update"

        elif "next_class" in clean_channel.lower() or "next_class" in clean_type.lower():

            clean_title = "Next Class Reminder"

        elif "admin" in clean_channel.lower() or "announcement" in clean_type.lower():

            clean_title = "College Announcement"

        elif "account" in clean_channel.lower():

            clean_title = "Account Alert"

        else:

            clean_title = "College Alert"



    # 2. Strict non-empty body validation: never dispatch a notification without descriptive text

    if not clean_body:

        if "next_class" in clean_channel.lower() or "next_class" in clean_type.lower():

            clean_body = "You have an upcoming scheduled class."

        elif "attendance" in clean_channel.lower() or "attendance" in clean_type.lower():

            clean_body = "Your attendance record has been updated."

        elif "admin" in clean_channel.lower():

            clean_body = "An official administration announcement has been published."

        else:

            clean_body = "You have a new update in Go-On."



    # Mirror non-empty title and body in data payload for client background deserialization

    str_data["title"] = clean_title

    str_data["body"] = clean_body



    # Attach diagnostic latency tracking metadata (UTC)

    now_utc_str = datetime.now(timezone.utc).isoformat()

    if "correlation_id" not in str_data:

        str_data["correlation_id"] = f"cid-{uuid.uuid4().hex[:12]}"



    if "fcm_dispatched_at_utc" not in str_data:

        str_data["fcm_dispatched_at_utc"] = now_utc_str



    if "event_created_at_utc" not in str_data:

        str_data["event_created_at_utc"] = now_utc_str



    # Ensure deterministic positive 31-bit integer 'id' string is present in data

    # Uses MD5 to remain consistent across different process lifetimes

    if "id" not in str_data or not str_data["id"]:

        cid = str_data.get("correlation_id", "")

        m_type = str_data.get("type", "")

        key_str = f"{clean_title}:{clean_body}:{m_type}:{cid}"

        h = int(hashlib.md5(key_str.encode("utf-8"), usedforsecurity=False).hexdigest()[:8], 16) & 0x7FFFFFFF

        str_data["id"] = str(h)



    # Check payload size constraint (FCM limits data payloads to 4096 bytes)



    try:



        encoded_len = len(json.dumps(str_data).encode("utf-8"))



        if encoded_len > 4000:



            logger.warning("FCM data payload size (%d bytes) is near or exceeds 4KB limit", encoded_len)



    except Exception:



        pass







    return clean_title, clean_body, str_data











def deactivate_tokens(db: Session, tokens: List[str]) -> int:



    """Deactivates invalid or unregistered tokens in the database."""



    if not tokens:



        return 0



    clean_tokens = [t.strip() for t in tokens if t and t.strip()]



    if not clean_tokens:



        return 0







    updated = (



        db.query(DeviceToken)



        .filter(DeviceToken.token.in_(clean_tokens), DeviceToken.is_active == True)



        .update({"is_active": False}, synchronize_session="fetch")



    )



    db.commit()



    db.expire_all()



    logger.info("Deactivated %d invalid FCM token(s): %s", updated, [mask_token(t) for t in clean_tokens[:5]])



    return updated











class FCMService:



    @staticmethod



    def send_push_to_token(



        db: Session,



        token: str,



        title: str,



        body: str,



        data: Optional[Dict[str, Any]] = None,



        channel_id: str = "GO_ON_GENERAL",



        high_importance: bool = False,



        ttl_seconds: Optional[int] = None,



        collapse_key: Optional[str] = None,



        max_retries: int = 2,



    ) -> Dict[str, Any]:



        """



        Sends an FCM push notification to a single device token.



        - Sanitizes payload and injects correlation timestamps



        - Measures FCM network request latency accurately



        - Uses AndroidConfig high priority for time-sensitive notifications to bypass Doze delays



        - Retries on transient network/quota errors with exponential backoff



        - Immediately deactivates stale/invalid tokens on permanent FCM rejection



        """



        if not token or not token.strip():



            return {"success": False, "error": "Empty device token", "latency_ms": 0.0, "simulated": False}







        clean_token = token.strip()



        title, body, str_data = sanitize_payload(title, body, data)



        cid = str_data.get("correlation_id", "none")







        # Determine effective priority: time-sensitive channels always demand high priority



        is_high = high_importance or channel_id in (



            "GO_ON_NEXT_CLASS",



            "GO_ON_ATTENDANCE",



            "GO_ON_ADMIN",



            "GO_ON_ACCOUNT",



        )







        app = get_firebase_app()



        if app is not None:



            from firebase_admin import messaging







            android_notification = messaging.AndroidNotification(



                title=title,



                body=body,



                icon="ic_notification",



                channel_id=channel_id,



                ticker=title,



                priority="max" if is_high else "high",



                default_sound=True,



                default_vibrate_timings=True,



                visibility="public",



            )







            android_kwargs: Dict[str, Any] = {



                "priority": "high" if is_high else "normal",



                "notification": android_notification,



                "data": str_data,



            }



            if ttl_seconds is not None:



                android_kwargs["ttl"] = timedelta(seconds=ttl_seconds)



            if collapse_key:



                android_kwargs["collapse_key"] = collapse_key







            android_config = messaging.AndroidConfig(**android_kwargs)







            apns_config = messaging.APNSConfig(



                headers={



                    "apns-priority": "10" if is_high else "5",



                },



                payload=messaging.APNSPayload(



                    aps=messaging.Aps(



                        alert=messaging.ApsAlert(



                            title=title,



                            body=body,



                        ),



                        sound="default",



                        badge=1,



                        content_available=True,



                    ),



                    custom_data=str_data,



                ),



            )







            message = messaging.Message(



                token=clean_token,



                notification=messaging.Notification(



                    title=title,



                    body=body,



                ),



                data=str_data,



                android=android_config,



                apns=apns_config,



            )







            last_error = ""



            for attempt in range(max_retries + 1):



                try:



                    req_start = time.perf_counter()



                    response = messaging.send(message)



                    latency_ms = (time.perf_counter() - req_start) * 1000.0



                    logger.info(



                        "[FCM LATENCY] Single push delivered to token %s in %.2fms | msg_id=%s | cid=%s",



                        mask_token(clean_token),



                        latency_ms,



                        response,



                        cid,



                    )



                    return {



                        "success": True,



                        "message_id": response,



                        "latency_ms": round(latency_ms, 2),



                        "correlation_id": cid,



                        "simulated": False,



                    }



                except Exception as exc:



                    last_error = str(exc)



                    if is_token_unregistered_error(exc):



                        logger.warning(



                            "Permanent FCM error for token %s: %s. Deactivating token. (cid=%s)",



                            mask_token(clean_token),



                            last_error,



                            cid,



                        )



                        deactivate_tokens(db, [clean_token])



                        return {



                            "success": False,



                            "error": last_error,



                            "deactivated": True,



                            "latency_ms": 0.0,



                            "correlation_id": cid,



                            "simulated": False,



                        }







                    if is_transient_error(exc) and attempt < max_retries:



                        backoff = 0.5 * (attempt + 1)



                        logger.warning(



                            "Transient FCM error for token %s (attempt %d/%d): %s. Retrying in %.1fs... (cid=%s)",



                            mask_token(clean_token),



                            attempt + 1,



                            max_retries,



                            last_error,



                            backoff,



                            cid,



                        )



                        time.sleep(backoff)



                        continue







                    logger.warning("FCM delivery failed for token %s: %s (cid=%s)", mask_token(clean_token), last_error, cid)



                    break







            return {"success": False, "error": last_error, "latency_ms": 0.0, "correlation_id": cid, "simulated": False}







        # When Firebase Admin SDK is not initialized, truthfully report unconfigured state







        err_msg = (



            "Firebase Admin SDK is not configured. Missing FIREBASE_CREDENTIALS_PATH "



            "or GOOGLE_APPLICATION_CREDENTIALS environment variable. Real push notification could not be dispatched."



        )



        logger.warning("[FCM NOT CONFIGURED] Push notification to %s blocked: %s", mask_token(clean_token), err_msg)



        return {



            "success": False,



            "error": err_msg,



            "latency_ms": 0.0,



            "correlation_id": cid,



            "simulated": False,



            "status": "NOT_CONFIGURED",



        }







    @staticmethod



    def send_multicast_push(



        db: Session,



        tokens: List[str],



        title: str,



        body: str,



        data: Optional[Dict[str, Any]] = None,



        channel_id: str = "GO_ON_GENERAL",



        high_importance: bool = False,



        ttl_seconds: Optional[int] = None,



        collapse_key: Optional[str] = None,



    ) -> Dict[str, Any]:



        """



        Sends an FCM multicast push notification to up to thousands of device tokens,



        automatically chunking into batches of 500 (FCM limits).



        - Deactivates invalid/expired tokens in bulk



        - Tracks sent vs failed count accurately



        - Instruments batch latency and correlation metrics



        """



        # Deduplicate and clean tokens



        unique_tokens = list(dict.fromkeys(t.strip() for t in tokens if t and t.strip()))



        if not unique_tokens:



            return {



                "total_tokens": 0,



                "sent_count": 0,



                "failed_count": 0,



                "deactivated_tokens": 0,



                "latency_ms": 0.0,



                "correlation_id": (data or {}).get("correlation_id", ""),



                "simulated": False,



                "message_ids": [],



            }







        title, body, str_data = sanitize_payload(title, body, data)



        cid = str_data.get("correlation_id", "none")







        is_high = high_importance or channel_id in (



            "GO_ON_NEXT_CLASS",



            "GO_ON_ATTENDANCE",



            "GO_ON_ADMIN",



            "GO_ON_ACCOUNT",



        )







        app = get_firebase_app()







        if app is not None:



            from firebase_admin import messaging







            android_notification = messaging.AndroidNotification(



                title=title,



                body=body,



                icon="ic_notification",



                channel_id=channel_id,



                ticker=title,



                priority="max" if is_high else "high",



                default_sound=True,



                default_vibrate_timings=True,



                visibility="public",



            )



            android_kwargs: Dict[str, Any] = {



                "priority": "high" if is_high else "normal",



                "notification": android_notification,



                "data": str_data,



            }



            if ttl_seconds is not None:



                android_kwargs["ttl"] = timedelta(seconds=ttl_seconds)



            if collapse_key:



                android_kwargs["collapse_key"] = collapse_key







            android_config = messaging.AndroidConfig(**android_kwargs)



            apns_config = messaging.APNSConfig(



                headers={"apns-priority": "10" if is_high else "5"},



                payload=messaging.APNSPayload(



                    aps=messaging.Aps(



                        alert=messaging.ApsAlert(title=title, body=body),



                        sound="default",



                        badge=1,



                        content_available=True,



                    ),



                    custom_data=str_data,



                ),



            )







            total_sent = 0



            total_failed = 0



            message_ids: List[str] = []



            tokens_to_deactivate: Set[str] = set()



            successful_tokens: List[str] = []



            failed_tokens: List[str] = []



            total_batch_latency = 0.0







            # Process in chunks of FCM_BATCH_SIZE (500)



            for i in range(0, len(unique_tokens), FCM_BATCH_SIZE):



                chunk = unique_tokens[i : i + FCM_BATCH_SIZE]



                multicast_message = messaging.MulticastMessage(



                    tokens=chunk,



                    notification=messaging.Notification(title=title, body=body),



                    data=str_data,



                    android=android_config,



                    apns=apns_config,



                )







                try:



                    req_start = time.perf_counter()



                    batch_response = messaging.send_each_for_multicast(multicast_message)



                    batch_lat = (time.perf_counter() - req_start) * 1000.0



                    total_batch_latency += batch_lat



                    logger.info(



                        "[FCM MULTICAST LATENCY] Batch of %d tokens sent in %.2fms | success=%d, failure=%d | cid=%s",



                        len(chunk),



                        batch_lat,



                        batch_response.success_count,



                        batch_response.failure_count,



                        cid,



                    )



                except Exception as exc:



                    logger.error("Multicast send failed for batch of %d tokens: %s (cid=%s)", len(chunk), exc, cid)



                    total_failed += len(chunk)



                    failed_tokens.extend(chunk)



                    continue







                for idx, resp in enumerate(batch_response.responses):



                    tok = chunk[idx]



                    if resp.success:



                        total_sent += 1



                        successful_tokens.append(tok)



                        if resp.message_id:



                            message_ids.append(resp.message_id)



                    else:



                        total_failed += 1



                        failed_tokens.append(tok)



                        if resp.exception and is_token_unregistered_error(resp.exception):



                            tokens_to_deactivate.add(tok)







            deactivated_count = 0



            if tokens_to_deactivate:



                deactivated_count = deactivate_tokens(db, list(tokens_to_deactivate))







            logger.info(



                "FCM Multicast completed: total=%d, sent=%d, failed=%d, deactivated=%d, total_latency=%.2fms | cid=%s",



                len(unique_tokens),



                total_sent,



                total_failed,



                deactivated_count,



                total_batch_latency,



                cid,



            )







            return {



                "total_tokens": len(unique_tokens),



                "sent_count": total_sent,



                "failed_count": total_failed,



                "deactivated_tokens": deactivated_count,



                "latency_ms": round(total_batch_latency, 2),



                "correlation_id": cid,



                "simulated": False,



                "message_ids": message_ids,



                "successful_tokens": successful_tokens,



                "failed_tokens": failed_tokens,



                "status": "FCM_ACCEPTED" if total_sent > 0 and total_failed == 0 else ("PARTIAL_FAILURE" if total_sent > 0 else ("FAILED" if total_failed > 0 else "STORED")),



            }







        # When Firebase Admin SDK is not initialized, truthfully report unconfigured state







        # Truthful production behavior: report unconfigured Firebase without fabricating delivery



        err_msg = (



            "Firebase Admin SDK is not configured on this server. "



            "Missing FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS environment variable. "



            "Push notifications were not sent."



        )



        logger.warning("[FCM NOT CONFIGURED] Multicast dispatch to %d tokens aborted: %s", len(unique_tokens), err_msg)



        return {



            "total_tokens": len(unique_tokens),



            "sent_count": 0,



            "failed_count": 0,



            "deactivated_tokens": 0,



            "latency_ms": 0.0,



            "correlation_id": cid,



            "simulated": False,



            "status": "NOT_CONFIGURED",



            "error": err_msg,



            "message_ids": [],



            "successful_tokens": [],



            "failed_tokens": [],



        }







    @staticmethod



    def send_push_to_user_devices(



        db: Session,



        user_id: int,



        title: str,



        body: str,



        data: Optional[Dict[str, Any]] = None,



        channel_id: str = "GO_ON_GENERAL",



        high_importance: bool = False,



        ttl_seconds: Optional[int] = None,



        collapse_key: Optional[str] = None,



    ) -> List[Dict[str, Any]]:



        """



        Sends an FCM push notification to all active devices registered to a user.



        Deduplicates tokens so no user device receives duplicate notifications.



        """



        active_tokens = (



            db.query(DeviceToken)



            .filter(DeviceToken.user_id == user_id, DeviceToken.is_active == True)



            .all()



        )



        # Deduplicate tokens



        seen_tokens = set()



        unique_tokens = []



        for dev in active_tokens:



            if dev.token and dev.token not in seen_tokens:



                seen_tokens.add(dev.token)



                unique_tokens.append(dev.token)







        results = []



        for token_str in unique_tokens:



            res = FCMService.send_push_to_token(



                db=db,



                token=token_str,



                title=title,



                body=body,



                data=data,



                channel_id=channel_id,



                high_importance=high_importance,



                ttl_seconds=ttl_seconds,



                collapse_key=collapse_key,



            )



            results.append(res)




        # Dispatch to any active Web Push subscriptions via idempotent persistent outbox
        try:
            from app.models.notification import WebPushSubscription
            from app.services.push_outbox_service import PushOutboxService

            notif_id = (data or {}).get("notification_id") or (data or {}).get("id")
            wp_tag = f"goon-{notif_id}" if notif_id else (collapse_key or channel_id)
            subs = (
                db.query(WebPushSubscription)
                .filter(
                    WebPushSubscription.user_id == user_id,
                    WebPushSubscription.is_active == True,
                )
                .all()
            )
            if subs:
                parsed_log_id = int(notif_id) if notif_id and str(notif_id).isdigit() else None
                enq = PushOutboxService.enqueue_web_push_jobs(
                    db=db,
                    entries=[
                        {
                            "notification_log_id": parsed_log_id,
                            "user_id": user_id,
                            "subscription_id": sub.id,
                            "title": title,
                            "body": body,
                            "data": data or {},
                            "tag": wp_tag,
                        }
                        for sub in subs
                    ],
                )
                drain = PushOutboxService.process_pending_jobs(
                    db=db,
                    batch_size=len(subs) + 5,
                    batch_id=enq.get("batch_id"),
                )
                if drain.get("accepted", 0) > 0:
                    results.append({"platform": "web_push", "success": True, "status": "SENT", "sent_count": drain["accepted"]})
                elif drain.get("retrying", 0) > 0:
                    results.append({"platform": "web_push", "success": False, "status": "RETRYING", "error": "Web push queued for retry."})
                elif enq.get("enqueued", 0) > 0 or len(subs) > 0:
                    results.append({
                        "platform": "web_push",
                        "success": False,
                        "status": "FAILED",
                        "error": f"Web push delivery failed for {drain.get('failed', 0) + drain.get('expired', 0)} browser subscription(s).",
                    })
        except Exception as web_err:
            logger.debug("[FCMService] Web push dispatch exception: %s", web_err)

        return results



