"""make email nullable

Revision ID: 8d7f531e381f
Revises: 730ec925a3a6
Create Date: 2025-12-30 17:19:09.983469

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8d7f531e381f'
down_revision: Union[str, Sequence[str], None] = '730ec925a3a6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    """Check if a column exists (supports MySQL + SQLite)."""
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "mysql":
        sql = sa.text(
            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND COLUMN_NAME = :c"
        )
        return conn.execute(sql, {"t": table, "c": column}).scalar() is not None
    if dialect == "sqlite":
        rows = conn.execute(sa.text(f"PRAGMA table_info('{table}')")).fetchall()
        return any(r[1] == column for r in rows)
    return False


def upgrade() -> None:
    """Upgrade schema - make email nullable."""
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column("email", existing_type=sa.VARCHAR(length=255), nullable=True)


def downgrade() -> None:
    """Downgrade schema - make email NOT NULL."""
    # Note: This will fail if there are NULL emails in the database
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column("email", existing_type=sa.VARCHAR(length=255), nullable=False)
