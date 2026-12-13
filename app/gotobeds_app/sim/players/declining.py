"""Turning a promise down at the counter, with the reason a policy had (#990): a player that will not make a promise
returns `Declined` (a decline of the offer) or `PassedBy` (an ordinary customer let go), each naming `why` and the kind
of promise it would have made. The run plays and logs the plain engine command (`plain`) and the readout counts the
reason (`guarantee/lapses.py`), so the engine and the save log never see the sim's reasons."""

from dataclasses import dataclass
from enum import StrEnum

from gotobeds_app.engine import Command, Decline, Next, Open, State


class Why(StrEnum):
    CAPACITY = "capacity"
    """The new promise would leave another promise without a way to its due day (`securing.py`)."""
    NIGHT_WORK = "night_work"
    """A harmless policy never promises a keeping, a calling back or a forgetting (`branches/routes.py`)."""
    YEARS = "years"
    """The promised workings would take the last years, which a policy that never walks will not pay
    (`branches/steer.py`)."""


@dataclass(frozen=True)
class Declined(Decline):
    why: Why
    kind: str
    """What the promise would have owed: `"owes"`, `"works"`, `"calls"`, `"forgets"` or `"releases"`."""


@dataclass(frozen=True)
class PassedBy(Next):
    visit: str
    why: Why
    kind: str


KINDS = ("owes", "works", "calls", "forgets", "releases")


def promised_kind(before: State, after: State, visit: str) -> str:
    """The kind of the promise to `visit` that `after`'s ledger holds and `before`'s does not."""
    def kind(o: Open) -> str:
        return next(k for k in KINDS if getattr(o, k) is not None)
    was = {(o.visit, kind(o)) for o in before.ledger if any(getattr(o, k) is not None for k in KINDS)}
    return next((kind(o) for o in after.ledger if o.visit == visit and any(getattr(o, k) is not None for k in KINDS)
                 and (o.visit, kind(o)) not in was), "-")


def plain(command: Command) -> Command:
    """The engine command a reasoned turning-down stands for; any other command as it is."""
    if isinstance(command, Declined):
        return Decline(command.visit)
    return Next() if isinstance(command, PassedBy) else command
