"""The tables, as SQLAlchemy Core sees them. The schema itself changes only by an Alembic revision (alembic/versions),
expand-then-contract: the build already running must still work on the new schema. Wall times are the caller's clock."""

from sqlalchemy import BigInteger, Boolean, Column, Date, DateTime, ForeignKey, Identity, Index, Integer, LargeBinary, MetaData, Table, Text, false
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()

accounts = Table(
    "accounts", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("next_save_number", Integer, nullable=False, server_default="1"),
)

sessions = Table(
    "sessions", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("token_hash", LargeBinary, nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

transfer_codes = Table(
    "transfer_codes", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("code_hash", LargeBinary, nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False, index=True),
)

saves = Table(
    "saves", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("seed", BigInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("commands", Integer, nullable=False),
    Column("release", Integer, nullable=False),
    Column("number", Integer, nullable=False),
    Index("saves_account_id_created_at", "account_id", "created_at", "id"),
    Index("saves_account_id_number", "account_id", "number", unique=True),
)

tries = Table(
    "tries", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("kind", Text, nullable=False),
    Column("who", LargeBinary, nullable=False),
    Column("at", DateTime(timezone=True), nullable=False),
    Index("tries_kind_who_at", "kind", "who", "at"),
    Index("tries_kind_at", "kind", "at"),
)

daily_tries = Table(
    "daily_tries", metadata,
    Column("kind", Text, primary_key=True),
    Column("who", LargeBinary, primary_key=True),
    Column("day", Date, primary_key=True),
    Column("n", Integer, nullable=False),
    Index("daily_tries_kind_day", "kind", "day"),
)

save_commands = Table(
    "save_commands", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("position", Integer, primary_key=True),
    Column("kind", Text, nullable=False),
    Column("payload", JSONB, nullable=False),
    Column("committed_at", DateTime(timezone=True), nullable=True),  # NULL: written before the column, time unknown
)

save_snapshots = Table(
    "save_snapshots", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("position", Integer, nullable=False),
    Column("rules", Text, nullable=False),
    Column("state", JSONB, nullable=False),
)

save_checkpoints = Table(
    "save_checkpoints", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("position", Integer, nullable=False),
    Column("format", Integer, nullable=False),
    Column("rules", Text, nullable=False),
    Column("release", Integer, nullable=False),
    Column("state", JSONB, nullable=False),
)

save_places = Table(
    "save_places", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("position", Integer, nullable=False),
    Column("showing", Text, nullable=False),
    Column("place", JSONB, nullable=False),
)

achievements = Table(
    "achievements", metadata,
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
    Column("achievement", Text, primary_key=True),
    Column("earned_at", DateTime(timezone=True), nullable=False),
    Column("seen", Boolean, nullable=False, server_default=false()),
)
