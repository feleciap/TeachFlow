"""связь «ребёнок» у ученика и приглашений

Revision ID: 0009_child_relation
Revises: 0008_step3
Create Date: 2026-12-30 14:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009_child_relation"
down_revision: Union[str, Sequence[str], None] = "0008_step3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("parent_links", sa.Column("relation", sa.String(10), nullable=False, server_default="parent"))
    op.add_column("invites", sa.Column("relation", sa.String(10), nullable=False, server_default="parent"))


def downgrade() -> None:
    op.drop_column("invites", "relation")
    op.drop_column("parent_links", "relation")
