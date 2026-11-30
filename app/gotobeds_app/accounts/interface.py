"""Accounts and sign-in (docs/systems.md): who is asking. An account is a browser, held by a session cookie, with no
sign-up, password or email; it is made when the player begins their first game. Another browser joins it with a
short transfer code. The implementation is service.py, on Postgres; NullAccounts answers when the app has no database.
Callers hold this interface, never the implementation. The cookie and the Origin check are the HTTP side's.

Limits (the numbers are the constants below; limits.py has the mechanism). A client is named by the address the caller
passes: an IPv4 address is one client, an IPv6 address is its /64 (one household holds a whole /64, so a single
address would be no limit), and an IPv4-mapped IPv6 address is that IPv4 address. A client is stored only as a keyed
hash. Each limit counts tries of its own kind in the last WINDOW seconds, up to now: a try made exactly WINDOW
seconds ago no longer counts. Clients do not share a count and the two kinds do not share one. A refused call counts
nothing and changes nothing.

- New accounts: `create` called with a client may make at most ACCOUNTS_PER_CLIENT accounts in any ACCOUNT_WINDOW_S;
  the next is RateLimited("new_account"). An account made counts one try, in the transaction that makes it.
- Code guesses: every `join` called with a client counts one try, before the code is looked at and whatever the code
  is (well formed or not, right or wrong), so a right code is refused too once the limit is reached. At most
  GUESSES_PER_CLIENT in any GUESS_WINDOW_S; the next is RateLimited("code_guess").

Pruning. An account is unused when it was made more than PRUNE_AFTER_S ago (one exactly that old is not yet unused)
and holds no save, no session made within the last PRUNE_AFTER_S and no transfer code that expired within the last
PRUNE_AFTER_S (a session made, or a code expiring, exactly PRUNE_AFTER_S ago still keeps it). Every `create` deletes
unused accounts, with their sessions and codes, in the transaction that makes the new one: at most PRUNE_BATCH of
them, lowest id first, the rest on later calls. A refused `create` deletes nothing. An account that holds a save is
never deleted, and nothing else deletes an account for being unused."""

from dataclasses import dataclass
from typing import Protocol

CODE_TTL_S = 600
"""A transfer code works for ten minutes, once."""

ACCOUNTS_PER_CLIENT = 10
ACCOUNT_WINDOW_S = 3600

GUESSES_PER_CLIENT = 10
GUESS_WINDOW_S = 3600

PRUNE_AFTER_S = 7 * 24 * 3600
PRUNE_BATCH = 100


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


class RateLimited(AccountError):
    """A client is past a limit above; nothing was changed. `.scope` names the limit ("new_account" or "code_guess");
    `.retry_after_s` is whole seconds, at least one, until the client's earliest try still counted leaves its window."""

    def __init__(self, scope: str, retry_after_s: int) -> None:
        super().__init__(scope)
        self.scope = scope
        """Which limit: "new_account" or "code_guess"."""
        self.retry_after_s = retry_after_s
        """Whole seconds, at least one, until the client's earliest try still counted leaves its window: the least wait
        after which the same call would no longer be refused for this limit."""


class Accounts(Protocol):
    def create(self, client: str | None = None) -> NewAccount:
        """A new account with one session, after deleting unused accounts (the module's "Pruning"). `client` is the caller's name for who is
        asking (see above); with None nothing is counted. RateLimited("new_account")."""
        ...

    def who(self, token: str) -> int | None:
        """The account of the session holding `token`; None for an unknown token."""
        ...

    def code(self, account_id: int) -> NewCode:
        """A new transfer code for the account; any earlier unused code of the account stops working."""
        ...

    def join(self, token: str | None, code: str, client: str | None = None) -> Joined:
        """The browser holding `token` (None: no session) joins the code's account in one transaction: its session now
        names that account, and its old account's live saves move there, keeping their save ids. Joining the account
        the browser is already in uses the code and moves nothing. With a `client`, the try is counted first (see
        GUESSES_PER_CLIENT) and stays counted whatever the join then does. RateLimited("code_guess"); BadCode;
        JoinRefused (the code stays unused)."""
        ...


class NullAccounts:
    """No database: who is asking cannot be told, and no account can be made or joined."""

    def create(self, client: str | None = None) -> NewAccount:
        raise AccountsUnavailable()

    def who(self, token: str) -> int | None:
        raise AccountsUnavailable()

    def code(self, account_id: int) -> NewCode:
        raise AccountsUnavailable()

    def join(self, token: str | None, code: str, client: str | None = None) -> Joined:
        raise AccountsUnavailable()
