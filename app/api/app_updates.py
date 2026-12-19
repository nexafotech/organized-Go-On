import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.app_release import AppRelease
from app.services.app_update_service import AppUpdateService

router = APIRouter(prefix="/app-updates", tags=["Client App Updates"])


@router.get("/latest")
def check_latest_update(
    current_version_code: int = Query(..., description="The caller's installed versionCode (e.g. 17)"),
    current_version_name: Optional[str] = Query(None, description="The caller's installed versionName (e.g. 2.1.8)"),
    platform: str = Query("android", description="Platform identifier"),
    db: Session = Depends(get_db),
):
    """
    Public / Client endpoint called by the mobile application on startup or manual check.
    Returns whether an update is available, version details, release notes, and download URL.
    """
    return AppUpdateService.check_update(
        db,
        client_version_code=current_version_code,
        client_version_name=current_version_name,
        platform=platform,
    )


def stream_release_apk(release: AppRelease, request: Request, db: Session):
    """
    Streams a published APK binary with HTTP Range request support and ETag checksum.
    """
    if not release:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found.",
        )

    file_path = AppUpdateService.find_release_file(release)
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"APK binary for release v{getattr(release, 'version_name', 'unknown')} not found on server storage.",
        )

    # Remote URL / Cloud CDN redirect support (e.g. GitHub Releases, S3)
    if file_path.startswith("http://") or file_path.startswith("https://"):
        if request.method == "GET":
            AppUpdateService.increment_download_count(db, release.id)
        from fastapi.responses import RedirectResponse
        return RedirectResponse(
            url=file_path,
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    file_size = os.path.getsize(file_path)
    file_name = release.file_name or os.path.basename(file_path)

    # Increment download count only on real full/range GET downloads (not tiny pre-flight probes)
    if request.method == "GET":
        range_header = request.headers.get("Range")
        is_probe = request.headers.get("X-Download-Probe") == "1"
        is_initial_request = not is_probe
        if range_header and not is_probe:
            try:
                range_val = range_header.strip().replace("bytes=", "")
                parts = range_val.split("-")
                start_str = parts[0]
                end_str = parts[1] if len(parts) > 1 else ""
                if range_val == "0-0" or (start_str and int(start_str) > 0) or (start_str == "0" and end_str == "0"):
                    is_initial_request = False
            except Exception:
                pass
        if is_initial_request:
            AppUpdateService.increment_download_count(db, release.id)

    # Handle HEAD requests
    media_type = (
        "application/x-itunes-ipa"
        if (getattr(release, "platform", "") == "ios" or file_name.endswith(".ipa"))
        else "application/vnd.android.package-archive"
    )

    if request.method == "HEAD":
        return Response(
            status_code=status.HTTP_200_OK,
            headers={
                "Accept-Ranges": "bytes",
                "Content-Length": str(file_size),
                "Content-Type": media_type,
                "Content-Disposition": f'attachment; filename="{file_name}"',
                "ETag": f'"{release.sha256_checksum}"',
            },
        )

    # Handle Range header
    range_header = request.headers.get("Range")
    if range_header:
        range_match = range_header.strip().replace("bytes=", "")
        parts = range_match.split("-")
        start = int(parts[0]) if parts[0] else 0
        end = int(parts[1]) if len(parts) > 1 and parts[1] else file_size - 1

        if start >= file_size or end >= file_size or start > end:
            return Response(
                status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                headers={"Content-Range": f"bytes */{file_size}"},
            )

        content_length = end - start + 1

        def iter_range(path: str, offset: int, length: int, chunk_size: int = 65536):
            with open(path, "rb") as f:
                f.seek(offset)
                remaining = length
                while remaining > 0:
                    read_bytes = min(remaining, chunk_size)
                    data = f.read(read_bytes)
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
            "Content-Type": media_type,
            "Content-Disposition": f'attachment; filename="{file_name}"',
            "ETag": f'"{release.sha256_checksum}"',
        }
        return StreamingResponse(
            iter_range(file_path, start, content_length),
            status_code=status.HTTP_206_PARTIAL_CONTENT,
            headers=headers,
        )

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=file_name,
        headers={
            "Accept-Ranges": "bytes",
            "ETag": f'"{release.sha256_checksum}"',
            "Content-Length": str(file_size),
        },
    )


@router.get("/download/id/{release_id}")
@router.head("/download/id/{release_id}")
@router.get("/download/release/{release_id}")
@router.head("/download/release/{release_id}")
async def download_apk_by_id(
    release_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Streams the published APK file for a specific release ID.
    Ensures exact binary download for Release History rows.
    """
    release = db.query(AppRelease).filter(AppRelease.id == release_id).first()
    if not release:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"APK release ID #{release_id} not found on server.",
        )
    return stream_release_apk(release, request, db)


@router.get("/download/{version_code}")
@router.head("/download/{version_code}")
async def download_apk(
    version_code: int,
    request: Request,
    platform: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Streams the published release binary (APK or IPA) matching version_code, prioritizing active release.
    Maintained for mobile client update installations.
    """
    query = db.query(AppRelease).filter(AppRelease.version_code == version_code)
    if platform:
        release = query.filter(AppRelease.platform == platform).order_by(AppRelease.is_active.desc(), AppRelease.id.desc()).first()
    else:
        release = query.filter(AppRelease.platform == "android").order_by(AppRelease.is_active.desc(), AppRelease.id.desc()).first()
        if not release:
            release = query.order_by(AppRelease.is_active.desc(), AppRelease.id.desc()).first()

    if not release:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Release binary for version code {version_code} not found on server.",
        )

    return stream_release_apk(release, request, db)


@router.get("/download/ios/{version_code}")
@router.head("/download/ios/{version_code}")
@router.get("/download/ipa/{version_code}")
@router.head("/download/ipa/{version_code}")
async def download_ipa(
    version_code: int,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Streams the published iOS IPA file matching version_code, prioritizing active release.
    """
    release = (
        db.query(AppRelease)
        .filter(AppRelease.version_code == version_code, AppRelease.platform == "ios")
        .order_by(AppRelease.is_active.desc(), AppRelease.id.desc())
        .first()
    )

    if not release:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"iOS IPA release for version code {version_code} not found on server.",
        )

    return stream_release_apk(release, request, db)

from pydantic import BaseModel, Field


class UpdateTelemetryRequest(BaseModel):
    release_id: Optional[int] = Field(None, description="Release ID if known")
    version_code: Optional[int] = Field(None, description="Version code of the update")
    event: str = Field(..., description="Telemetry event: received, opened, download_started, download_completed, install_launched")
    client_version_code: Optional[int] = Field(None, description="Client installed version code")


@router.post("/telemetry")
def record_update_telemetry(payload: UpdateTelemetryRequest, db: Session = Depends(get_db)):
    """
    Public telemetry endpoint for mobile devices to report push notification receipt,
    notification tap/open, and update download/install progress.
    """
    query = db.query(AppRelease)
    if payload.release_id:
        release = query.filter(AppRelease.id == payload.release_id).first()
    elif payload.version_code:
        release = query.filter(AppRelease.version_code == payload.version_code).first()
    else:
        release = query.filter(AppRelease.is_active == True).first()

    if release:
        if payload.event == "received":
            release.notification_devices_received = (release.notification_devices_received or 0) + 1
            db.commit()
        elif payload.event in ("opened", "tapped"):
            release.notification_devices_opened = (release.notification_devices_opened or 0) + 1
            db.commit()

    return {"success": True, "event": payload.event, "recorded": release is not None}
