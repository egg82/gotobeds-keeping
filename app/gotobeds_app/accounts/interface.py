"""Accounts and sign-in (docs/systems.md): who is asking. An account is a browser, held by a session cookie, with no
sign-up, password or email; it is made when the player begins their first game. Another browser joins it with a
short transfer code. The implementation is service.py, on Postgres; NullAccounts answers when the app has no database.
Callers hold this interface, never the implementation. The cookie and the Origin check are the HTTP side's."""

from dataclasses import dataclass
from typing import Protocol

CODE_TTL_S = 600
"""A transfer code works for ten minutes, once."""


@dataclass(frozen=True)
class NewAccount:
    account_id: int
    token: str
    """The new session's token, for the cookie: at least 128 bits of randomness, stored only hashed."""


@dataclass(frozen=True)
class NewCode:
    code: str
    """As shown: eight characters from an alphabet without look-alikes, grouped "ABCD-EFGH". Stored only hashed.
    Matching ignores case, spaces and the dash."""
    expires_in_s: int


@dataclass(frozen=True)
class Joined:
    account_id: int
    """The account this browser now belongs to: the code's."""
    moved: int
    """Live saves that moved from the browser's old account into it."""
    token: str | None
    """A new session's token when the browser had no live session (set its cookie); None when its own session moved."""


class AccountError(Exception):
    pass


class BadCode(AccountError):
    """Unknown, expired or already used; the same answer for each, so a guess learns nothing."""


class JoinRefused(AccountError):
    """The two accounts' live saves together would pass saves.interface.MAX_SAVES; nothing changed."""


class AccountsUnavailable(AccountError):
    """No database, or it failed."""


class Accounts(Protocol):
    def create(self) -> NewAccount:
        """A new account with one session."""
        ...

    def who(self, token: str) -> int | None:
        """The account of the session holding `token`; None for an unknown token."""
        ...

    def code(self, account_id: int) -> NewCode:
        """A new transfer code for the account; any earlier unused code of the account stops working."""
        ...

    def join(self, token: str | None, code: str) -> Joined:
        """The browser holding `token` (None: no session) joins the code's account in one transaction: its session now
        names that account, and its old account's live saves move there, keeping their save ids. Joining the account
        the browser is already in uses the code and moves nothing. BadCode; JoinRefused (the code stays unused)."""
        ...


class NullAccounts:
    """No database: who is asking cannot be told, and no account can be made or joined."""

    def create(self) -> NewAccount:
        raise AccountsUnavailable()

    def who(self, token: str) -> int | None:
        raise AccountsUnavailable()

    def code(self, account_id: int) -> NewCode:
        raise AccountsUnavailable()

    def join(self, token: str | None, code: str) -> Joined:
        raise AccountsUnavailable()
