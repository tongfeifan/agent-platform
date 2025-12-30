"""add cloudbase uid

Revision ID: 62cfcffc34f9
Revises: 0001_initial_schema
Create Date: 2025-12-29 01:09:49.091710

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62cfcffc34f9'
down_revision: Union[str, Sequence[str], None] = '0001_initial_schema'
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
    # fallback: try and let op.* raise if unsupported
    return False


def _index_exists(index_name: str) -> bool:
    """Check if an index exists (best-effort)."""
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "mysql":
        sql = sa.text(
            "SELECT INDEX_NAME FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = DATABASE() AND INDEX_NAME = :i"
        )
        return conn.execute(sql, {"i": index_name}).scalar() is not None
    return False


def upgrade() -> None:
    """Upgrade schema."""
    # NOTE:
    # This revision originally contained unrelated autogenerate diffs for other tables.
    # In production (MySQL), those DDLs can be slow / blocked by metadata locks.
    # We keep this migration focused only on CloudBase auth requirements:
    # - add users.cloudbase_uid (unique)
    # - make users.hashed_password nullable

    # 使用 batch_alter_table 以支持 SQLite
    with op.batch_alter_table("users", schema=None) as batch_op:
        if not _column_exists("users", "cloudbase_uid"):
            batch_op.add_column(sa.Column("cloudbase_uid", sa.String(length=255), nullable=True))

        # hashed_password should be nullable for CloudBase auth migration
        batch_op.alter_column("hashed_password", existing_type=sa.VARCHAR(length=255), nullable=True)

        # Create unique index on cloudbase_uid (idempotent best-effort)
        idx_name = "ix_users_cloudbase_uid"
        if not _index_exists(idx_name):
            batch_op.create_index(idx_name, ["cloudbase_uid"], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    idx_name = "ix_users_cloudbase_uid"
    
    with op.batch_alter_table("users", schema=None) as batch_op:
        try:
            batch_op.drop_index(idx_name)
        except Exception:
            pass

        batch_op.alter_column("hashed_password", existing_type=sa.VARCHAR(length=255), nullable=False)

        try:
            batch_op.drop_column("cloudbase_uid")
        except Exception:
            pass
