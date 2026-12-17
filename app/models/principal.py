"""
Models for Principal Management, College-wide Oversight, Institutional Approvals, and Communications.
"""
from datetime import datetime, timezone
import enum
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class ApprovalRequestType(str, enum.Enum):
    FACULTY_SUBSTITUTION = "FACULTY_SUBSTITUTION"
    ATTENDANCE_CORRECTION = "ATTENDANCE_CORRECTION"
    EVENT_PERMISSION = "EVENT_PERMISSION"
    DEPARTMENT_BUDGET = "DEPARTMENT_BUDGET"
    GENERAL_REQUEST = "GENERAL_REQUEST"


class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AnnouncementPriority(str, enum.Enum):
    NORMAL = "NORMAL"
    IMPORTANT = "IMPORTANT"
    URGENT = "URGENT"


class PrincipalApprovalRequest(Base):
    __tablename__ = "principal_approval_requests"

    id = Column(Integer, primary_key=True, index=True)
    request_type = Column(SQLEnum(ApprovalRequestType), default=ApprovalRequestType.GENERAL_REQUEST, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    department = Column(String(100), nullable=False, index=True)
    institution = Column(String(100), nullable=False, default="Main Campus", index=True)
    
    submitted_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(SQLEnum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False, index=True)
    
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    requester = relationship("User", foreign_keys=[submitted_by_user_id], backref="submitted_principal_approvals")
    reviewer = relationship("User", foreign_keys=[reviewed_by_user_id], backref="reviewed_principal_approvals")

    __table_args__ = (
        Index("ix_principal_approvals_dept_status", "department", "status"),
        Index("ix_principal_approvals_inst_status", "institution", "status"),
    )


class CollegeAnnouncement(Base):
    __tablename__ = "college_announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    priority = Column(SQLEnum(AnnouncementPriority), default=AnnouncementPriority.NORMAL, nullable=False, index=True)
    target_audience = Column(String(50), default="ALL", nullable=False)  # ALL, HOD, FACULTY, STUDENTS
    institution = Column(String(100), nullable=False, default="Main Campus", index=True)
    
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    creator = relationship("User", foreign_keys=[created_by_user_id])


class PrincipalPreference(Base):
    __tablename__ = "principal_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    email_alerts = Column(Boolean, default=True, nullable=False)
    daily_digest = Column(Boolean, default=True, nullable=False)
    shortage_threshold = Column(Integer, default=75, nullable=False)  # Percentage threshold for attendance alerts
    theme = Column(String(20), default="SYSTEM", nullable=False)  # LIGHT, DARK, SYSTEM
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", backref="principal_preference")
