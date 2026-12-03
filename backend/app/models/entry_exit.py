from datetime import date, datetime
from enum import Enum

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EntryExitStatus(str, Enum):
    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"


class StudentEntryExit(Base):
    __tablename__ = "student_entry_exit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    class_schedule_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("class_schedules.id", ondelete="SET NULL"), nullable=True
    )
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    in_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    out_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_overstay: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=EntryExitStatus.CHECKED_IN.value
    )
    recorded_in_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    recorded_out_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    correction_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    student = relationship("Student", back_populates="entry_exit_records")
    class_schedule = relationship("ClassSchedule")
    recorded_in_by = relationship("User", foreign_keys=[recorded_in_by_user_id])
    recorded_out_by = relationship("User", foreign_keys=[recorded_out_by_user_id])
    corrected_by = relationship("User", foreign_keys=[corrected_by_user_id])

    __table_args__ = (
        CheckConstraint("status IN ('CHECKED_IN', 'CHECKED_OUT')", name="ck_entry_exit_status"),
        Index(
            "uq_active_student_checkin",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'CHECKED_IN'"),
        ),
        Index("ix_entry_exit_date_status", "entry_date", "status"),
        Index("ix_entry_exit_student", "student_id", "entry_date"),
    )
