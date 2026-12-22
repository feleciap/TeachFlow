"""постоянное время ученика (каждую неделю)

Revision ID: 0004_enrollments
Revises: 0003_teacher_profile
Create Date: 2026-12-21 15:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_enrollments"
down_revision: Union[str, Sequence[str], None] = "0003_teacher_profile"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "enrollments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("student_id", "weekday", "start_time", name="uq_enrollments_student_slot"),
    )
    op.create_index("ix_enrollments_workspace_id", "enrollments", ["workspace_id"])
    op.create_index("ix_enrollments_student_id", "enrollments", ["student_id"])

    op.add_column(
        "bookings",
        sa.Column("enrollment_id", sa.Integer(), sa.ForeignKey("enrollments.id", ondelete="SET NULL"), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("bookings", "enrollment_id")
    op.drop_index("ix_enrollments_student_id", table_name="enrollments")
    op.drop_index("ix_enrollments_workspace_id", table_name="enrollments")
    op.drop_table("enrollments")
