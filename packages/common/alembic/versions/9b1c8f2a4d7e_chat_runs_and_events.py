"""chat runs and events

Revision ID: 9b1c8f2a4d7e
Revises: 8d7f531e381f
Create Date: 2025-12-30 23:40:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9b1c8f2a4d7e"
down_revision: Union[str, Sequence[str], None] = "8d7f531e381f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "chat_runs",
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("thread_id", sa.String(length=255), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("user_message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_chat_runs_id"), "chat_runs", ["id"], unique=False)
    op.create_index(op.f("ix_chat_runs_agent_id"), "chat_runs", ["agent_id"], unique=False)
    op.create_index(op.f("ix_chat_runs_thread_id"), "chat_runs", ["thread_id"], unique=False)
    op.create_index(op.f("ix_chat_runs_mode"), "chat_runs", ["mode"], unique=False)
    op.create_index(op.f("ix_chat_runs_status"), "chat_runs", ["status"], unique=False)
    op.create_index(
        "ix_chat_runs_agent_thread_mode",
        "chat_runs",
        ["agent_id", "thread_id", "mode"],
        unique=False,
    )

    op.create_table(
        "chat_run_events",
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["chat_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_chat_run_events_id"), "chat_run_events", ["id"], unique=False)
    op.create_index(op.f("ix_chat_run_events_run_id"), "chat_run_events", ["run_id"], unique=False)
    op.create_index(
        "ix_chat_run_events_run_id_id",
        "chat_run_events",
        ["run_id", "id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_chat_run_events_run_id_id", table_name="chat_run_events")
    op.drop_index(op.f("ix_chat_run_events_run_id"), table_name="chat_run_events")
    op.drop_index(op.f("ix_chat_run_events_id"), table_name="chat_run_events")
    op.drop_table("chat_run_events")

    op.drop_index("ix_chat_runs_agent_thread_mode", table_name="chat_runs")
    op.drop_index(op.f("ix_chat_runs_status"), table_name="chat_runs")
    op.drop_index(op.f("ix_chat_runs_mode"), table_name="chat_runs")
    op.drop_index(op.f("ix_chat_runs_thread_id"), table_name="chat_runs")
    op.drop_index(op.f("ix_chat_runs_agent_id"), table_name="chat_runs")
    op.drop_index(op.f("ix_chat_runs_id"), table_name="chat_runs")
    op.drop_table("chat_runs")

