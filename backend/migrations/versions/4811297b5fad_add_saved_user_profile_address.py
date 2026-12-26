
"""add saved user profile address

Revision ID: 4811297b5fad
Revises: b5ad6a88d8eb
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4811297b5fad"
down_revision: Union[str, Sequence[str], None] = "b5ad6a88d8eb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("address", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("address_lat", sa.Float(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("address_lng", sa.Float(), nullable=True),
    )

    # Backfill existing users before enforcing NOT NULL.
    op.execute("UPDATE users SET budget = 500 WHERE budget IS NULL")

    op.alter_column(
        "users",
        "budget",
        existing_type=sa.INTEGER(),
        nullable=False,
        server_default=sa.text("500"),
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "budget",
        existing_type=sa.INTEGER(),
        nullable=True,
        server_default=None,
    )

    op.drop_column("users", "address_lng")
    op.drop_column("users", "address_lat")
    op.drop_column("users", "address")
