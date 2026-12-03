from datetime import date, datetime
from enum import Enum

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SkillLevel(str, Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"


class StudentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class ClassMode(str, Enum):
    ONLINE = "Online"
    OFFLINE = "Offline"


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    guardian_name: Mapped[str] = mapped_column(String(150), nullable=False, default="")
    guardian_phone: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address: Mapped[str] = mapped_column(Text, nullable=False, default="")
    profile_photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    instrument_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    skill_level: Mapped[str] = mapped_column(String(20), nullable=False)
    class_mode: Mapped[str] = mapped_column(String(20), nullable=False, default=ClassMode.OFFLINE.value)
    joining_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=StudentStatus.ACTIVE.value)
    registered_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    instrument = relationship("Instrument", back_populates="students")
    registered_by = relationship("User", foreign_keys=[registered_by_user_id])
    staff_assignments = relationship(
        "StudentStaffAssignment", back_populates="student", cascade="all, delete-orphan"
    )
    schedules = relationship("ClassSchedule", back_populates="student", cascade="all, delete-orphan")
    attendance_records = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    entry_exit_records = relationship("StudentEntryExit", back_populates="student", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("age >= 2 AND age <= 120", name="ck_student_age"),
        CheckConstraint(
            "gender IN ('Male', 'Female', 'Other', 'Prefer not to say')",
            name="ck_student_gender",
        ),
        CheckConstraint(
            "skill_level IN ('Beginner', 'Intermediate', 'Advanced')",
            name="ck_student_skill_level",
        ),
        CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="ck_student_status"),
        CheckConstraint("class_mode IN ('Online', 'Offline')", name="ck_student_class_mode"),
        Index("ix_students_status", "status"),
    )


class StudentStaffAssignment(Base):
    __tablename__ = "student_staff_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    staff_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    student = relationship("Student", back_populates="staff_assignments")
    staff = relationship("StaffProfile", back_populates="student_assignments")
    assigned_by = relationship("User", foreign_keys=[assigned_by_user_id])

    __table_args__ = (
        Index(
            "uq_active_student_assignment",
            "student_id",
            unique=True,
            postgresql_where=text("is_active = true"),
        ),
        Index("ix_assignments_staff_active", "staff_id", "is_active"),
    )
