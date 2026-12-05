"""Postgres, the only place SQL lives (docs/engineering/writing-code.md, "Rules from day one"): the tables
(`tables.py`), the engine the app reads and writes through (`engine.py`), the schema's migrations (`migrate.py`, run as
`python -m gotobeds_app.db migrate`), and the typed records each table is read and written as, always in the caller's
transaction. How a request survives a failover: `writable.py`, `failover.py`, `unit.py`."""
