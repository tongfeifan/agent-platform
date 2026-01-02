"""runtime chat tables use internal users.id

Revision ID: 8ed26de4c359
Revises: 263247255a65
Create Date: 2026-01-02 00:00:00.000000

This migration stops using CloudBase uid as the association key in runtime chat tables.
We keep the old value in a new `cloudbase_uid` column for debugging/auditing, and add
`user_id` as an Integer FK to `users.id`.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "8ed26de4c359"
down_revision: Union[str, Sequence[str], None] = "263247255a65"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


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


def _column_exists(table: str, column_name: str) -> bool:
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
        return any(r[1] == column_name for r in rows)

    if dialect == "postgresql":
        sql = sa.text(
            "SELECT 1 FROM information_schema.columns WHERE table_name = :t AND column_name = :c"
        )
        return conn.execute(sql, {"t": table, "c": column_name}).scalar() is not None

    return False


def _drop_leftover_alembic_tmp_tables_for_sqlite() -> None:
    """Clean up leftover Alembic batch temp tables on SQLite.

    If a previous migration attempt crashed mid-batch, Alembic can leave tables like
    `_alembic_tmp_<table>` behind. Retrying the migration will then fail with
    "table _alembic_tmp_<table> already exists".
    """
    conn = op.get_bind()
    if conn.dialect.name != "sqlite":
        return

    for tmp_table in (
        "_alembic_tmp_chat_threads",
        "_alembic_tmp_chat_messages",
        "_alembic_tmp_chat_runs",
    ):
        op.execute(sa.text(f"DROP TABLE IF EXISTS {tmp_table}"))


def upgrade() -> None:
    conn = op.get_bind()
    dialect = conn.dialect.name

    _drop_leftover_alembic_tmp_tables_for_sqlite()

    # chat_threads
    if not _column_exists("chat_threads", "cloudbase_uid"):
        # MySQL/InnoDB requires an index on FK columns. In this schema, `chat_threads.agent_id` could
        # have been backed only by the composite index `ix_chat_threads_agent_user_thread_mode`.
        # Create a dedicated index first so we can safely drop/replace the composite index.
        if not _index_exists("chat_threads", "ix_chat_threads_agent_id"):
            op.create_index("ix_chat_threads_agent_id", "chat_threads", ["agent_id"], unique=False)

        thread_comp_idx_exists = _index_exists("chat_threads", "ix_chat_threads_agent_user_thread_mode")
        thread_user_idx_exists = _index_exists("chat_threads", "ix_chat_threads_user_id")
        if dialect == "sqlite":
            # SQLite batch mode can mishandle "rename column + add new column with old name" in a
            # single batch (name collision). Split into two batches.
            with op.batch_alter_table("chat_threads", schema=None) as batch_op:
                if thread_comp_idx_exists:
                    batch_op.drop_index("ix_chat_threads_agent_user_thread_mode")
                if thread_user_idx_exists:
                    batch_op.drop_index("ix_chat_threads_user_id")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

            with op.batch_alter_table("chat_threads", schema=None) as batch_op:
                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_threads_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_threads_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_threads_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=True,
                )
        else:
            with op.batch_alter_table("chat_threads", schema=None) as batch_op:
                if thread_comp_idx_exists:
                    batch_op.drop_index("ix_chat_threads_agent_user_thread_mode")
                if thread_user_idx_exists:
                    batch_op.drop_index("ix_chat_threads_user_id")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_threads_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_threads_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_threads_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=True,
                )

    # chat_messages
    if not _column_exists("chat_messages", "cloudbase_uid"):
        msg_user_idx_exists = _index_exists("chat_messages", "ix_chat_messages_user_id")
        msg_agent_user_thread_idx_exists = _index_exists("chat_messages", "ix_chat_messages_agent_user_thread")
        msg_agent_user_thread_mode_idx_exists = _index_exists("chat_messages", "ix_chat_messages_agent_user_thread_mode")
        if dialect == "sqlite":
            with op.batch_alter_table("chat_messages", schema=None) as batch_op:
                if msg_user_idx_exists:
                    batch_op.drop_index("ix_chat_messages_user_id")
                if msg_agent_user_thread_idx_exists:
                    batch_op.drop_index("ix_chat_messages_agent_user_thread")
                if msg_agent_user_thread_mode_idx_exists:
                    batch_op.drop_index("ix_chat_messages_agent_user_thread_mode")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

            with op.batch_alter_table("chat_messages", schema=None) as batch_op:
                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_messages_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_messages_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_messages_agent_user_thread",
                    ["agent_id", "user_id", "thread_id"],
                    unique=False,
                )
                batch_op.create_index(
                    "ix_chat_messages_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=False,
                )
        else:
            with op.batch_alter_table("chat_messages", schema=None) as batch_op:
                if msg_user_idx_exists:
                    batch_op.drop_index("ix_chat_messages_user_id")
                if msg_agent_user_thread_idx_exists:
                    batch_op.drop_index("ix_chat_messages_agent_user_thread")
                if msg_agent_user_thread_mode_idx_exists:
                    batch_op.drop_index("ix_chat_messages_agent_user_thread_mode")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_messages_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_messages_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_messages_agent_user_thread",
                    ["agent_id", "user_id", "thread_id"],
                    unique=False,
                )
                batch_op.create_index(
                    "ix_chat_messages_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=False,
                )

    # chat_runs
    if not _column_exists("chat_runs", "cloudbase_uid"):
        run_user_idx_exists = _index_exists("chat_runs", "ix_chat_runs_user_id")
        run_agent_user_thread_mode_idx_exists = _index_exists("chat_runs", "ix_chat_runs_agent_user_thread_mode")
        if dialect == "sqlite":
            with op.batch_alter_table("chat_runs", schema=None) as batch_op:
                if run_user_idx_exists:
                    batch_op.drop_index("ix_chat_runs_user_id")
                if run_agent_user_thread_mode_idx_exists:
                    batch_op.drop_index("ix_chat_runs_agent_user_thread_mode")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

            with op.batch_alter_table("chat_runs", schema=None) as batch_op:
                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_runs_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_runs_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_runs_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=False,
                )
        else:
            with op.batch_alter_table("chat_runs", schema=None) as batch_op:
                if run_user_idx_exists:
                    batch_op.drop_index("ix_chat_runs_user_id")
                if run_agent_user_thread_mode_idx_exists:
                    batch_op.drop_index("ix_chat_runs_agent_user_thread_mode")

                batch_op.alter_column(
                    "user_id",
                    existing_type=sa.String(length=255),
                    new_column_name="cloudbase_uid",
                    existing_nullable=True,
                )

                batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
                batch_op.create_foreign_key(
                    "fk_chat_runs_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                    ondelete="CASCADE",
                )
                batch_op.create_index("ix_chat_runs_user_id", ["user_id"], unique=False)
                batch_op.create_index(
                    "ix_chat_runs_agent_user_thread_mode",
                    ["agent_id", "user_id", "thread_id", "mode"],
                    unique=False,
                )

    # backfill user_id from users.cloudbase_uid
    if dialect == "mysql":
        op.execute(
            sa.text(
                "UPDATE chat_threads ct "
                "JOIN users u ON u.cloudbase_uid = ct.cloudbase_uid "
                "SET ct.user_id = u.id "
                "WHERE ct.cloudbase_uid IS NOT NULL"
            )
        )
        op.execute(
            sa.text(
                "UPDATE chat_messages cm "
                "JOIN users u ON u.cloudbase_uid = cm.cloudbase_uid "
                "SET cm.user_id = u.id "
                "WHERE cm.cloudbase_uid IS NOT NULL"
            )
        )
        op.execute(
            sa.text(
                "UPDATE chat_runs cr "
                "JOIN users u ON u.cloudbase_uid = cr.cloudbase_uid "
                "SET cr.user_id = u.id "
                "WHERE cr.cloudbase_uid IS NOT NULL"
            )
        )
    else:
        if _column_exists("chat_threads", "cloudbase_uid"):
            op.execute(
                sa.text(
                    "UPDATE chat_threads SET user_id = ("
                    "SELECT id FROM users WHERE users.cloudbase_uid = chat_threads.cloudbase_uid"
                    ") WHERE cloudbase_uid IS NOT NULL"
                )
            )
        if _column_exists("chat_messages", "cloudbase_uid"):
            op.execute(
                sa.text(
                    "UPDATE chat_messages SET user_id = ("
                    "SELECT id FROM users WHERE users.cloudbase_uid = chat_messages.cloudbase_uid"
                    ") WHERE cloudbase_uid IS NOT NULL"
                )
            )
        if _column_exists("chat_runs", "cloudbase_uid"):
            op.execute(
                sa.text(
                    "UPDATE chat_runs SET user_id = ("
                    "SELECT id FROM users WHERE users.cloudbase_uid = chat_runs.cloudbase_uid"
                    ") WHERE cloudbase_uid IS NOT NULL"
                )
            )

    # Drop unmapped legacy rows (unowned / missing users).
    op.execute(
        sa.text(
            "DELETE FROM chat_run_events WHERE run_id IN (SELECT id FROM chat_runs WHERE user_id IS NULL)"
        )
    )
    op.execute(sa.text("DELETE FROM chat_runs WHERE user_id IS NULL"))
    op.execute(sa.text("DELETE FROM chat_messages WHERE user_id IS NULL"))
    op.execute(sa.text("DELETE FROM chat_threads WHERE user_id IS NULL"))

    # Enforce NOT NULL on new user_id columns.
    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        batch_op.alter_column("user_id", existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        batch_op.alter_column("user_id", existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table("chat_runs", schema=None) as batch_op:
        batch_op.alter_column("user_id", existing_type=sa.Integer(), nullable=False)


def downgrade() -> None:
    # This downgrade reverts to storing CloudBase uid directly in `user_id`.
    with op.batch_alter_table("chat_runs", schema=None) as batch_op:
        try:
            batch_op.drop_constraint("fk_chat_runs_user_id_users", type_="foreignkey")
        except Exception:
            pass
        if _index_exists("chat_runs", "ix_chat_runs_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_runs_agent_user_thread_mode")
        if _index_exists("chat_runs", "ix_chat_runs_user_id"):
            batch_op.drop_index("ix_chat_runs_user_id")
        if _column_exists("chat_runs", "user_id"):
            batch_op.drop_column("user_id")
        if _column_exists("chat_runs", "cloudbase_uid"):
            batch_op.alter_column(
                "cloudbase_uid",
                existing_type=sa.String(length=255),
                new_column_name="user_id",
                existing_nullable=True,
            )

    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        try:
            batch_op.drop_constraint("fk_chat_messages_user_id_users", type_="foreignkey")
        except Exception:
            pass
        if _index_exists("chat_messages", "ix_chat_messages_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_messages_agent_user_thread_mode")
        if _index_exists("chat_messages", "ix_chat_messages_agent_user_thread"):
            batch_op.drop_index("ix_chat_messages_agent_user_thread")
        if _index_exists("chat_messages", "ix_chat_messages_user_id"):
            batch_op.drop_index("ix_chat_messages_user_id")
        if _column_exists("chat_messages", "user_id"):
            batch_op.drop_column("user_id")
        if _column_exists("chat_messages", "cloudbase_uid"):
            batch_op.alter_column(
                "cloudbase_uid",
                existing_type=sa.String(length=255),
                new_column_name="user_id",
                existing_nullable=True,
            )

    with op.batch_alter_table("chat_threads", schema=None) as batch_op:
        try:
            batch_op.drop_constraint("fk_chat_threads_user_id_users", type_="foreignkey")
        except Exception:
            pass
        if _index_exists("chat_threads", "ix_chat_threads_agent_user_thread_mode"):
            batch_op.drop_index("ix_chat_threads_agent_user_thread_mode")
        if _index_exists("chat_threads", "ix_chat_threads_user_id"):
            batch_op.drop_index("ix_chat_threads_user_id")
        if _column_exists("chat_threads", "user_id"):
            batch_op.drop_column("user_id")
        if _column_exists("chat_threads", "cloudbase_uid"):
            batch_op.alter_column(
                "cloudbase_uid",
                existing_type=sa.String(length=255),
                new_column_name="user_id",
                existing_nullable=True,
            )
