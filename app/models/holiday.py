"""
Holiday Management Model
Supports Single-day, Half-day (Morning/Afternoon), Multi-day Range,
Institution-wide, and Department-specific holidays with full auditability.
"""
from datetime import datetime, timezone
import enum
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, Enum as SQLEnum, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class HolidayType(str, enum.Enum):
    FULL_DAY = "FULL_DAY"
    HALF_DAY = "HALF_DAY"


class HolidayScope(str, enum.Enum):
    INSTITUTION = "INSTITUTION"
    DEPARTMENT = "DEPARTMENT"


class HalfDayPeriod(str, enum.Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"


class HolidayStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"


class Holiday(Base):
    __tablename__ = "holidays"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    
    holiday_type = Column(SQLEnum(HolidayType), default=HolidayType.FULL_DAY, nullable=False, index=True)
    start_date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    end_date = Column(String(10), nullable=False, index=True)    # YYYY-MM-DD
    half_day_period = Column(SQLEnum(HalfDayPeriod), nullable=True)  # MORNING / AFTERNOON
    
    scope = Column(SQLEnum(HolidayScope), default=HolidayScope.INSTITUTION, nullable=False, index=True)
    department = Column(String(100), nullable=True, index=True)  # None if INSTITUTION
    
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    creator_role = Column(String(50), nullable=False, index=True)  # ADMIN, PRINCIPAL, HOD
    
    status = Column(SQLEnum(HolidayStatus), default=HolidayStatus.ACTIVE, nullable=False, index=True)
    cancellation_reason = Column(Text, nullable=True)
    cancelled_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    creator = relationship("User", foreign_keys=[created_by_user_id])
    canceller = relationship("User", foreign_keys=[cancelled_by_user_id])

    __table_args__ = (
        Index("ix_holidays_dates_status", "start_date", "end_date", "status"),
        Index("ix_holidays_scope_dept", "scope", "department", "status"),
    )
