"""Accounts and sign-in (docs/systems.md): who is asking. An account is a browser, held by a session cookie, with no
sign-up, password or email; it is made when the player begins their first game. Another browser joins it with a
short transfer code. The implementation is service.py, on Postgres; NullAccounts answers when the app has no database.
Callers hold this interface, never the implementation. The cookie and the Origin check are the HTTP side's.

Limits (the numbers are the constants below; limits.py has the mechanism). A client is named by the address the caller
passes: an IPv4 address is one client, an IPv6 address is its /64 (one household holds a whole /64, so a single
address would be no limit), and an IPv4-mapped IPv6 address is that IPv4 address. A client is stored only as a keyed
hash. Each limit counts tries of its own kind in the last WINDOW seconds, up to now: a try made exactly WINDOW
seconds ago no longer counts. Clients do not share a count and no two kinds share one. A refused call counts
nothing and changes nothing.

- New accounts: `create` called with a client may make at most ACCOUNTS_PER_CLIENT accounts in any ACCOUNT_WINDOW_S;
  the next is RateLimited("new_account"). An account made counts one try, in the transaction that makes it.
- Code guesses: every `join` called with a client counts one try, before the code is looked at and whatever the code
  is (well formed or not, right or wrong), so a right code is refused too once the limit is reached. At most
  GUESSES_PER_CLIENT in any GUESS_WINDOW_S; the next is RateLimited("code_guess"). `preview` counts the same try: it
  is a guess at a code like any other, so it cannot be used to test codes for free.
- New codes: an account may make at most CODES_PER_ACCOUNT in any CODE_WINDOW_S, counted under the account, not the
  client; the next is RateLimited("code_made"). A refused `code` leaves the account's live code working.
- Commands: every command appended under a client's `command_count` counts one try, whichever of the client's accounts
  and saves it is for, in the append's own transaction. At most COMMANDS_PER_CLIENT in one UTC day (a day, not a
  rolling window: the count starts again at midnight UTC); the next is RateLimited("command"), the append writes
  nothing and the refused try is not counted. It bounds the command rows one client can store, since nothing prunes a
  save (the number against measured play: docs/engineering.md, "Replay cost").

Pruning. An account is unused when it was made more than PRUNE_AFTER_S ago (one exactly that old is not yet unused)
and holds no save, no achievement, no session made within the last PRUNE_AFTER_S and no transfer code that expired within the last
PRUNE_AFTER_S (a session made, or a code expiring, exactly PRUNE_AFTER_S ago still keeps it). Every `create` deletes
unused accounts, with their sessions and codes, in the transaction that makes the new one: at most PRUNE_BATCH of
them, lowest id first, the rest on later calls. A refused `create` deletes nothing. An account that holds a save or
an achievement is never deleted, and nothing else deletes an account for being unused."""

from dataclasses import dataclass
from typing import Protocol

from ..saves.interface import Count

CODE_TTL_S = 600
"""A transfer code works for ten minutes, once."""

ACCOUNTS_PER_CLIENT = 10
ACCOUNT_WINDOW_S = 3600

GUESSES_PER_CLIENT = 10
GUESS_WINDOW_S = 3600

CODES_PER_ACCOUNT = 10
CODE_WINDOW_S = 3600

COMMANDS_PER_CLIENT = 5000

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
class JoinPreview:
    """What `join` with the same arguments would do, without doing it."""

    here: int | None
    """The browser's own account, whose live saves would move; None when it has no live session."""
    there: int
    """The code's account, which the browser would belong to."""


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
    """A client is past a limit above; nothing was changed. `.scope` names the limit ("new_account", "code_guess",
    "code_made" or "command"); `.retry_after_s` is whole seconds, at least one, until the client's earliest try still
    counted leaves its window, or for "command" until the UTC day ends."""

    def __init__(self, scope: str, retry_after_s: int) -> None:
        super().__init__(scope)
        self.scope = scope
        """Which limit: "new_account", "code_guess", "code_made" or "command"."""
        self.retry_after_s = retry_after_s
        """Whole seconds, at least one, until the client's earliest try still counted leaves its window (for "command",
        until the UTC day ends): the least wait after which the same call would no longer be refused for this limit."""


class Accounts(Protocol):
    def create(self, client: str | None = None) -> NewAccount:
        """A new account with one session, after deleting unused accounts (the module's "Pruning"). `client` is the caller's name for who is
        asking (see above); with None nothing is counted. RateLimited("new_account")."""
        ...

    def who(self, token: str) -> int | None:
        """The account of the session holding `token`; None for an unknown token."""
        ...

    def code(self, account_id: int) -> NewCode:
        """A new transfer code for the account; any earlier unused code of the account stops working, so an account has
        one live code. RateLimited("code_made")."""
        ...

    def join(self, token: str | None, code: str, client: str | None = None) -> Joined:
        """The browser holding `token` (None: no session) joins the code's account in one transaction: its session now
        names that account, its old account's live saves move there, keeping their save ids, and the code's account gains
        every achievement the old one held. Joining the account
        the browser is already in uses the code and moves nothing. With a `client`, the try is counted first (see
        GUESSES_PER_CLIENT) and stays counted whatever the join then does. RateLimited("code_guess"); BadCode;
        JoinRefused (the code stays unused)."""
        ...

    def preview(self, token: str | None, code: str, client: str | None = None) -> JoinPreview:
        """`join`'s checks and nothing else: changes nothing and does not use the code, so the same code still joins.
        The same answers as `join` for the same arguments: RateLimited("code_guess") (the try is counted, see above);
        BadCode; JoinRefused (the two accounts' live saves together would pass the cap). Joining the account the
        browser is already in is allowed and has `here == there`."""
        ...

    def command_count(self, client: str) -> Count:
        """The count `Saves.append` runs for a command `client` sends (see COMMANDS_PER_CLIENT): it raises
        RateLimited("command") past the limit, so the append writes nothing and the try is taken back."""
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

    def preview(self, token: str | None, code: str, client: str | None = None) -> JoinPreview:
        raise AccountsUnavailable()

    def command_count(self, client: str) -> Count:
        raise AccountsUnavailable()
