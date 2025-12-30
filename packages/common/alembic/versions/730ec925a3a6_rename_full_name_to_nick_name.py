"""rename full_name to nick_name

Revision ID: 730ec925a3a6
Revises: 62cfcffc34f9
Create Date: 2025-12-30 16:51:47.310017

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '730ec925a3a6'
down_revision: Union[str, Sequence[str], None] = '62cfcffc34f9'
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
    """Upgrade schema."""
    conn = op.get_bind()
    dialect = conn.dialect.name
    
    # Check if nick_name already exists (idempotent)
    if _column_exists("users", "nick_name"):
        return
    
    # For SQLite, we need to use batch operations
    with op.batch_alter_table("users", schema=None) as batch_op:
        # Add new column as nullable first
        batch_op.add_column(sa.Column("nick_name", sa.String(length=255), nullable=True))
    
    # Copy data from full_name to nick_name, using username as fallback for NULL values
    if dialect == "sqlite":
        conn.execute(sa.text(
            "UPDATE users SET nick_name = COALESCE(full_name, username)"
        ))
    else:
        conn.execute(sa.text(
            "UPDATE users SET nick_name = COALESCE(full_name, username)"
        ))
    conn.commit()
    
    # Now make nick_name NOT NULL and drop full_name
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column("nick_name", existing_type=sa.String(length=255), nullable=False)
        if _column_exists("users", "full_name"):
            batch_op.drop_column("full_name")


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("users", schema=None) as batch_op:
        if not _column_exists("users", "full_name"):
            batch_op.add_column(sa.Column("full_name", sa.VARCHAR(length=255), nullable=True))
    
    # Copy data back
    conn = op.get_bind()
    conn.execute(sa.text("UPDATE users SET full_name = nick_name"))
    conn.commit()
    
    with op.batch_alter_table("users", schema=None) as batch_op:
        if _column_exists("users", "nick_name"):
            batch_op.drop_column("nick_name")
