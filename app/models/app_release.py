from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class AppRelease(Base):
    __tablename__ = "app_releases"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(20), default="android", nullable=False)
    package_name = Column(String(100), default="com.aifaceattendance.mobile_app", nullable=False)
    version_name = Column(String(50), nullable=False)
    version_code = Column(Integer, nullable=False, index=True)
    min_supported_version_code = Column(Integer, default=1, nullable=False)
    min_sdk_version = Column(Integer, default=21, nullable=True)
    target_sdk_version = Column(Integer, default=34, nullable=True)
    release_notes = Column(Text, nullable=True)
    is_mandatory = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_checksum = Column(String(64), nullable=False)
    signer_certificate_digest = Column(String(128), nullable=True)
    signer_dn = Column(String(255), nullable=True)
    download_count = Column(Integer, default=0, nullable=False)
    published_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notification_status = Column(String(50), default="NOT_SENT", nullable=False)
    notification_devices_targeted = Column(Integer, default=0, nullable=False)
    notification_devices_sent = Column(Integer, default=0, nullable=False)
    notification_error = Column(String(500), nullable=True)
    notification_dispatched_at = Column(DateTime, nullable=True)
    notification_attempts = Column(Integer, default=0, nullable=False)
    notification_devices_received = Column(Integer, default=0, nullable=False)
    notification_devices_opened = Column(Integer, default=0, nullable=False)

    creator = relationship("User", foreign_keys=[created_by_user_id])

    __table_args__ = (
        Index("ix_app_release_platform_active", "platform", "is_active"),
        Index("ix_app_release_platform_code", "platform", "version_code"),
    )

    def to_dict(self):
        def _format_iso(dt):
            if not dt:
                return None
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc).isoformat()
            return dt.isoformat()

        return {
            "id": self.id,
            "platform": self.platform,
            "package_name": self.package_name,
            "version_name": self.version_name,
            "version_code": self.version_code,
            "min_supported_version_code": self.min_supported_version_code,
            "min_sdk_version": self.min_sdk_version,
            "target_sdk_version": self.target_sdk_version,
            "release_notes": self.release_notes,
            "is_mandatory": self.is_mandatory,
            "is_active": self.is_active,
            "file_name": self.file_name,
            "file_size_bytes": self.file_size_bytes,
            "sha256_checksum": self.sha256_checksum,
            "signer_certificate_digest": self.signer_certificate_digest,
            "signer_dn": self.signer_dn,
            "download_count": self.download_count,
            "download_url": f"/api/v1/app-updates/download/id/{self.id}",
            "published_at": _format_iso(self.published_at),
            "created_at": _format_iso(self.created_at),
            "created_by_user_id": self.created_by_user_id,
            "creator_name": self.creator.username if self.creator else None,
            "notification_status": self.notification_status,
            "notification_devices_targeted": self.notification_devices_targeted,
            "notification_devices_sent": self.notification_devices_sent,
            "notification_error": self.notification_error,
            "notification_dispatched_at": _format_iso(self.notification_dispatched_at),
            "notification_attempts": self.notification_attempts or 0,
            "notification_devices_received": self.notification_devices_received or 0,
            "notification_devices_opened": self.notification_devices_opened or 0,
        }
