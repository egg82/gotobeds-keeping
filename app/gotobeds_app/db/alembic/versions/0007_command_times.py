"""When each command was committed, by the writing build's clock: how long real play takes is measured from it
(tools/play_minutes.py). Rows written before it, or by a build that predates it, stay NULL: their time is unknown."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.add_column("save_commands", sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True))
