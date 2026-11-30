"""Alembic's environment: migrate.py hands it the connection (already in the advisory-locked transaction)."""

from typing import cast

from alembic import context
from sqlalchemy import Connection

context.configure(connection=cast(Connection, context.config.attributes["connection"]))
with context.begin_transaction():
    context.run_migrations()
