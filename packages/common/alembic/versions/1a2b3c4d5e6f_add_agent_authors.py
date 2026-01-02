"""Add agent authors (many-to-many)

Revision ID: 1a2b3c4d5e6f
Revises: 8ed26de4c359
Create Date: 2026-01-02 00:30:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "1a2b3c4d5e6f"
down_revision: Union[str, Sequence[str], None] = "8ed26de4c359"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agent_authors",
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("agent_id", "user_id"),
    )
    op.create_index("ix_agent_authors_user_id", "agent_authors", ["user_id"], unique=False)

    # Backfill: set initial author to workspace OWNER (best-effort).
    conn = op.get_bind()
    agents = sa.table(
        "agents",
        sa.column("id", sa.Integer()),
        sa.column("workspace_id", sa.Integer()),
    )
    workspace_members = sa.table(
        "workspace_members",
        sa.column("workspace_id", sa.Integer()),
        sa.column("user_id", sa.Integer()),
        sa.column("role", sa.String()),
    )
    agent_authors = sa.table(
        "agent_authors",
        sa.column("agent_id", sa.Integer()),
        sa.column("user_id", sa.Integer()),
        sa.column("created_at", sa.DateTime()),
        sa.column("updated_at", sa.DateTime()),
    )

    # In our schema, Enum(WorkspaceRole) is stored by *name* (OWNER/DEVELOPER/VIEWER).
    owner_role = sa.literal("OWNER")
    now = sa.func.now()
    backfill_select = (
        sa.select(
            agents.c.id.label("agent_id"),
            sa.func.min(workspace_members.c.user_id).label("user_id"),
            now.label("created_at"),
            now.label("updated_at"),
        )
        .select_from(
            agents.join(
                workspace_members,
                agents.c.workspace_id == workspace_members.c.workspace_id,
            )
        )
        .where(workspace_members.c.role == owner_role)
        .group_by(agents.c.id)
    )
    conn.execute(
        agent_authors.insert().from_select(
            ["agent_id", "user_id", "created_at", "updated_at"],
            backfill_select,
        )
    )


def downgrade() -> None:
    op.drop_index("ix_agent_authors_user_id", table_name="agent_authors")
    op.drop_table("agent_authors")

