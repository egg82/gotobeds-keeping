"""Rate-limit counts by day: one row per (kind, client hash, UTC day) holding how many tries that day counted, for a
limit too large to keep a row per try (accounts/limits.py)."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.create_table(
        "daily_tries", sa.Column("kind", sa.Text, primary_key=True), sa.Column("who", sa.LargeBinary, primary_key=True),
        sa.Column("day", sa.Date, primary_key=True), sa.Column("n", sa.Integer, nullable=False))
    op.create_index("daily_tries_kind_day", "daily_tries", ["kind", "day"])
