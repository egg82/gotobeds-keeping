"""A save's checkpoint: the state its log's first `position` commands gave, stored at the state's `format` by the build
of release `release` whose package digest is `rules`, one per save. Unlike a snapshot it is read by every later build,
whatever its digest, so new rules take over from where the player left off. Only a command writes it, and only forward.

Each save whose snapshot stands at its log's end and has format 1's fields (the stored form when checkpoints began)
starts with that snapshot as its checkpoint, at format 1 and the release that last wrote the save. A snapshot an older
build wrote in an older form is left out: that save has no checkpoint until its next command, and a read replays its
log as before."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0011"
down_revision = "0010"

FORMAT_1_FIELDS = (
    "asked", "bar_introduced", "beat", "clues", "coming", "day", "diagnosed", "draws", "earned_name", "ending",
    "forgot_ebba", "forgotten", "gender", "hours_left", "introduced", "introducing", "kept_label", "last_made", "learned",
    "ledger", "made", "met", "name", "next_up", "passed", "released", "results", "returned", "seed", "slept", "slot",
    "stock", "terms", "tried", "trust", "turn", "used", "wall", "wants", "wants_passed", "workings")


def upgrade() -> None:
    op.create_table(
        "save_checkpoints",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("format", sa.Integer, nullable=False),
        sa.Column("rules", sa.Text, nullable=False),
        sa.Column("release", sa.Integer, nullable=False),
        sa.Column("state", JSONB, nullable=False))
    op.execute(sa.text(
        "INSERT INTO save_checkpoints (save_id, position, format, rules, release, state) "
        "SELECT s.save_id, s.position, 1, s.rules, saves.release, s.state FROM save_snapshots s "
        "JOIN saves ON saves.id = s.save_id WHERE s.position = saves.commands "
        "AND s.state ?& CAST(:fields AS text[]) AND (SELECT count(*) FROM jsonb_object_keys(s.state)) = :count")
        .bindparams(fields=list(FORMAT_1_FIELDS), count=len(FORMAT_1_FIELDS)))
