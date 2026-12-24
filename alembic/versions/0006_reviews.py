"""отзывы

Revision ID: 0006_reviews
Revises: 0005_payments
Create Date: 2026-12-23 09:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_reviews"
down_revision: Union[str, Sequence[str], None] = "0005_payments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("author_name", sa.String(80), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=True),
        sa.Column("text", sa.String(2000), nullable=True),
        sa.Column("source", sa.String(60), nullable=True),
        sa.Column("link", sa.String(500), nullable=True),
        sa.Column("photos", sa.JSON(), nullable=False),
        sa.Column("hidden", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("workspace_id", "author_id", name="uq_reviews_workspace_author"),
    )
    op.create_index("ix_reviews_workspace_id", "reviews", ["workspace_id"])


def downgrade() -> None:
    op.drop_index("ix_reviews_workspace_id", table_name="reviews")
    op.drop_table("reviews")
