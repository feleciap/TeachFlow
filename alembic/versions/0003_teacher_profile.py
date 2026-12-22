"""профиль учителя: город, формат, контакты, фото

Revision ID: 0003_teacher_profile
Revises: 0002_storefront
Create Date: 2026-12-20 12:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_teacher_profile"
down_revision: Union[str, Sequence[str], None] = "0002_storefront"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("workspaces", sa.Column("city", sa.String(100), nullable=True))
    op.add_column("workspaces", sa.Column("teaching_format", sa.String(20), nullable=True))
    op.add_column("workspaces", sa.Column("contact_phone", sa.String(32), nullable=True))
    op.add_column("workspaces", sa.Column("contact_telegram", sa.String(32), nullable=True))
    op.add_column("workspaces", sa.Column("contact_whatsapp", sa.String(20), nullable=True))
    op.add_column("workspaces", sa.Column("photo", sa.Text(), nullable=True))


def downgrade() -> None:
    for column in ("photo", "contact_whatsapp", "contact_telegram", "contact_phone", "teaching_format", "city"):
        op.drop_column("workspaces", column)
