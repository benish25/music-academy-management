from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(str, Enum):
    MAIN_ADMIN = "MAIN_ADMIN"
    MANAGER = "MANAGER"
    STAFF = "STAFF"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    staff_profile = relationship("StaffProfile", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="recipient", passive_deletes=True)

    __table_args__ = (
        CheckConstraint("role IN ('MAIN_ADMIN', 'MANAGER', 'STAFF')", name="ck_users_role"),
        Index(
            "uq_single_active_main_admin",
            "role",
            unique=True,
            postgresql_where=text("role = 'MAIN_ADMIN' AND is_active = true"),
        ),
        Index("ix_users_role_active", "role", "is_active"),
    )
