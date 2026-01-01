"""chat user isolation (add user_id columns)

Revision ID: 5c2a1f9d8b0e
Revises: 0f3a2c1d4e5f
Create Date: 2026-01-01 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "5c2a1f9d8b0e"
down_revision: Union[str, Sequence[str], None] = "0f3a2c1d4e5f"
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
        return any(r[1] == index_name for r in rows)

    if dialect == "postgresql":
        sql = sa.text("SELECT 1 FROM pg_indexes WHERE tablename = :t AND indexname = :i")
        return conn.execute(sql, {"t": table, "i": index_name}).scalar() is not None

    return False


def _column_exists(table: str, column_name: str) -> bool:
    """Check if a column exists (supports MySQL + SQLite + Postgres)."""
    conn = op.get_bind()
    dialect = conn.dialect.name

    if dialect == "mysql":
        sql = sa.text(
            "SELECT 1 FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND COLUMN_NAME = :c"
        )
        return conn.execute(sql, {"t": table, "c": column_name}).scalar() is not None

    if dialect == "sqlite":
        rows = conn.execute(sa.text(f"PRAGMA table_info('{table}')")).fetchall()
        # row format: (cid, name, type, notnull, dflt_value, pk)
        return any(r[1] == column_name for r in rows)

    if dialect == "postgresql":
        sql = sa.text(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = :t AND column_name = :c"
        )
        return conn.execute(sql, {"t": table, "c": column_name}).scalar() is not None

    return False


def upgrade() -> None:
    """Upgrade schema."""
    # chat_threads
    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        if not _column_exists("chat_threads", "user_id"):
            batch_op.add_column(sa.Column("user_id", sa.String(length=255), nullable=True))

        # Create the new composite index first. MySQL/InnoDB may require an index starting
        # with the FK column(s) (e.g. chat_threads.agent_id) before allowing other indexes
        # to be dropped.
        if not _index_exists("chat_threads", "ix_chat_threads_agent_user_thread_mode"):
            batch_op.create_index(
                "ix_chat_threads_agent_user_thread_mode",
                ["agent_id", "user_id", "thread_id", "mode"],
                unique=True,
            )

        if not _index_exists("chat_threads", "ix_chat_threads_user_id"):
            batch_op.create_index("ix_chat_threads_user_id", ["user_id"], unique=False)

        # Replace uniqueness scope: (agent_id, thread_id, mode) -> (agent_id, user_id, thread_id, mode)
        if _index_exists("chat_threads", "ix_chat_threads_agent_thread_mode"):
            batch_op.drop_index("ix_chat_threads_agent_thread_mode")

    # chat_messages
    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        if not _column_exists("chat_messages", "user_id"):
            batch_op.add_column(sa.Column("user_id", sa.String(length=255), nullable=True))
        if not _index_exists("chat_messages", "ix_chat_messages_user_id"):
            batch_op.create_index("ix_chat_messages_user_id", ["user_id"], unique=False)
        if not _index_exists("chat_messages", "ix_chat_messages_agent_user_thread"):
            batch_op.create_index(
                "ix_chat_messages_agent_user_thread",
                ["agent_id", "user_id", "thread_id"],
                unique=False,
            )
        if not _index_exists("chat_messages", "ix_chat_messages_agent_user_thread_mode"):
            batch_op.create_index(
                "ix_chat_messages_agent_user_thread_mode",
                ["agent_id", "user_id", "thread_id", "mode"],
                unique=False,
            )

    # chat_runs
    with op.batch_alter_table("chat_runs", schema=None) as batch_op:
        if not _column_exists("chat_runs", "user_id"):
            batch_op.add_column(sa.Column("user_id", sa.String(length=255), nullable=True))
        if not _index_exists("chat_runs", "ix_chat_runs_user_id"):
            batch_op.create_index("ix_chat_runs_user_id", ["user_id"], unique=False)
        if not _index_exists("chat_runs", "ix_chat_runs_agent_user_thread_mode"):
            batch_op.create_index(
                "ix_chat_runs_agent_user_thread_mode",
                ["agent_id", "user_id", "thread_id", "mode"],
                unique=False,
            )


def downgrade() -> None:
    """Downgrade schema."""
    # chat_runs
    with op.batch_alter_table("chat_runs", schema=None) as batch_op:
        if _index_exists("chat_runs", "ix_chat_runs_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_runs_agent_user_thread_mode")
        if _index_exists("chat_runs", "ix_chat_runs_user_id"):
            batch_op.drop_index("ix_chat_runs_user_id")
        if _column_exists("chat_runs", "user_id"):
            batch_op.drop_column("user_id")

    # chat_messages
    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        if _index_exists("chat_messages", "ix_chat_messages_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_messages_agent_user_thread_mode")
        if _index_exists("chat_messages", "ix_chat_messages_agent_user_thread"):
            batch_op.drop_index("ix_chat_messages_agent_user_thread")
        if _index_exists("chat_messages", "ix_chat_messages_user_id"):
            batch_op.drop_index("ix_chat_messages_user_id")
        if _column_exists("chat_messages", "user_id"):
            batch_op.drop_column("user_id")

    # chat_threads
    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        if _index_exists("chat_threads", "ix_chat_threads_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_threads_agent_user_thread_mode")
        if _index_exists("chat_threads", "ix_chat_threads_user_id"):
            batch_op.drop_index("ix_chat_threads_user_id")
        if _column_exists("chat_threads", "user_id"):
            batch_op.drop_column("user_id")

        # Restore original uniqueness
        if not _index_exists("chat_threads", "ix_chat_threads_agent_thread_mode"):
            batch_op.create_index(
                "ix_chat_threads_agent_thread_mode",
                ["agent_id", "thread_id", "mode"],
                unique=True,
            )
