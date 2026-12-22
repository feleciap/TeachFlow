"""витрина учителя (описание, цена) и оплата занятий

Revision ID: 0002_storefront
Revises: 0001_baseline
Create Date: 2026-12-08 14:00:00.000000

Первая «настоящая» миграция поверх базовой: только добавляет колонки, данные не трогает.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_storefront"
down_revision: Union[str, Sequence[str], None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("workspaces", sa.Column("about", sa.String(2000), nullable=True))
    op.add_column("workspaces", sa.Column("lesson_price", sa.Integer(), nullable=True))
    op.add_column("bookings", sa.Column("price", sa.Integer(), nullable=True))
    op.add_column(
        "bookings",
        sa.Column("paid", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("bookings", "paid")
    op.drop_column("bookings", "price")
    op.drop_column("workspaces", "lesson_price")
    op.drop_column("workspaces", "about")
