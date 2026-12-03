from datetime import date, datetime, time
from enum import Enum
from typing import List

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, Time, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RecurrenceType(str, Enum):
    NONE = "NONE"
    DAILY = "DAILY"
    WEEKDAYS = "WEEKDAYS"


class ScheduleStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    RESCHEDULED = "RESCHEDULED"


class ClassSchedule(Base):
    __tablename__ = "class_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    instrument_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False
    )
    staff_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False
    )
    class_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    class_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="Offline")
    recurrence_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default=RecurrenceType.NONE.value
    )
    recurrence_days: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    recurrence_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    class_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ScheduleStatus.SCHEDULED.value
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    student = relationship("Student", back_populates="schedules")
    instrument = relationship("Instrument", back_populates="schedules")
    staff = relationship("StaffProfile", back_populates="schedules")
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    attendance_records = relationship("Attendance", back_populates="class_schedule")

    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="ck_schedule_duration"),
        CheckConstraint("class_capacity >= 1", name="ck_schedule_capacity"),
        CheckConstraint("end_time > start_time", name="ck_schedule_time_order"),
        CheckConstraint(
            "recurrence_type IN ('NONE', 'DAILY', 'WEEKDAYS')",
            name="ck_schedule_recurrence",
        ),
        CheckConstraint(
            "status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED', 'RESCHEDULED')",
            name="ck_schedule_status",
        ),
        CheckConstraint("class_mode IN ('Online', 'Offline')", name="ck_schedule_class_mode"),
        Index("ix_schedules_staff_date", "staff_id", "class_date", "status"),
        Index("ix_schedules_student_date", "student_id", "class_date", "status"),
        Index("ix_schedules_instrument", "instrument_id"),
    )
