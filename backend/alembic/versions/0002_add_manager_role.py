"""Add MANAGER role to users role check constraint

Revision ID: 0002_add_manager_role
Revises: 0001_initial_schema
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002_add_manager_role"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('MAIN_ADMIN', 'MANAGER', 'STAFF')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('MAIN_ADMIN', 'STAFF')",
    )
