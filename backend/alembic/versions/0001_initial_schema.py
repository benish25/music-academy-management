"""Initial 10-table schema and instrument catalog seed

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("role IN ('MAIN_ADMIN', 'STAFF')", name="ck_users_role"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role_active", "users", ["role", "is_active"])
    op.create_index(
        "uq_single_active_main_admin",
        "users",
        ["role"],
        unique=True,
        postgresql_where=sa.text("role = 'MAIN_ADMIN' AND is_active = true"),
    )

    op.create_table(
        "staff_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("staff_code", sa.String(32), nullable=False, unique=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("phone", sa.String(30), nullable=False),
        sa.Column("address", sa.Text(), nullable=False, server_default=""),
        sa.Column("profile_picture_url", sa.String(500), nullable=True),
        sa.Column("specializations", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("joining_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="ck_staff_status"),
    )
    op.create_index("ix_staff_profiles_id", "staff_profiles", ["id"])
    op.create_index("ix_staff_profiles_staff_code", "staff_profiles", ["staff_code"], unique=True)
    op.create_index("ix_staff_profiles_full_name", "staff_profiles", ["full_name"])
    op.create_index("ix_staff_profiles_status", "staff_profiles", ["status"])

    op.create_table(
        "instruments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_instruments_id", "instruments", ["id"])
    op.create_index("ix_instruments_name", "instruments", ["name"], unique=True)

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_code", sa.String(32), nullable=False, unique=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("gender", sa.String(20), nullable=False),
        sa.Column("phone", sa.String(30), nullable=False),
        sa.Column("guardian_name", sa.String(150), nullable=False, server_default=""),
        sa.Column("guardian_phone", sa.String(30), nullable=False, server_default=""),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("address", sa.Text(), nullable=False, server_default=""),
        sa.Column("profile_photo_url", sa.String(500), nullable=True),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("skill_level", sa.String(20), nullable=False),
        sa.Column("joining_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("registered_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("age >= 2 AND age <= 120", name="ck_student_age"),
        sa.CheckConstraint("gender IN ('Male', 'Female', 'Other', 'Prefer not to say')", name="ck_student_gender"),
        sa.CheckConstraint("skill_level IN ('Beginner', 'Intermediate', 'Advanced')", name="ck_student_skill_level"),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="ck_student_status"),
    )
    op.create_index("ix_students_id", "students", ["id"])
    op.create_index("ix_students_student_code", "students", ["student_code"], unique=True)
    op.create_index("ix_students_full_name", "students", ["full_name"])
    op.create_index("ix_students_instrument_id", "students", ["instrument_id"])
    op.create_index("ix_students_status", "students", ["status"])
    op.create_index("ix_students_registered_by_user_id", "students", ["registered_by_user_id"])

    op.create_table(
        "student_staff_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("staff_id", sa.Integer(), sa.ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_student_staff_assignments_id", "student_staff_assignments", ["id"])
    op.create_index(
        "uq_active_student_assignment",
        "student_staff_assignments",
        ["student_id"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )
    op.create_index("ix_assignments_staff_active", "student_staff_assignments", ["staff_id", "is_active"])

    op.create_table(
        "class_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("instrument_id", sa.Integer(), sa.ForeignKey("instruments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("staff_id", sa.Integer(), sa.ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("class_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("recurrence_type", sa.String(20), nullable=False, server_default="NONE"),
        sa.Column("recurrence_days", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("recurrence_group_id", sa.String(64), nullable=True),
        sa.Column("class_capacity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="SCHEDULED"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("duration_minutes > 0", name="ck_schedule_duration"),
        sa.CheckConstraint("class_capacity >= 1", name="ck_schedule_capacity"),
        sa.CheckConstraint("end_time > start_time", name="ck_schedule_time_order"),
        sa.CheckConstraint("recurrence_type IN ('NONE', 'DAILY', 'WEEKDAYS')", name="ck_schedule_recurrence"),
        sa.CheckConstraint("status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED', 'RESCHEDULED')", name="ck_schedule_status"),
    )
    op.create_index("ix_class_schedules_id", "class_schedules", ["id"])
    op.create_index("ix_class_schedules_class_date", "class_schedules", ["class_date"])
    op.create_index("ix_schedules_staff_date", "class_schedules", ["staff_id", "class_date", "status"])
    op.create_index("ix_schedules_student_date", "class_schedules", ["student_id", "class_date", "status"])
    op.create_index("ix_schedules_instrument", "class_schedules", ["instrument_id"])

    op.create_table(
        "attendance",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("staff_id", sa.Integer(), sa.ForeignKey("staff_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("class_schedule_id", sa.Integer(), sa.ForeignKey("class_schedules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("attendance_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("remarks", sa.Text(), nullable=False, server_default=""),
        sa.Column("marked_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("updated_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("status IN ('PRESENT', 'ABSENT', 'LATE', 'LEAVE')", name="ck_attendance_status"),
    )
    op.create_index("ix_attendance_id", "attendance", ["id"])
    op.create_index("ix_attendance_student_id", "attendance", ["student_id"])
    op.create_index(
        "uq_attendance_student_schedule",
        "attendance",
        ["student_id", "class_schedule_id"],
        unique=True,
        postgresql_where=sa.text("class_schedule_id IS NOT NULL"),
    )
    op.create_index(
        "uq_attendance_student_date_nosched",
        "attendance",
        ["student_id", "attendance_date"],
        unique=True,
        postgresql_where=sa.text("class_schedule_id IS NULL"),
    )
    op.create_index("ix_attendance_date_status", "attendance", ["attendance_date", "status"])
    op.create_index("ix_attendance_staff_date", "attendance", ["staff_id", "attendance_date"])

    op.create_table(
        "student_entry_exit",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("class_schedule_id", sa.Integer(), sa.ForeignKey("class_schedules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("in_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("out_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("expected_duration_minutes", sa.Integer(), nullable=True),
        sa.Column("is_overstay", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(20), nullable=False, server_default="CHECKED_IN"),
        sa.Column("recorded_in_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("recorded_out_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("corrected_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("status IN ('CHECKED_IN', 'CHECKED_OUT')", name="ck_entry_exit_status"),
    )
    op.create_index("ix_student_entry_exit_id", "student_entry_exit", ["id"])
    op.create_index(
        "uq_active_student_checkin",
        "student_entry_exit",
        ["student_id"],
        unique=True,
        postgresql_where=sa.text("status = 'CHECKED_IN'"),
    )
    op.create_index("ix_entry_exit_date_status", "student_entry_exit", ["entry_date", "status"])
    op.create_index("ix_entry_exit_student", "student_entry_exit", ["student_id", "entry_date"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipient_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("category", sa.String(60), nullable=False),
        sa.Column("entity_type", sa.String(60), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_notifications_id", "notifications", ["id"])
    op.create_index(
        "ix_notifications_recipient_unread",
        "notifications",
        ["recipient_user_id", "is_read", sa.text("created_at DESC")],
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity_type", sa.String(80), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("old_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("new_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_audit_logs_id", "audit_logs", ["id"])
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", [sa.text("created_at DESC")])

    # Seed the 8 default instruments
    instruments_table = sa.table(
        "instruments",
        sa.column("name", sa.String),
        sa.column("description", sa.Text),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        instruments_table,
        [
            {"name": "Keyboard", "description": "Electronic keyboard and synthesizer training", "is_active": True},
            {"name": "Piano", "description": "Classical and contemporary acoustic/digital piano", "is_active": True},
            {"name": "Guitar", "description": "Acoustic, classical, and electric guitar", "is_active": True},
            {"name": "Violin", "description": "Classical and contemporary violin techniques", "is_active": True},
            {"name": "Drums", "description": "Acoustic drum kit and percussion rhythm training", "is_active": True},
            {"name": "Flute", "description": "Bansuri and Western concert flute", "is_active": True},
            {"name": "Vocal", "description": "Classical, contemporary, and playback vocal training", "is_active": True},
            {"name": "Other", "description": "Other musical instruments and specialized ensembles", "is_active": True},
        ],
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("notifications")
    op.drop_table("student_entry_exit")
    op.drop_table("attendance")
    op.drop_table("class_schedules")
    op.drop_table("student_staff_assignments")
    op.drop_table("students")
    op.drop_table("instruments")
    op.drop_table("staff_profiles")
    op.drop_table("users")
