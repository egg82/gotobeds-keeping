"""Whether the account has seen each jar on the shelf since it was lit, so a newly lit one can be marked until then."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.add_column("achievements", sa.Column("seen", sa.Boolean, nullable=False, server_default=sa.false()))
