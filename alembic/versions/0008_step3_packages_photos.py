"""абонементы, дата начала недельного шаблона, фото в домашних заданиях

Revision ID: 0008_step3
Revises: 0007_online_materials
Create Date: 2026-12-26 20:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_step3"
down_revision: Union[str, Sequence[str], None] = "0007_online_materials"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Существующие шаблоны действуют с сегодняшнего дня: прошлое больше не дорисовывается.
    op.add_column("schedule_slots", sa.Column("valid_from", sa.Date(), nullable=True))
    op.execute("UPDATE schedule_slots SET valid_from = CURRENT_DATE")

    op.create_table(
        "packages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lessons", sa.Integer(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("note", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_packages_workspace_id", "packages", ["workspace_id"])
    op.create_index("ix_packages_student_id", "packages", ["student_id"])

    op.add_column("homework", sa.Column("photos", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("homework_done", sa.Column("photos", sa.JSON(), nullable=False, server_default="[]"))


def downgrade() -> None:
    op.drop_column("homework_done", "photos")
    op.drop_column("homework", "photos")
    op.drop_index("ix_packages_student_id", table_name="packages")
    op.drop_index("ix_packages_workspace_id", table_name="packages")
    op.drop_table("packages")
    op.drop_column("schedule_slots", "valid_from")
