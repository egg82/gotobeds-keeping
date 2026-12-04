"""A save's place: where its player is reading at the counter, one row per save, beside the log and never part of it.
Dropping every row loses nothing the rules know: each save then opens at the start of its current beat."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.create_table(
        "save_places",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("showing", sa.Text, nullable=False),
        sa.Column("place", JSONB, nullable=False))
