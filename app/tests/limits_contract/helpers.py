"""Shared moves for the limits contract tests."""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from gotobeds_app.accounts.interface import (ACCOUNT_WINDOW_S, ACCOUNTS_PER_CLIENT, GUESS_WINDOW_S,
                                             GUESSES_PER_CLIENT, Accounts, BadCode)

NOPE = "ZZZZ-ZZZZ"


@dataclass(frozen=True)
class Kind:
    name: str
    n: int
    window: int
    act: Callable[[Accounts, str], None]


def _create(acc: Accounts, client: str) -> None:
    acc.create(client)


def _guess(acc: Accounts, client: str) -> None:
    try:
        acc.join(None, NOPE, client)
    except BadCode:
        pass


CREATE = Kind("new_account", ACCOUNTS_PER_CLIENT, ACCOUNT_WINDOW_S, _create)
GUESS = Kind("code_guess", GUESSES_PER_CLIENT, GUESS_WINDOW_S, _guess)
KINDS = [CREATE, GUESS]
OTHER = {"new_account": GUESS, "code_guess": CREATE}


def fill(acc: Accounts, kind: Kind, client: str, times: int | None = None) -> None:
    for _ in range(kind.n if times is None else times):
        kind.act(acc, client)


def tables(url: str) -> list[str]:
    with psycopg.connect(url) as conn:
        rows = conn.execute("select table_name from information_schema.tables where table_schema = 'public' "
                            "and table_type = 'BASE TABLE' order by 1").fetchall()
    return [r[0] for r in rows]


def snapshot(url: str) -> dict[str, tuple[int, str]]:
    """Per table: row count and a digest of every row, so any change to any table shows."""
    out: dict[str, tuple[int, str]] = {}
    with psycopg.connect(url) as conn:
        for t in tables(url):
            query = sql.SQL("select count(*), md5(coalesce(string_agg(x::text, ',' order by x::text), '')) "
                            "from {} x").format(sql.Identifier(t))
            row: Any = conn.execute(query).fetchone()
            out[t] = (row[0], row[1])
    return out


def stored_text(url: str) -> list[str]:
    """Every value of every column of every table as text, and bytea values also as their ASCII-hex spelling."""
    out: list[str] = []
    with psycopg.connect(url) as conn:
        for t in tables(url):
            query = sql.SQL("select x::text from {} x").format(sql.Identifier(t))
            out.extend(str(r[0]) for r in conn.execute(query).fetchall())
    return out
