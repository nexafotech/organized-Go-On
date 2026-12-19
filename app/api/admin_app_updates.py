import os
import shutil
import tempfile
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import require_admin
from app.models.user import User
from app.models.app_release import AppRelease
from app.models.notification import DeviceToken
from app.models.audit import AuditLog
from app.services.app_update_service import AppUpdateService, RELEASES_DIR, STAGED_DIR
from app.services.apk_parser_service import EXPECTED_PACKAGE_NAME
from app.services.sync_bus import sync_bus

router = APIRouter(prefix="/admin/app-updates", tags=["Admin App Updates"], dependencies=[Depends(require_admin)])


class PublishReleaseRequest(BaseModel):
    stage_id: str = Field(..., description="Staging ID returned from the APK upload endpoint")
    release_notes: str = Field(..., description="Markdown or text release notes for users")
    is_mandatory: bool = Field(False, description="Whether this update is mandatory")
    min_supported_version_code: Optional[int] = Field(None, description="Minimum supported version code")
    send_notifications: bool = Field(True, description="Whether to trigger push notifications to Android devices")
    platform: str = Field("android", description="Platform target")


class RegisterRemoteReleaseRequest(BaseModel):
    download_url: str = Field(..., description="Direct HTTPS download URL of the hosted APK")
    version_name: str = Field(..., description="Semantic version string, e.g. 2.2.16")
    version_code: int = Field(..., ge=1, description="Android versionCode integer")
    sha256_checksum: str = Field(..., min_length=64, max_length=64, description="SHA-256 hex digest of the APK")
    file_size_bytes: int = Field(..., ge=1, description="Exact byte size of the APK")
    release_notes: str = Field(..., description="Release notes for users")
    file_name: Optional[str] = Field(None, description="Display APK file name")
    is_mandatory: bool = Field(False, description="Whether this update is mandatory")
    min_supported_version_code: Optional[int] = Field(None, description="Minimum supported version code")
    min_sdk_version: int = Field(24, description="Android minSdkVersion")
    target_sdk_version: int = Field(36, description="Android targetSdkVersion")
    send_notifications: bool = Field(True, description="Whether to trigger push notifications to devices")
    platform: str = Field("android", description="Platform target")


@router.get("", response_model=dict)
def get_releases_overview(
    response: Response,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Returns active release, release history, and registered Android device count."""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    active = AppUpdateService.get_active_release(db, platform="android")
    releases = AppUpdateService.list_releases(db, platform="android")

    device_count = (
        db.query(DeviceToken)
        .filter(DeviceToken.platform == "android", DeviceToken.is_active == True)
        .count()
    )

    active_dict = None
    if active:
        active_dict = active.to_dict()
        active_dict["download_available"] = AppUpdateService.is_release_artifact_available(active)

    releases_list = []
    for r in releases:
        item = r.to_dict()
        item["download_available"] = AppUpdateService.is_release_artifact_available(r)
        releases_list.append(item)

    return {
        "success": True,
        "active_release": active_dict,
        "releases": releases_list,
        "device_stats": {
            "registered_android_devices": device_count,
            "total_registered_devices": device_count,
        },
    }


@router.post("/upload")
async def upload_apk(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Uploads an Android APK (up to 150MB), stages it in storage,
    runs automated metadata extraction and security pre-flight checks.
    """
    if not file.filename.lower().endswith(".apk"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only .apk files are supported.",
        )

    # Stream file to a temporary file
    temp_fd, temp_path = tempfile.mkstemp(suffix=".apk")
    try:
        with os.fdopen(temp_fd, "wb") as f_out:
            shutil.copyfileobj(file.file, f_out)

        # Stage and inspect
        stage_result = AppUpdateService.stage_apk_file(temp_path, file.filename)
        if not stage_result.get("valid"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"APK inspection failed: {stage_result.get('error')}",
            )

        inspection = stage_result["inspection"]
        evaluation = AppUpdateService.evaluate_apk_against_active(db, inspection, platform="android")

        return {
            "success": True,
            "stage_id": stage_result["stage_id"],
            "file_name": file.filename,
            "inspection": inspection,
            "evaluation": evaluation,
        }
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


@router.post("/stage-local")
@router.post("/stage-local-dist")
def stage_local_dist_apk(
    source_url: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Convenience endpoint for staging the latest workspace APK located in release/, dist/,
    data/apk_releases/, build outputs, or downloading from a supplied remote source_url.
    """
    workspace_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidate_paths = [
        os.path.join(workspace_root, "dist", "go-On-latest.apk"),
        os.path.join(workspace_root, "release", "go-On-latest.apk"),
        os.path.join(RELEASES_DIR, "go-On-latest.apk"),
        os.path.join(workspace_root, "mobile", "build", "app", "outputs", "flutter-apk", "app-release.apk"),
        "/catalyst/dist/go-On-latest.apk",
        "/catalyst/release/go-On-latest.apk",
    ]
    # Also scan data/apk_releases and RELEASES_DIR sorted by newest modification time
    for search_dir in (RELEASES_DIR, os.path.join(workspace_root, "data", "apk_releases")):
        if os.path.isdir(search_dir):
            apks = [
                os.path.join(search_dir, f)
                for f in os.listdir(search_dir)
                if f.lower().endswith(".apk") and os.path.isfile(os.path.join(search_dir, f))
            ]
            apks.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            candidate_paths.extend(apks)

    dist_apk_path = None
    temp_download_path = None
    if source_url:
        from urllib.parse import urlparse
        parsed_src = urlparse(source_url)
        if parsed_src.scheme != "https" or not parsed_src.netloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="source_url must be a valid https:// URL.",
            )
        import urllib.request
        temp_fd, temp_download_path = tempfile.mkstemp(suffix=".apk")
        os.close(temp_fd)
        try:
            with urllib.request.urlopen(source_url, timeout=60) as resp, open(temp_download_path, "wb") as out_f:
                out_f.write(resp.read())
            dist_apk_path = temp_download_path
        except Exception as exc:
            if os.path.exists(temp_download_path):
                os.remove(temp_download_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to fetch APK from source_url: {exc}",
            )
    else:
        for p in candidate_paths:
            if p and os.path.isfile(p) and os.path.getsize(p) > 0:
                dist_apk_path = p
                break

    if not dist_apk_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No workspace APK build found on server. Upload the APK or register a hosted release URL.",
        )

    try:
        stage_result = AppUpdateService.stage_apk_file(dist_apk_path, os.path.basename(dist_apk_path))
        if not stage_result.get("valid"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"APK inspection failed: {stage_result.get('error')}",
            )
        inspection = stage_result["inspection"]
        stage_id = stage_result["stage_id"]
    finally:
        if temp_download_path and os.path.exists(temp_download_path):
            try:
                os.remove(temp_download_path)
            except Exception:
                pass

    evaluation = AppUpdateService.evaluate_apk_against_active(db, inspection, platform="android")

    return {
        "success": True,
        "stage_id": stage_id,
        "file_name": os.path.basename(dist_apk_path),
        "inspection": inspection,
        "evaluation": evaluation,
    }


@router.post("/register-remote")
def register_remote_release(
    request: RegisterRemoteReleaseRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Registers and activates a CDN/cloud-hosted APK release without direct large gateway upload."""
    from datetime import datetime, timezone
    from sqlalchemy import func as sa_func

    clean_url = request.download_url.strip()
    if not (clean_url.startswith("https://") or clean_url.startswith("http://")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="download_url must be http:// or https://")

    existing = (
        db.query(AppRelease)
        .filter(AppRelease.platform == request.platform, AppRelease.version_code == request.version_code)
        .order_by(AppRelease.id.desc())
        .first()
    )
    if existing and existing.sha256_checksum.lower() != request.sha256_checksum.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Version code {request.version_code} already exists with a different checksum.",
        )

    max_code = db.query(sa_func.max(AppRelease.version_code)).filter(AppRelease.platform == request.platform).scalar() or 0
    if not existing and max_code > 0 and request.version_code < max_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Version code {request.version_code} must be >= {max_code}.",
        )

    db.query(AppRelease).filter(AppRelease.platform == request.platform, AppRelease.is_active == True).update(
        {"is_active": False}, synchronize_session="fetch"
    )
    now_utc = datetime.now(timezone.utc)
    if existing:
        target = existing
        target.is_active = True
        target.file_path = clean_url
        target.file_name = request.file_name or target.file_name
        target.file_size_bytes = request.file_size_bytes
        target.release_notes = request.release_notes.strip()
        target.is_mandatory = request.is_mandatory
        target.min_supported_version_code = request.min_supported_version_code or target.min_supported_version_code or 1
        target.published_at = now_utc
    else:
        target = AppRelease(
            platform=request.platform,
            package_name=EXPECTED_PACKAGE_NAME,
            version_name=request.version_name.strip(),
            version_code=request.version_code,
            min_supported_version_code=request.min_supported_version_code or 1,
            min_sdk_version=request.min_sdk_version,
            target_sdk_version=request.target_sdk_version,
            release_notes=request.release_notes.strip(),
            is_mandatory=request.is_mandatory,
            is_active=True,
            file_path=clean_url,
            file_name=request.file_name or f"go-On-v{request.version_name.strip()}-code{request.version_code}.apk",
            file_size_bytes=request.file_size_bytes,
            sha256_checksum=request.sha256_checksum.lower(),
            download_count=0,
            published_at=now_utc,
            created_at=now_utc,
            created_by_user_id=admin.id,
            notification_status="PENDING",
            notification_devices_targeted=0,
            notification_devices_sent=0,
            notification_attempts=0,
        )
        db.add(target)

    db.flush()
    db.add(
        AuditLog(
            user_id=admin.id,
            action="PUBLISH_APP_RELEASE",
            details=f"Registered remote APK v{target.version_name} (code: {target.version_code}) at {clean_url}",
        )
    )
    db.commit()
    db.refresh(target)

    if request.send_notifications:
        AppUpdateService.dispatch_release_notifications(db, target)
        db.refresh(target)

    sync_bus.publish(entity="app_updates", action="PUBLISH", entity_id=target.id)
    if request.send_notifications:
        sync_bus.publish(entity="notifications", action="APP_UPDATE", entity_id=target.id)

    return {
        "success": True,
        "message": f"Release v{target.version_name} published successfully.",
        "release": target.to_dict(),
    }


@router.post("/publish")
def publish_update(
    request: PublishReleaseRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Finalizes and publishes a staged APK release, updating active status
    and triggering notifications.
    """
    try:
        release_dict = AppUpdateService.publish_release(
            db=db,
            stage_id=request.stage_id,
            release_notes=request.release_notes,
            is_mandatory=request.is_mandatory,
            min_supported_version_code=request.min_supported_version_code,
            send_notifications=request.send_notifications,
            admin_user_id=admin.id,
            platform=request.platform,
        )
        sync_bus.publish(entity="app_updates", action="PUBLISH", entity_id=release_dict.get("id"))
        if request.send_notifications:
            sync_bus.publish(entity="notifications", action="APP_UPDATE", entity_id=release_dict.get("id"))
        return {
            "success": True,
            "message": f"Release v{release_dict['version_name']} successfully published!",
            "release": release_dict,
        }
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to publish release: {exc}")


@router.post("/{release_id}/activate")
def activate_release(
    release_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Activates a release making it the active production version for client devices."""
    release = AppUpdateService.activate_release(db, release_id, admin.id)
    if not release:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found.")
    sync_bus.publish(entity="app_updates", action="ACTIVATE", entity_id=release.id)
    return {
        "success": True,
        "message": f"Release v{release.version_name} activated successfully.",
        "release": release.to_dict(),
    }


@router.post("/{release_id}/deactivate")
def deactivate_release(
    release_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Deactivates a release so client devices will no longer be offered it."""
    release = AppUpdateService.deactivate_release(db, release_id, admin.id)
    if not release:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found.")
    sync_bus.publish(entity="app_updates", action="DEACTIVATE", entity_id=release.id)
    return {
        "success": True,
        "message": f"Release v{release.version_name} deactivated successfully.",
        "release": release.to_dict(),
    }


@router.post("/{release_id}/retry-notifications")
def retry_notifications(
    release_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Re-dispatches FCM push notifications for a release without re-publishing APK."""
    release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
    if not release:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found.")

    res = AppUpdateService.dispatch_release_notifications(db, release)

    # Record auditable retry event
    audit = AuditLog(
        user_id=admin.id,
        action="RETRY_RELEASE_NOTIFICATIONS",
        details=(
            f"Retried FCM notifications for release v{release.version_name} (code: {release.version_code}, ID: {release.id}). "
            f"Result: {res.get('status')} ({res.get('sent', 0)} of {res.get('targeted', 0)} accepted)."
        ),
    )
    db.add(audit)
    db.commit()
    db.refresh(release)

    notif_status = res.get("status")
    inapp_sent = res.get("inapp_sent", 0)
    web_push_sent = res.get("web_push_sent", 0)
    if notif_status == "NOT_CONFIGURED":
        return {
            "success": True,
            "status": "NOT_CONFIGURED",
            "is_configured": False,
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "message": "Firebase Admin SDK is not configured on this server. Missing FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS.",
            "result": res,
            "notification": res,
            "release": release.to_dict(),
        }
    elif notif_status == "FAILED":
        return {
            "success": True,
            "status": "FAILED",
            "is_failed": True,
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "message": f"Notification dispatch failed: {res.get('error', 'FCM rejected delivery.')} (In-app notified: {inapp_sent} users)",
            "result": res,
            "notification": res,
            "release": release.to_dict(),
        }
    elif notif_status == "NO_TOKENS":
        return {
            "success": True,
            "status": "NO_TOKENS",
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "message": f"Update notification sent to {inapp_sent} active user(s) ({web_push_sent} Web Push). No Android FCM device tokens registered.",
            "result": res,
            "notification": res,
            "release": release.to_dict(),
        }
    elif notif_status in ("PARTIAL", "PARTIALLY_SENT"):
        return {
            "success": True,
            "status": "PARTIALLY_SENT",
            "is_partial": True,
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "message": f"Dispatched to {inapp_sent} user(s) in-app ({web_push_sent} Web Push) and {res.get('sent', 0)}/{res.get('targeted', 0)} Android FCM devices.",
            "result": res,
            "notification": res,
            "release": release.to_dict(),
        }
    else:
        return {
            "success": True,
            "status": notif_status or "SENT",
            "inapp_sent": inapp_sent,
            "web_push_sent": web_push_sent,
            "message": f"Update notification pushed to {inapp_sent} active user(s), {web_push_sent} Web Push, and {res.get('sent', 0)} Android device(s).",
            "result": res,
            "notification": res,
            "release": release.to_dict(),
        }


@router.delete("/{release_id}")
def delete_release(
    release_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Permanently deletes an inactive or archived release record."""
    release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
    if not release:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found.")

    if release.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete an active production release. Please deactivate it or activate another release first.",
        )

    file_path = release.file_path
    if file_path and os.path.exists(file_path):
        other_using = (
            db.query(AppRelease)
            .filter(AppRelease.id != release.id, AppRelease.file_path == file_path)
            .first()
        )
        if not other_using:
            try:
                os.remove(file_path)
            except Exception:
                pass

    audit = AuditLog(
        user_id=admin.id,
        action="DELETE_APP_RELEASE",
        details=f"Deleted APK release v{release.version_name} (code: {release.version_code}, ID: {release.id})",
    )
    db.add(audit)
    db.delete(release)
    db.commit()

    return {
        "success": True,
        "message": f"Release v{release.version_name} deleted successfully.",
    }


@router.get("/{release_id}/download")
def download_release_admin(
    release_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Authorized administrative endpoint for downloading the APK binary of a specific release."""
    from app.api.app_updates import stream_release_apk
    release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
    if not release:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found.")
    return stream_release_apk(release, request, db)
