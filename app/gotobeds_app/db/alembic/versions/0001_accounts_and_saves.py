"""Accounts, their sessions and transfer codes, saves and their command logs."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None


def upgrade() -> None:
    ts = sa.DateTime(timezone=True)
    identity = sa.Identity(always=True)
    op.create_table("accounts", sa.Column("id", sa.BigInteger, identity, primary_key=True),
                    sa.Column("created_at", ts, nullable=False))
    op.create_table(
        "sessions", sa.Column("id", sa.BigInteger, identity, primary_key=True),
        sa.Column("account_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.LargeBinary, nullable=False, unique=True),
        sa.Column("created_at", ts, nullable=False))
    op.create_index("ix_sessions_account_id", "sessions", ["account_id"])
    op.create_table(
        "transfer_codes", sa.Column("id", sa.BigInteger, identity, primary_key=True),
        sa.Column("account_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code_hash", sa.LargeBinary, nullable=False, unique=True),
        sa.Column("created_at", ts, nullable=False), sa.Column("expires_at", ts, nullable=False))
    op.create_index("ix_transfer_codes_account_id", "transfer_codes", ["account_id"])
    op.create_index("ix_transfer_codes_expires_at", "transfer_codes", ["expires_at"])
    op.create_table(
        "saves", sa.Column("id", sa.BigInteger, identity, primary_key=True),
        sa.Column("account_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("seed", sa.BigInteger, nullable=False), sa.Column("created_at", ts, nullable=False),
        sa.Column("updated_at", ts, nullable=False), sa.Column("commands", sa.Integer, nullable=False),
        sa.Column("release", sa.Integer, nullable=False))
    op.create_index("saves_account_id_created_at", "saves", ["account_id", "created_at", "id"])
    op.create_table(
        "save_commands",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, primary_key=True), sa.Column("kind", sa.Text, nullable=False),
        sa.Column("payload", JSONB, nullable=False))
