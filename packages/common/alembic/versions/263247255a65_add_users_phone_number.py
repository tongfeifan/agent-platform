"""add users phone_number

Revision ID: 263247255a65
Revises: 5c2a1f9d8b0e
Create Date: 2026-01-02 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "263247255a65"
down_revision: Union[str, Sequence[str], None] = "5c2a1f9d8b0e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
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

    if dialect == "postgresql":
        sql = sa.text(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = :t AND column_name = :c"
        )
        return conn.execute(sql, {"t": table, "c": column}).scalar() is not None

    return False


def _index_exists(table: str, index_name: str) -> bool:
    conn = op.get_bind()
    dialect = conn.dialect.name

    if dialect == "mysql":
        sql = sa.text(
            "SELECT 1 FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND INDEX_NAME = :i"
        )
        return conn.execute(sql, {"t": table, "i": index_name}).scalar() is not None

    if dialect == "sqlite":
        rows = conn.execute(sa.text(f"PRAGMA index_list('{table}')")).fetchall()
        return any(r[1] == index_name for r in rows)

    if dialect == "postgresql":
        sql = sa.text("SELECT 1 FROM pg_indexes WHERE tablename = :t AND indexname = :i")
        return conn.execute(sql, {"t": table, "i": index_name}).scalar() is not None

    return False


def upgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        if not _column_exists("users", "phone_number"):
            batch_op.add_column(sa.Column("phone_number", sa.String(length=64), nullable=True))

        idx_name = "ix_users_phone_number"
        if not _index_exists("users", idx_name):
            batch_op.create_index(idx_name, ["phone_number"], unique=True)


def downgrade() -> None:
    idx_name = "ix_users_phone_number"
    with op.batch_alter_table("users", schema=None) as batch_op:
        try:
            batch_op.drop_index(idx_name)
        except Exception:
            pass

        try:
            batch_op.drop_column("phone_number")
        except Exception:
            pass

