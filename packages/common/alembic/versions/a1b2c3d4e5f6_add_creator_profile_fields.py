"""add creator profile fields

Revision ID: a1b2c3d4e5f6
Revises: 8ed26de4c359
Create Date: 2026-01-02 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "1a2b3c4d5e6f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("avatar_url", sa.String(length=1024), nullable=True))
        batch_op.add_column(sa.Column("positioning", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("bio", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("expertise_tags", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("external_links", sa.JSON(), nullable=True))

    # Agents table
    with op.batch_alter_table("agents", schema=None) as batch_op:
        batch_op.add_column(sa.Column("is_featured", sa.Boolean(), server_default="0", nullable=False))
        batch_op.add_column(sa.Column("tags", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("example_questions", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("example_dialogue", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("use_count", sa.Integer(), server_default="0", nullable=False))


def downgrade() -> None:
    # Agents table
    with op.batch_alter_table("agents", schema=None) as batch_op:
        batch_op.drop_column("use_count")
        batch_op.drop_column("example_dialogue")
        batch_op.drop_column("example_questions")
        batch_op.drop_column("tags")
        batch_op.drop_column("is_featured")

    # Users table
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("external_links")
        batch_op.drop_column("expertise_tags")
        batch_op.drop_column("bio")
        batch_op.drop_column("positioning")
        batch_op.drop_column("avatar_url")

