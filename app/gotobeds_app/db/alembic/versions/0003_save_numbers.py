"""A save's number within its account, and the counter that hands the next one out."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column("accounts", sa.Column("next_save_number", sa.Integer, nullable=False, server_default="1"))
    op.add_column("saves", sa.Column("number", sa.Integer, nullable=True))
    op.execute("UPDATE saves SET number = ranked.n FROM (SELECT id, row_number() OVER "
               "(PARTITION BY account_id ORDER BY created_at, id) AS n FROM saves) AS ranked WHERE saves.id = ranked.id")
    op.execute("UPDATE accounts SET next_save_number = counted.n + 1 FROM (SELECT account_id, count(*) AS n FROM saves "
               "GROUP BY account_id) AS counted WHERE accounts.id = counted.account_id")
    op.create_index("saves_account_id_number", "saves", ["account_id", "number"], unique=True)
