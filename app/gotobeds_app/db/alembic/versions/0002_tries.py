"""Rate-limit tries: one row per counted request, keyed by a hash of the client."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table(
        "tries", sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("kind", sa.Text, nullable=False), sa.Column("who", sa.LargeBinary, nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("tries_kind_who_at", "tries", ["kind", "who", "at"])
    op.create_index("tries_kind_at", "tries", ["kind", "at"])
