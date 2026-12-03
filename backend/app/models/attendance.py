from datetime import date, datetime
from enum import Enum

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AttendanceStatus(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"
    LEAVE = "LEAVE"


class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    staff_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False
    )
    class_schedule_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("class_schedules.id", ondelete="SET NULL"), nullable=True
    )
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    remarks: Mapped[str] = mapped_column(Text, nullable=False, default="")
    marked_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    updated_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    student = relationship("Student", back_populates="attendance_records")
    staff = relationship("StaffProfile", back_populates="attendance_records")
    class_schedule = relationship("ClassSchedule", back_populates="attendance_records")
    marked_by = relationship("User", foreign_keys=[marked_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])

    __table_args__ = (
        CheckConstraint(
            "status IN ('PRESENT', 'ABSENT', 'LATE', 'LEAVE')",
            name="ck_attendance_status",
        ),
        Index(
            "uq_attendance_student_schedule",
            "student_id",
            "class_schedule_id",
            unique=True,
            postgresql_where=text("class_schedule_id IS NOT NULL"),
        ),
        Index(
            "uq_attendance_student_date_nosched",
            "student_id",
            "attendance_date",
            unique=True,
            postgresql_where=text("class_schedule_id IS NULL"),
        ),
        Index("ix_attendance_date_status", "attendance_date", "status"),
        Index("ix_attendance_staff_date", "staff_id", "attendance_date"),
    )
