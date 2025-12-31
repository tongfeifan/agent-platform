"""Merge heads: chat_threads composite unique + chat runs/events

Revision ID: 0f3a2c1d4e5f
Revises: 3b9f2c6d1a7e, 9b1c8f2a4d7e
Create Date: 2025-12-31 21:40:00.000000

This is a merge revision to resolve multiple Alembic heads so upgrades can target
a single "head".
"""

from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "0f3a2c1d4e5f"
down_revision: Union[str, Sequence[str], None] = ("3b9f2c6d1a7e", "9b1c8f2a4d7e")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema (merge only)."""
    pass


def downgrade() -> None:
    """Downgrade schema (merge only)."""
    pass
