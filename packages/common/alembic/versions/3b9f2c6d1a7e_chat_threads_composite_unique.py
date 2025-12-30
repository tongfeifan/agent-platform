"""chat_threads composite unique on (agent_id, thread_id, mode)

Revision ID: 3b9f2c6d1a7e
Revises: 8d7f531e381f
Create Date: 2025-12-30 20:47:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "3b9f2c6d1a7e"
down_revision: Union[str, Sequence[str], None] = "8d7f531e381f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index_exists(table: str, index_name: str) -> bool:
    """Check if an index exists (supports MySQL + SQLite + Postgres)."""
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
        # row format: (seq, name, unique, origin, partial)
        return any(r[1] == index_name for r in rows)

    if dialect == "postgresql":
        sql = sa.text("SELECT 1 FROM pg_indexes WHERE tablename = :t AND indexname = :i")
        return conn.execute(sql, {"t": table, "i": index_name}).scalar() is not None

    return False


def upgrade() -> None:
    """Upgrade schema."""
    thread_id_index = "ix_chat_threads_thread_id"
    composite_unique_index = "ix_chat_threads_agent_thread_mode"

    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        # Drop the old global-unique thread_id index.
        if _index_exists("chat_threads", thread_id_index):
            batch_op.drop_index(thread_id_index)

        # Recreate thread_id index as non-unique (optional but preserves lookup patterns).
        if not _index_exists("chat_threads", thread_id_index):
            batch_op.create_index(thread_id_index, ["thread_id"], unique=False)

        # Enforce uniqueness only within (agent_id, thread_id, mode).
        if not _index_exists("chat_threads", composite_unique_index):
            batch_op.create_index(
                composite_unique_index,
                ["agent_id", "thread_id", "mode"],
                unique=True,
            )


def downgrade() -> None:
    """Downgrade schema."""
    thread_id_index = "ix_chat_threads_thread_id"
    composite_unique_index = "ix_chat_threads_agent_thread_mode"

    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        if _index_exists("chat_threads", composite_unique_index):
            batch_op.drop_index(composite_unique_index)

        if _index_exists("chat_threads", thread_id_index):
            batch_op.drop_index(thread_id_index)

        # Restore the original global-unique thread_id index.
        if not _index_exists("chat_threads", thread_id_index):
            batch_op.create_index(thread_id_index, ["thread_id"], unique=True)
