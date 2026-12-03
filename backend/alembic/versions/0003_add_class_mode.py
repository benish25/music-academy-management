"""Add class_mode (Online/Offline) to students and class_schedules

Revision ID: 0003_add_class_mode
Revises: 0002_add_manager_role
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_add_class_mode"
down_revision: Union[str, None] = "0002_add_manager_role"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "students",
        sa.Column("class_mode", sa.String(20), nullable=False, server_default="Offline"),
    )
    op.create_check_constraint(
        "ck_student_class_mode",
        "students",
        "class_mode IN ('Online', 'Offline')",
    )

    op.add_column(
        "class_schedules",
        sa.Column("class_mode", sa.String(20), nullable=False, server_default="Offline"),
    )
    op.create_check_constraint(
        "ck_schedule_class_mode",
        "class_schedules",
        "class_mode IN ('Online', 'Offline')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_schedule_class_mode", "class_schedules", type_="check")
    op.drop_column("class_schedules", "class_mode")
    op.drop_constraint("ck_student_class_mode", "students", type_="check")
    op.drop_column("students", "class_mode")
