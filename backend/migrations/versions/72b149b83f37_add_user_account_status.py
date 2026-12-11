"""Add user account status

Revision ID: 72b149b83f37
Revises: 0e81e5de4e37
Create Date: 2026-12-04 13:40:16.075143

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "72b149b83f37"
down_revision: Union[str, Sequence[str], None] = "0e81e5de4e37"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "account_status",
            sa.String(),
            server_default="active",
            nullable=False
        )
    )

    op.execute(
        """
        UPDATE users
        SET account_status = 'removed'
        WHERE is_active = FALSE
        """
    )

    op.create_check_constraint(
        "account_status",
        "users",
        "account_status IN ('pending', 'active', 'removed')"
    )


def downgrade() -> None:
    op.drop_constraint(
        "account_status",
        "users",
        type_="check"
    )

    op.drop_column("users", "account_status")