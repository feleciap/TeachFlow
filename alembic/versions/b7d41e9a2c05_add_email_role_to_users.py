"""add email, password and role to users

Revision ID: b7d41e9a2c05
Revises: 26cc29a0ae3f
Create Date: 2026-11-25 12:00:00.000000

Таблица users создаётся при старте приложения (init_db), поэтому здесь только
правки уже существующей таблицы. Все команды безопасно запускать повторно.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b7d41e9a2c05'
down_revision: Union[str, Sequence[str], None] = '26cc29a0ae3f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS email VARCHAR(255)")
    op.execute("ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255)")
    op.execute("ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS role VARCHAR(20)")

    op.execute("ALTER TABLE IF EXISTS users ALTER COLUMN telegram_id DROP NOT NULL")
    op.execute("ALTER TABLE IF EXISTS users ALTER COLUMN username DROP NOT NULL")
    op.execute("ALTER TABLE IF EXISTS users ALTER COLUMN first_name DROP NOT NULL")
    op.execute("ALTER TABLE IF EXISTS users ALTER COLUMN last_name DROP NOT NULL")

    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_users_email")
    op.execute("ALTER TABLE IF EXISTS users DROP COLUMN IF EXISTS role")
    op.execute("ALTER TABLE IF EXISTS users DROP COLUMN IF EXISTS password_hash")
    op.execute("ALTER TABLE IF EXISTS users DROP COLUMN IF EXISTS email")
