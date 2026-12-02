"""A save's snapshot: the state its log's first `position` commands give under the rules named `rules`, one per save. A
cache beside the log, never the truth: dropping every row loses nothing but time."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.create_table(
        "save_snapshots",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("rules", sa.Text, nullable=False),
        sa.Column("state", JSONB, nullable=False))
