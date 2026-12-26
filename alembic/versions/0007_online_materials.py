"""онлайн-занятия и материалы

Revision ID: 0007_online_materials
Revises: 0006_reviews
Create Date: 2026-12-23 20:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_online_materials"
down_revision: Union[str, Sequence[str], None] = "0006_reviews"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("workspaces", sa.Column("online_link", sa.String(500), nullable=True))
    op.add_column("workspaces", sa.Column("board_link", sa.String(500), nullable=True))
    op.add_column("students", sa.Column("online_link", sa.String(500), nullable=True))
    op.add_column("students", sa.Column("board_link", sa.String(500), nullable=True))

    op.create_table(
        "material_folders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("material_folders.id", ondelete="CASCADE"), nullable=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("visibility", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_material_folders_workspace_id", "material_folders", ["workspace_id"])
    op.create_index("ix_material_folders_parent_id", "material_folders", ["parent_id"])

    op.create_table(
        "material_access",
        sa.Column("folder_id", sa.Integer(), sa.ForeignKey("material_folders.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "material_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("folder_id", sa.Integer(), sa.ForeignKey("material_folders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("url", sa.String(500), nullable=True),
        sa.Column("stored_name", sa.String(64), nullable=True),
        sa.Column("file_name", sa.String(200), nullable=True),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_material_items_workspace_id", "material_items", ["workspace_id"])
    op.create_index("ix_material_items_folder_id", "material_items", ["folder_id"])


def downgrade() -> None:
    op.drop_index("ix_material_items_folder_id", table_name="material_items")
    op.drop_index("ix_material_items_workspace_id", table_name="material_items")
    op.drop_table("material_items")
    op.drop_table("material_access")
    op.drop_index("ix_material_folders_parent_id", table_name="material_folders")
    op.drop_index("ix_material_folders_workspace_id", table_name="material_folders")
    op.drop_table("material_folders")
    op.drop_column("students", "board_link")
    op.drop_column("students", "online_link")
    op.drop_column("workspaces", "board_link")
    op.drop_column("workspaces", "online_link")
