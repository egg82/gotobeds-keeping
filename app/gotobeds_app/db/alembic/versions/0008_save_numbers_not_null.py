"""Every save has a number. A save a build older than 0003 wrote after that migration ran has none: it is numbered
here as the app numbered such saves, per account, oldest first, from the account's counter on, and the counter moves
past them, so no number is given twice. The accounts are held first, so a save made meanwhile waits for its number."""

from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.execute("SELECT id FROM accounts WHERE id IN (SELECT account_id FROM saves WHERE number IS NULL) "
               "ORDER BY id FOR UPDATE")
    op.execute("WITH ranked AS (SELECT id, account_id, row_number() OVER "
               "(PARTITION BY account_id ORDER BY created_at, id) AS n FROM saves WHERE number IS NULL), "
               "numbered AS (UPDATE saves SET number = accounts.next_save_number + ranked.n - 1 FROM ranked "
               "JOIN accounts ON accounts.id = ranked.account_id WHERE saves.id = ranked.id RETURNING saves.account_id) "
               "UPDATE accounts SET next_save_number = next_save_number + counted.n FROM "
               "(SELECT account_id, count(*) AS n FROM numbered GROUP BY account_id) AS counted "
               "WHERE accounts.id = counted.account_id")
    op.alter_column("saves", "number", nullable=False)
