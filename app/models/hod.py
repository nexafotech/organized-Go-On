"""
Models for HOD Management, Faculty Substitutions, and Support & Helpdesk Tickets.
"""
from datetime import datetime, timezone
import enum
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class SubstitutionStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class TicketCategory(str, enum.Enum):
    TECHNICAL_ISSUE = "Technical Issue"
    FEATURE_REQUEST = "Feature Request"
    DATA_CORRECTION = "Data Correction Request"
    ACCESS_PERMISSION = "Access or Permission Issue"
    ATTENDANCE_PROBLEM = "Attendance Problem"
    TIMETABLE_SUBSTITUTION = "Timetable or Faculty Substitution Problem"
    REPORTS_EXPORT = "Reports or Export Problem"
    NOTIFICATION_PROBLEM = "Notification Problem"
    GENERAL_QUERY = "General Query"
    OTHER = "Other"


class TicketPriority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TicketStatus(str, enum.Enum):
    NEW = "NEW"
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING_FOR_HOD = "WAITING_FOR_HOD"
    WAITING_FOR_PRINCIPAL = "WAITING_FOR_PRINCIPAL"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class FacultySubstitution(Base):
    __tablename__ = "faculty_substitutions"

    id = Column(Integer, primary_key=True, index=True)
    department = Column(String(100), nullable=False, index=True)
    absent_faculty_id = Column(Integer, ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    substitute_faculty_id = Column(Integer, ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    period_id = Column(Integer, ForeignKey("periods.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = Column(Integer, ForeignKey("class_sections.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    timetable_entry_id = Column(Integer, ForeignKey("timetable_entries.id", ondelete="SET NULL"), nullable=True)
    reason = Column(String(255), nullable=True)
    status = Column(SQLEnum(SubstitutionStatus), default=SubstitutionStatus.CONFIRMED, nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    cancelled_at = Column(DateTime, nullable=True)
    cancelled_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    cancellation_reason = Column(String(255), nullable=True)

    absent_faculty = relationship("Faculty", foreign_keys=[absent_faculty_id], backref="absences_as_original")
    substitute_faculty = relationship("Faculty", foreign_keys=[substitute_faculty_id], backref="substitutions_as_substitute")
    period = relationship("Period")
    class_section = relationship("ClassSection")
    subject = relationship("Subject")
    timetable_entry = relationship("TimetableEntry")
    creator = relationship("User", foreign_keys=[created_by_user_id])
    canceller = relationship("User", foreign_keys=[cancelled_by_user_id])

    __table_args__ = (
        Index("ix_faculty_substitutions_date_period_class", "date", "period_id", "class_id"),
        Index("ix_faculty_substitutions_dept_date", "department", "date"),
    )


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(32), unique=True, index=True, nullable=False)  # e.g. GOON-2026-00001
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, default="General Query")
    priority = Column(SQLEnum(TicketPriority), default=TicketPriority.NORMAL, nullable=False, index=True)
    status = Column(SQLEnum(TicketStatus), default=TicketStatus.NEW, nullable=False, index=True)
    department = Column(String(100), nullable=False, index=True)
    creator_role = Column(String(20), default="HOD", nullable=False, index=True)
    institution = Column(String(100), nullable=True, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    attachment_path = Column(String(255), nullable=True)
    attachment_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)

    creator = relationship("User", foreign_keys=[created_by_user_id], backref="created_support_tickets")
    assignee = relationship("User", foreign_keys=[assigned_to_user_id], backref="assigned_support_tickets")
    messages = relationship("TicketMessage", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketMessage.created_at.asc()")

    __table_args__ = (
        Index("ix_support_tickets_dept_status", "department", "status"),
    )


class TicketMessage(Base):
    __tablename__ = "ticket_messages"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_role = Column(String(20), nullable=False)  # HOD, ADMIN
    message = Column(Text, nullable=False)
    attachment_path = Column(String(255), nullable=True)
    attachment_name = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    ticket = relationship("SupportTicket", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_user_id])


class DepartmentAnnouncement(Base):
    __tablename__ = "department_announcements"

    id = Column(Integer, primary_key=True, index=True)
    department = Column(String(100), nullable=False, index=True)
    sender_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    priority = Column(String(20), default="NORMAL", nullable=False, index=True)  # NORMAL, IMPORTANT, URGENT
    target_audience = Column(String(50), default="ALL", nullable=False)  # ALL, FACULTY, STUDENTS
    target_class_id = Column(Integer, ForeignKey("class_sections.id", ondelete="SET NULL"), nullable=True, index=True)

    # Forwarding metadata
    is_forwarded = Column(Boolean, default=False, nullable=False, index=True)
    original_announcement_id = Column(Integer, ForeignKey("college_announcements.id", ondelete="SET NULL"), nullable=True, index=True)
    original_sender_name = Column(String(100), nullable=True)
    original_sender_role = Column(String(50), nullable=True)
    original_title = Column(String(200), nullable=True)
    original_content = Column(Text, nullable=True)
    original_created_at = Column(DateTime, nullable=True)
    forwarding_note = Column(Text, nullable=True)

    recipients_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    sender = relationship("User", foreign_keys=[sender_user_id])
    target_class = relationship("ClassSection", foreign_keys=[target_class_id])
    original_announcement = relationship("CollegeAnnouncement", foreign_keys=[original_announcement_id])

    __table_args__ = (
        Index("ix_dept_announcements_dept", "department", "created_at"),
    )
