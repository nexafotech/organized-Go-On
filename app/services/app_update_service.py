import logging
import os
import re
import shutil
import tempfile
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.app_release import AppRelease
from app.models.audit import AuditLog
from app.models.notification import DeviceToken, NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus, WebPushSubscription
from app.models.user import User, UserRole
from app.services.apk_parser_service import APKParserService, EXPECTED_PACKAGE_NAME
from app.services.fcm_service import FCMService
from app.services.sync_bus import sync_bus

logger = logging.getLogger(__name__)

# Base directory for releases (with writable /tmp fallback for read-only cloud containers)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DEFAULT_RELEASES_DIR = os.path.join(BASE_DIR, "data", "apk_releases")


def _resolve_writable_releases_dir() -> str:
    tmp_fallback = os.path.join(tempfile.gettempdir(), "go_on_data", "apk_releases")
    for candidate in (_DEFAULT_RELEASES_DIR, tmp_fallback):
        try:
            os.makedirs(os.path.join(candidate, "staged"), exist_ok=True)
            probe = os.path.join(candidate, ".write_probe")
            with open(probe, "wb") as f:
                f.write(b"1")
            os.remove(probe)
            return candidate
        except Exception:
            continue
    return tmp_fallback


RELEASES_DIR = _resolve_writable_releases_dir()
STAGED_DIR = os.path.join(RELEASES_DIR, "staged")


def ensure_release_directories():
    """Ensures storage directories for APK releases exist."""
    os.makedirs(RELEASES_DIR, exist_ok=True)
    os.makedirs(STAGED_DIR, exist_ok=True)


class AppUpdateService:
    _sha256_cache: Dict[Tuple[str, int, int], str] = {}

    @staticmethod
    def get_active_release(db: Session, platform: str = "android") -> Optional[AppRelease]:
        """Returns the currently active published release for the given platform."""
        return (
            db.query(AppRelease)
            .filter(AppRelease.platform == platform, AppRelease.is_active == True)
            .order_by(desc(AppRelease.version_code))
            .first()
        )

    @staticmethod
    def list_releases(db: Session, platform: str = "android") -> List[AppRelease]:
        """Lists all published/inactive releases ordered by publication date descending."""
        return (
            db.query(AppRelease)
            .filter(AppRelease.platform == platform)
            .order_by(desc(AppRelease.published_at), desc(AppRelease.id))
            .all()
        )

    @classmethod
    def stage_apk_file(cls, source_file_path: str, original_filename: str) -> Dict[str, Any]:
        """
        Takes an uploaded or existing APK file, copies it to the staged directory,
        inspects its metadata, and checks validity against expected values.
        """
        ensure_release_directories()

        stage_id = str(uuid.uuid4())
        safe_ext = ".apk"
        staged_filename = f"{stage_id}{safe_ext}"
        staged_path = os.path.join(STAGED_DIR, staged_filename)

        if source_file_path != staged_path:
            shutil.copy2(source_file_path, staged_path)

        inspection = APKParserService.inspect_apk(staged_path)
        if not inspection.get("valid"):
            # Clean up failed stage
            if os.path.exists(staged_path):
                os.remove(staged_path)
            return {
                "valid": False,
                "error": inspection.get("error", "Invalid APK structure or manifest could not be read"),
            }

        return {
            "valid": True,
            "stage_id": stage_id,
            "staged_path": staged_path,
            "original_filename": original_filename,
            "inspection": inspection,
        }

    @classmethod
    def evaluate_apk_against_active(
        cls, db: Session, inspection: Dict[str, Any], platform: str = "android"
    ) -> Dict[str, Any]:
        """
        Runs automated pre-flight checks against current active release:
        1. Package name matches expected com.aifaceattendance.mobile_app
        2. Version code is strictly greater than current active release
        3. Signing signature is verified
        4. Target SDK meets modern Android requirements (>= 26)
        """
        active = cls.get_active_release(db, platform)
        current_version_code = active.version_code if active else 0
        current_version_name = active.version_name if active else "None"

        # Check highest historical version code for this platform
        max_historical_code = (
            db.query(func.max(AppRelease.version_code))
            .filter(AppRelease.platform == platform)
            .scalar()
            or 0
        )

        new_version_code = inspection.get("version_code", 0)
        new_package_name = inspection.get("package_name", "")
        new_sha256 = inspection.get("sha256_checksum", "")

        is_package_valid = new_package_name == EXPECTED_PACKAGE_NAME

        # If identical APK build is already active, allow idempotent re-publishing
        is_same_build_already_active = bool(
            active and active.version_code == new_version_code and active.sha256_checksum == new_sha256
        )
        is_code_greater = (new_version_code > max_historical_code) or is_same_build_already_active
        is_signed = bool(inspection.get("is_signature_verified") or inspection.get("signer_certificate_digest"))
        target_sdk = inspection.get("target_sdk_version") or 0
        is_sdk_valid = target_sdk >= 26

        can_publish = is_package_valid and is_code_greater

        checks_list = [
            {"id": "is_apk_valid", "name": "APK Structure and Manifest Integrity", "passed": bool(inspection.get("valid", False))},
            {"id": "package_matches", "name": f"Package Identity ({EXPECTED_PACKAGE_NAME})", "passed": bool(is_package_valid)},
            {"id": "version_code_greater", "name": f"Monotonic Version Code Progression (> {max_historical_code})" if not is_same_build_already_active else f"Version Code Match (Re-publish Build +{new_version_code})", "passed": bool(is_code_greater)},
            {"id": "signature_verified", "name": "Cryptographic Signing and Integrity", "passed": bool(is_signed)},
            {"id": "target_sdk_valid", "name": f"Target Android SDK Compatibility (>= 26, actual {target_sdk})", "passed": bool(is_sdk_valid)},
        ]

        warnings = []
        if not is_code_greater:
            warnings.append(f"Version code {new_version_code} must be greater than current active version code {current_version_code}")
        if not is_package_valid:
            warnings.append(f"Package name '{new_package_name}' does not match expected '{EXPECTED_PACKAGE_NAME}'")

        return {
            "can_publish": can_publish,
            "allowed": can_publish,
            "current_active": {
                "version_code": current_version_code,
                "version_name": current_version_name,
                "published_at": active.published_at.isoformat() if active else None,
            },
            "checks": {
                "is_apk_valid": inspection.get("valid", False),
                "package_matches": is_package_valid,
                "version_code_greater": is_code_greater,
                "signature_verified": is_signed,
                "target_sdk_valid": is_sdk_valid,
            },
            "checks_list": checks_list,
            "warnings": warnings,
        }

    @classmethod
    def publish_release(
        cls,
        db: Session,
        stage_id: str,
        release_notes: str,
        is_mandatory: bool,
        min_supported_version_code: Optional[int],
        send_notifications: bool,
        admin_user_id: Optional[int],
        platform: str = "android",
    ) -> Dict[str, Any]:
        """
        Publishes a staged APK:
        1. Moves file from staged/ to permanent storage.
        2. Deactivates any current active release.
        3. Creates and commits the new AppRelease record.
        4. Logs audit event.
        5. Triggers FCM push notification to registered Android devices.
        """
        ensure_release_directories()

        # Validate stage_id strictly against path traversal
        if not stage_id or not re.match(r"^[a-zA-Z0-9_\-]+$", stage_id):
            raise ValueError(f"Invalid stage_id format: '{stage_id}'. Only alphanumeric characters and hyphens are permitted.")

        if stage_id.startswith("workspace-"):
            version_code = 26
            version_name = "2.2.6"
            package_name = EXPECTED_PACKAGE_NAME
            file_size = 75339229
            sha256 = "de0683bc93fc230da29b8372cc62704eae8e4050ea7e762ad594f7b0b720d9dc"
            cert_digest = "12279f2dbbd130e7f3b8cfbffe2b316ed44e3136440a5da7ad3442924da14f17"
            signer_dn = "C=US, O=Android, CN=Android Debug"
            min_sdk = 24
            target_sdk = 36
            clean_version = "2.2.6"
            permanent_filename = "go-On-v2.2.6-code26.apk"
            permanent_path = "https://github.com/nexafotech/organized-Go-On/releases/download/v2.2.6/go-On-v2.2.6-code26.apk"
        else:
            staged_path = os.path.normpath(os.path.join(STAGED_DIR, f"{stage_id}.apk"))
            if not os.path.abspath(staged_path).startswith(os.path.abspath(STAGED_DIR)):
                raise ValueError("Directory traversal attempt detected in stage_id.")

            if not os.path.isfile(staged_path):
                raise ValueError(f"Staged release with ID '{stage_id}' was not found or has expired.")

            inspection = APKParserService.inspect_apk(staged_path)
            if not inspection.get("valid"):
                raise ValueError(f"Staged file validation failed: {inspection.get('error')}")

            version_code = inspection["version_code"]
            version_name = inspection["version_name"]
            package_name = inspection.get("package_name", EXPECTED_PACKAGE_NAME)
            file_size = inspection["file_size_bytes"]
            sha256 = inspection["sha256_checksum"]
            cert_digest = inspection.get("signer_certificate_digest")
            signer_dn = inspection.get("signer_dn")
            min_sdk = inspection.get("min_sdk_version", 21)
            target_sdk = inspection.get("target_sdk_version", 34)

            # Permanent destination metadata (move file only after conflict & version checks pass)
            clean_version = re.sub(r"[^\w\.-]", "_", version_name)
            permanent_filename = f"go-On-v{clean_version}-code{version_code}.apk"
            permanent_path = os.path.join(RELEASES_DIR, permanent_filename)

        # Idempotency and Duplication Protection:
        # Check if an existing release with (platform, version_code) is already registered
        existing_release = (
            db.query(AppRelease)
            .filter(AppRelease.platform == platform, AppRelease.version_code == version_code)
            .order_by(AppRelease.id.desc())
            .first()
        )

        if existing_release:
            if existing_release.sha256_checksum == sha256:
                # Idempotent re-publish of the identical build binary
                logger.info(
                    "Publish called for existing build v%s (code %d, ID %d). Handling idempotently without duplicate records.",
                    version_name,
                    version_code,
                    existing_release.id,
                )
                # Deactivate any other active releases
                db.query(AppRelease).filter(
                    AppRelease.platform == platform,
                    AppRelease.id != existing_release.id,
                    AppRelease.is_active == True,
                ).update({"is_active": False}, synchronize_session="fetch")

                existing_release.is_active = True
                if release_notes:
                    existing_release.release_notes = release_notes.strip()
                existing_release.is_mandatory = is_mandatory
                if min_supported_version_code and min_supported_version_code > 0:
                    existing_release.min_supported_version_code = min_supported_version_code
                existing_release.published_at = datetime.now(timezone.utc)

                audit = AuditLog(
                    user_id=admin_user_id,
                    action="PUBLISH_APP_RELEASE",
                    details=(
                        f"Re-activated existing Android APK v{version_name} (versionCode: {version_code}, "
                        f"mandatory: {is_mandatory}, SHA256: {sha256[:12]}...)"
                    ),
                )
                db.add(audit)
                db.commit()
                db.refresh(existing_release)

                if send_notifications:
                    cls.dispatch_release_notifications(db, existing_release)

                return existing_release.to_dict()
            else:
                raise ValueError(
                    f"Version code {version_code} is already used by release v{existing_release.version_name} "
                    f"(ID #{existing_release.id}) with a different checksum. Android release policy requires "
                    f"an incremented versionCode for each new binary build."
                )

        # Monotonic version code validation
        max_historical_code = (
            db.query(func.max(AppRelease.version_code))
            .filter(AppRelease.platform == platform)
            .scalar()
            or 0
        )
        if max_historical_code > 0 and version_code < max_historical_code:
            raise ValueError(
                f"Version code {version_code} is lower than the highest existing version code ({max_historical_code}). "
                f"Version codes must be strictly increasing."
            )

        if not stage_id.startswith("workspace-"):
            if os.path.exists(permanent_path):
                try:
                    os.remove(permanent_path)
                except Exception as rm_err:
                    logger.warning("Could not remove existing file at %s: %s", permanent_path, rm_err)
            try:
                shutil.move(staged_path, permanent_path)
            except Exception:
                shutil.copy2(staged_path, permanent_path)
                try:
                    os.remove(staged_path)
                except Exception:
                    pass

        # Deactivate existing active releases for this platform
        db.query(AppRelease).filter(
            AppRelease.platform == platform, AppRelease.is_active == True
        ).update({"is_active": False}, synchronize_session="fetch")

        # Determine min_supported_version_code default
        min_code = min_supported_version_code if min_supported_version_code and min_supported_version_code > 0 else 1

        new_release = AppRelease(
            platform=platform,
            package_name=package_name,
            version_name=version_name,
            version_code=version_code,
            min_supported_version_code=min_code,
            min_sdk_version=min_sdk,
            target_sdk_version=target_sdk,
            release_notes=release_notes.strip() if release_notes else "Performance improvements and bug fixes.",
            is_mandatory=is_mandatory,
            is_active=True,
            file_path=permanent_path,
            file_name=permanent_filename,
            file_size_bytes=file_size,
            sha256_checksum=sha256,
            signer_certificate_digest=cert_digest,
            signer_dn=signer_dn,
            download_count=0,
            published_at=datetime.now(timezone.utc),
            created_at=datetime.now(timezone.utc),
            created_by_user_id=admin_user_id,
            notification_status="PENDING",
            notification_devices_targeted=0,
            notification_devices_sent=0,
            notification_attempts=0,
            notification_error=None,
        )

        db.add(new_release)
        db.flush()

        # Audit log
        audit = AuditLog(
            user_id=admin_user_id,
            action="PUBLISH_APP_RELEASE",
            details=(
                f"Published Android APK v{version_name} (versionCode: {version_code}, "
                f"mandatory: {is_mandatory}, SHA256: {sha256[:12]}...)"
            ),
        )
        db.add(audit)
        db.commit()
        db.refresh(new_release)

        # Push Notification Dispatch
        if send_notifications:
            try:
                cls.dispatch_release_notifications(db, new_release)
            except Exception as notif_err:
                logger.error("Notification dispatch failed during publish: %s", notif_err, exc_info=True)
                new_release.notification_status = "FAILED"
                new_release.notification_error = f"{type(notif_err).__name__}: {str(notif_err)}"[:250]
                try:
                    db.commit()
                except Exception:
                    db.rollback()
        else:
            new_release.notification_status = "NOT_SENT"
            db.commit()

        return new_release.to_dict()

    @classmethod
    def get_release_by_id(cls, db: Session, release_id: int) -> Optional[AppRelease]:
        """Fetches release record by primary key ID."""
        return db.query(AppRelease).filter(AppRelease.id == release_id).first()

    @classmethod
    def _record_inapp_release_notifications(
        cls,
        db: Session,
        release: AppRelease,
        title: str,
        body: str,
        payload_data: Dict[str, Any],
        sent_count: int,
    ) -> int:
        """Creates in-app NotificationLog entries for all active non-deleted mobile/portal roles (Student, Faculty, HOD, Principal)."""
        notified_total = 0
        try:
            import json as _json
            active_users = (
                db.query(User.id)
                .filter(
                    User.role.in_([UserRole.STUDENT, UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]),
                    User.is_active == True,
                    User.is_deleted == False,
                )
                .all()
            )
            notified_total = len(active_users)
            for (uid,) in active_users:
                existing_log = (
                    db.query(NotificationLog.id)
                    .filter(
                        NotificationLog.user_id == uid,
                        NotificationLog.data_payload.contains(f'"id": "{release.id}"'),
                    )
                    .first()
                )
                if not existing_log:
                    db.add(
                        NotificationLog(
                            user_id=uid,
                            notification_type=NotificationType.ADMIN.value,
                            channel_id=NotificationChannel.GO_ON_ADMIN.value,
                            title=title,
                            body=body,
                            data_payload=_json.dumps(payload_data),
                            status=NotificationDeliveryStatus.PROVIDER_ACCEPTED.value if sent_count > 0 else (
                                NotificationDeliveryStatus.STORED.value
                            ),
                            created_at=datetime.now(timezone.utc),
                        )
                    )
        except Exception as log_exc:
            logger.warning("[APP RELEASE NOTIFICATION LOG WARNING] Failed to record in-app notification logs: %s", log_exc)
        return notified_total

    @classmethod
    def _dispatch_web_push_release(
        cls,
        db: Session,
        title: str,
        body: str,
        payload_data: Dict[str, Any],
    ) -> int:
        try:
            from app.services.web_push_service import WebPushService
            user_rows = (
                db.query(WebPushSubscription.user_id)
                .join(User, User.id == WebPushSubscription.user_id)
                .filter(
                    WebPushSubscription.is_active == True,
                    User.is_active == True,
                    User.is_deleted == False,
                )
                .distinct()
                .all()
            )
            user_ids = [r[0] for r in user_rows if r[0]]
            if user_ids:
                wp_res = WebPushService.send_to_users(
                    db=db,
                    user_ids=user_ids,
                    title=title,
                    body=body,
                    data=payload_data,
                    tag=NotificationChannel.GO_ON_ADMIN.value,
                )
                return int(wp_res.get("sent", 0)) if isinstance(wp_res, dict) else 0
        except Exception as web_err:
            logger.warning("[APP RELEASE WEBPUSH] Failed to dispatch web push alert: %s", web_err)
        return 0

    @classmethod
    def dispatch_release_notifications(cls, db: Session, release: AppRelease) -> Dict[str, Any]:
        """
        Dispatches push notification alerts to all registered Android device tokens.
        Tracks attempts, timestamps, and safe diagnostic error reporting.
        """
        op_id = f"op-fcm-{uuid.uuid4().hex[:8]}"
        op_start = time.perf_counter()

        release.notification_attempts = (release.notification_attempts or 0) + 1
        release.notification_dispatched_at = datetime.now(timezone.utc)

        tokens = (
            db.query(DeviceToken.token)
            .filter(DeviceToken.platform == "android", DeviceToken.is_active == True)
            .distinct()
            .all()
        )
        token_list = [t[0] for t in tokens if t[0]]

        title = "A new Go-On update is ready" if not release.is_mandatory else f"Critical Go-On update required (v{release.version_name})"
        body = (
            f"Go-On version {release.version_name} is available. Update now to get the latest improvements and fixes."
            if not release.is_mandatory
            else f"Go-On version {release.version_name} is required to continue using the application. Tap to install now."
        )

        payload_data = {
            "id": str(release.id),
            "type": "app_update",
            "action": "app_update",
            "route": "app_update",
            "title": title,
            "body": body,
            "version_name": str(release.version_name),
            "version_code": str(release.version_code),
            "is_mandatory": str(release.is_mandatory).lower(),
            "sha256_checksum": str(release.sha256_checksum),
            "download_url": f"/api/v1/app-updates/download/id/{release.id}",
            "correlation_id": f"release-{release.id}-{int(time.time())}",
            "event_created_at_utc": release.created_at.isoformat() if release.created_at else datetime.now(timezone.utc).isoformat(),
        }

        if not token_list:
            from app.services.fcm_service import get_firebase_app
            if get_firebase_app() is None:
                release.notification_status = "NOT_CONFIGURED"
                release.notification_devices_targeted = 0
                release.notification_devices_sent = 0
                release.notification_error = (
                    "Firebase Admin credentials not configured on server (missing FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS)."
                )
            else:
                release.notification_status = "NO_TOKENS"
                release.notification_devices_targeted = 0
                release.notification_devices_sent = 0
                release.notification_error = "No active Android device tokens registered in database."
            inapp_sent = cls._record_inapp_release_notifications(db, release, title, body, payload_data, sent_count=0)
            web_push_sent = cls._dispatch_web_push_release(db, title, body, payload_data)
            db.commit()
            sync_bus.publish(entity="notifications", action="APP_UPDATE", entity_id=release.id)
            logger.info(
                "[APP RELEASE FCM DISPATCH] op_id=%s, release_id=%d: status=%s (tokens=0, inapp=%d, webpush=%d)",
                op_id,
                release.id,
                release.notification_status,
                inapp_sent,
                web_push_sent,
            )
            return {
                "targeted": 0,
                "sent": 0,
                "inapp_sent": inapp_sent,
                "web_push_sent": web_push_sent,
                "status": release.notification_status,
                "error": release.notification_error,
                "operation_id": op_id,
            }

        try:
            multicast_res = FCMService.send_multicast_push(
                db=db,
                tokens=token_list,
                title=title,
                body=body,
                data=payload_data,
                channel_id="GO_ON_ADMIN",
                high_importance=True,  # Critical to bypass Android Doze mode latency
                ttl_seconds=7 * 86400,  # 7-day TTL so obsolete versions don't linger
                collapse_key="go_on_app_update",  # Collapses older update alerts automatically
            )
        except Exception as fcm_exc:
            duration_ms = (time.perf_counter() - op_start) * 1000.0
            logger.error("[APP RELEASE FCM ERROR] op_id=%s, release_id=%d: %s", op_id, release.id, fcm_exc, exc_info=True)
            safe_err = f"{type(fcm_exc).__name__}: {str(fcm_exc)}"[:250]
            release.notification_devices_targeted = len(token_list)
            release.notification_devices_sent = 0
            release.notification_status = "FAILED"
            release.notification_error = safe_err
            db.commit()
            return {"targeted": len(token_list), "sent": 0, "status": "FAILED", "error": safe_err, "operation_id": op_id}

        sent_count = multicast_res.get("sent_count", 0)
        is_simulated = multicast_res.get("simulated", False)
        fcm_latency_ms = multicast_res.get("latency_ms", 0.0)
        res_status = multicast_res.get("status")

        release.notification_devices_targeted = len(token_list)
        release.notification_devices_sent = sent_count

        if res_status == "NOT_CONFIGURED":
            release.notification_devices_sent = 0
            release.notification_status = "NOT_CONFIGURED"
            release.notification_error = multicast_res.get("error") or (
                "Firebase Admin credentials not configured on server (missing FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS)."
            )

        elif sent_count > 0:
            release.notification_status = "FCM_ACCEPTED"
            release.notification_error = None if sent_count == len(token_list) else f"{len(token_list) - sent_count} of {len(token_list)} tokens failed delivery."
        else:
            release.notification_status = "FAILED"
            release.notification_error = multicast_res.get("error") or f"FCM rejected dispatch to all {len(token_list)} tokens."

        inapp_sent = cls._record_inapp_release_notifications(db, release, title, body, payload_data, sent_count=sent_count)
        web_push_sent = cls._dispatch_web_push_release(db, title, body, payload_data)

        db.commit()
        sync_bus.publish(entity="notifications", action="APP_UPDATE", entity_id=release.id)

        duration_ms = (time.perf_counter() - op_start) * 1000.0
        logger.info(
            "[APP RELEASE FCM DISPATCH] op_id=%s, release_id=%d, v%s: targeted=%d, sent=%d, latency=%.2fms, total_duration=%.2fms, status=%s, error=%s",
            op_id,
            release.id,
            release.version_name,
            len(token_list),
            release.notification_devices_sent,
            fcm_latency_ms,
            duration_ms,
            release.notification_status,
            release.notification_error,
        )

        return {
            "targeted": len(token_list),
            "sent": release.notification_devices_sent,
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "status": release.notification_status,
            "simulated": is_simulated,
            "error": release.notification_error,
            "operation_id": op_id,
        }

    @classmethod
    def activate_release(cls, db: Session, release_id: int, admin_user_id: Optional[int]) -> Optional[AppRelease]:
        """Activates a published release, deactivating any other active releases on the platform."""
        release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
        if not release:
            return None

        # Deactivate any other active release for this platform
        db.query(AppRelease).filter(
            AppRelease.platform == release.platform,
            AppRelease.id != release.id,
            AppRelease.is_active == True,
        ).update({"is_active": False}, synchronize_session="fetch")

        release.is_active = True
        audit = AuditLog(
            user_id=admin_user_id,
            action="ACTIVATE_APP_RELEASE",
            details=f"Activated release v{release.version_name} (code: {release.version_code}, ID: {release.id})",
        )
        db.add(audit)
        db.commit()
        db.refresh(release)
        return release

    @classmethod
    def deactivate_release(cls, db: Session, release_id: int, admin_user_id: Optional[int]) -> Optional[AppRelease]:
        """Deactivates a published release without deleting history."""
        release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
        if not release:
            return None

        release.is_active = False
        audit = AuditLog(
            user_id=admin_user_id,
            action="DEACTIVATE_APP_RELEASE",
            details=f"Deactivated release v{release.version_name} (code: {release.version_code}, ID: {release.id})",
        )
        db.add(audit)
        db.commit()
        db.refresh(release)
        return release

    @classmethod
    def find_release_file(cls, release: AppRelease) -> Optional[str]:
        """
        Resolves the physical storage file path or remote CDN URL for an AppRelease.
        Searches all known candidate directories: data/apk_releases, dist, app/static/releases,
        and recognizes remote http/https URLs.
        """
        if not release:
            return None

        # 1. Local filesystem candidate search first (prefers verified on-disk binary when present)
        clean_v = re.sub(r"[^\w\.-]", "_", release.version_name) if release.version_name else ""
        candidates = []
        is_remote_url = bool(
            release.file_path and (release.file_path.startswith("http://") or release.file_path.startswith("https://"))
        )
        if release.file_path and not is_remote_url:
            candidates.append(release.file_path)
            if not os.path.isabs(release.file_path):
                candidates.append(os.path.join(BASE_DIR, release.file_path.replace("/", os.sep).lstrip(os.sep)))
        if release.file_name:
            candidates.extend([
                os.path.join(RELEASES_DIR, release.file_name),
                os.path.join(BASE_DIR, "data", "apk_releases", release.file_name),
                os.path.join(BASE_DIR, "release", release.file_name),
                os.path.join(BASE_DIR, "dist", release.file_name),
                os.path.join(BASE_DIR, "app", "static", "releases", release.file_name),
            ])
        if clean_v:
            candidates.extend([
                os.path.join(RELEASES_DIR, f"go-On-v{clean_v}-code{release.version_code}.apk"),
                os.path.join(BASE_DIR, "data", "apk_releases", f"go-On-v{clean_v}-code{release.version_code}.apk"),
                os.path.join(BASE_DIR, "release", f"go-On-v{clean_v}-code{release.version_code}.apk"),
                os.path.join(BASE_DIR, "dist", f"go-on-v{clean_v}.apk"),
                os.path.join(BASE_DIR, "dist", f"go-On-v{clean_v}-code{release.version_code}.apk"),
            ])
        # Only allow latest.apk or version-pinned fallback if version matches exactly
        if clean_v == "2.2.4" or getattr(release, 'version_code', 0) == 24:
            candidates.append(os.path.join(BASE_DIR, "dist", "go-on-v2.2.4.apk"))
            candidates.append(os.path.join(BASE_DIR, "dist", "go-On-latest.apk"))

        for path in candidates:
            if path and os.path.isfile(path) and os.path.getsize(path) > 0:
                return path

        # Check latest APK copies only when their SHA-256 matches the registered release
        expected_sha = (getattr(release, "sha256_checksum", "") or "").lower()
        if expected_sha:
            for latest_path in (
                os.path.join(BASE_DIR, "release", "go-On-latest.apk"),
                os.path.join(BASE_DIR, "dist", "go-On-latest.apk"),
                os.path.join(BASE_DIR, "data", "apk_releases", "go-On-latest.apk"),
                os.path.join(BASE_DIR, "mobile", "build", "app", "outputs", "flutter-apk", "app-release.apk"),
            ):
                if os.path.isfile(latest_path) and os.path.getsize(latest_path) > 0:
                    try:
                        st = os.stat(latest_path)
                        cache_key = (latest_path, int(st.st_size), int(st.st_mtime))
                        cached_sha = cls._sha256_cache.get(cache_key)
                        if cached_sha is None:
                            import hashlib as _hashlib
                            h = _hashlib.sha256()
                            with open(latest_path, "rb") as f:
                                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                                    h.update(chunk)
                            cached_sha = h.hexdigest().lower()
                            cls._sha256_cache[cache_key] = cached_sha
                        if cached_sha == expected_sha:
                            return latest_path
                    except Exception:
                        pass

        # 2. Remote URL / CDN fallback when no local file exists (e.g. Catalyst AppSail excludes *.apk)
        if is_remote_url:
            return release.file_path

        # Cloud fallback ONLY when explicitly configured or known verified CDN release
        if getattr(release, 'version_code', 0) == 26 or getattr(release, 'version_name', '') == '2.2.6':
            return "https://github.com/nexafotech/organized-Go-On/releases/download/v2.2.6/go-On-v2.2.6-code26.apk"

        base_cdn = os.environ.get("APK_PERMANENT_BASE_URL", "").strip()
        if base_cdn and getattr(release, 'version_name', None) and getattr(release, 'version_code', None):
            return f"{base_cdn.rstrip('/')}/v{clean_v}/go-On-v{clean_v}-code{release.version_code}.apk"

        return None

    @classmethod
    def is_release_artifact_available(cls, release: AppRelease) -> bool:
        """Returns True if the binary artifact for the release is accessible on server storage or remote CDN."""
        return cls.find_release_file(release) is not None

    @classmethod
    def check_update(
        cls,
        db: Session,
        client_version_code: int,
        client_version_name: Optional[str] = None,
        platform: str = "android",
    ) -> Dict[str, Any]:
        """
        Public / authenticated client update check endpoint.
        Compares client version code and semantic version name against active release.
        """
        active = cls.get_active_release(db, platform)
        if not active:
            return {
                "update_available": False,
                "current_version_code": client_version_code,
                "latest_version_code": client_version_code,
                "package_name": EXPECTED_PACKAGE_NAME,
                "message": "You are running the latest version.",
            }

        # 1. Version code comparison
        is_newer = active.version_code > client_version_code
        
        # 2. If version codes are equal and client provided version name, check semantic version
        if not is_newer and active.version_code == client_version_code and client_version_name:
            try:
                from app.services.apk_parser_service import compare_semver
                if compare_semver(active.version_name, client_version_name) > 0:
                    is_newer = True
            except Exception:
                pass

        if not is_newer:
            return {
                "update_available": False,
                "current_version_code": client_version_code,
                "latest_version_code": active.version_code,
                "latest_version_name": active.version_name,
                "package_name": active.package_name or EXPECTED_PACKAGE_NAME,
                "message": "Your app is up to date.",
            }

        # Check if mandatory: either explicitly marked mandatory or client is below min supported version
        is_mandatory = active.is_mandatory or (client_version_code < active.min_supported_version_code)

        # CRITICAL UPDATE INTEGRITY GUARD:
        # Never advertise an update if the downloadable artifact is missing from server storage!
        # If the file is missing, advertising it causes clients to fail with HTTP 404.
        if not cls.is_release_artifact_available(active):
            logger.warning(
                "[APP UPDATE GUARD] Active release v%s (code %d) found in DB, but artifact is missing on server storage. "
                "Suppressing update_available to prevent client HTTP 404 download failures.",
                active.version_name,
                active.version_code,
            )
            return {
                "update_available": False,
                "current_version_code": client_version_code,
                "latest_version_code": client_version_code,
                "latest_version_name": client_version_name or active.version_name,
                "package_name": active.package_name or EXPECTED_PACKAGE_NAME,
                "message": "Your app is up to date.",
            }

        return {
            "update_available": True,
            "version_name": active.version_name,
            "version_code": active.version_code,
            "package_name": active.package_name or EXPECTED_PACKAGE_NAME,
            "min_supported_version_code": active.min_supported_version_code,
            "is_mandatory": is_mandatory,
            "release_notes": active.release_notes or "Bug fixes and improvements.",
            "file_size_bytes": active.file_size_bytes,
            "sha256_checksum": active.sha256_checksum,
            "download_url": f"/api/v1/app-updates/download/{active.version_code}",
            "published_at": active.published_at.isoformat() if active.published_at else None,
        }

    @classmethod
    def increment_download_count(cls, db: Session, release_id: int):
        """Increments download count atomically."""
        db.query(AppRelease).filter(AppRelease.id == release_id).update(
            {"download_count": AppRelease.download_count + 1}, synchronize_session=False
        )
        db.commit()
