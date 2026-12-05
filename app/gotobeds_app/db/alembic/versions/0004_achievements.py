"""Achievements: what an account has earned, across its saves (docs/decisions/account.md, "Achievements belong to the
account, not the save")."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "achievements",
        sa.Column("account_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("achievement", sa.Text, primary_key=True),
        sa.Column("earned_at", sa.DateTime(timezone=True), nullable=False))
