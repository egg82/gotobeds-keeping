"""Commissions settled with nothing, split by whose doing (#1004): let go by the run's own choice, a `LetItGo` it issued
(`players/letting_go.py`), or lapsed; a commission never diagnosed (an offer never taken, nothing promised) is counted
on its own, as is a keeping that gave way on the wall (`State.released`, `"lapsed"`). Per season, with the first day the
run let one go; beside them, the promises the run turned down at the counter, by the reason its player gave
(`players/declining.py`), the week and the kind of promise: a readout, never a failure."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import Command, LetItGo, State, World

from ..players.declining import Declined, PassedBy

NOTHING = ("none", "let_go")
"""The results of a commission settled with nothing: lapsed, or an ordinary customer's promise let go (docs/decisions/counter.md,
"An ordinary customer let down is echoed"); a patron's let go records `"none"`."""


@dataclass
class Lapses:
    let_go: Counter[str] = field(default_factory=Counter[str])
    """Per season, commissions the run let go."""
    lapsed: Counter[str] = field(default_factory=Counter[str])
    """Per season, promises that ran out unserved without the run letting them go."""
    undiagnosed: Counter[str] = field(default_factory=Counter[str])
    """Per season, commissions that ran out with nothing promised: offers never taken."""
    gave_way: Counter[str] = field(default_factory=Counter[str])
    """Per season, keepings left slack past their last day."""
    declined: Counter[tuple[str, int, str]] = field(default_factory=Counter[tuple[str, int, str]])
    """Per (reason, week, kind of promise), promises turned down at the counter."""
    first_let_go: int | None = None
    """The first day the run let one go; None when it never did."""

    def decline(self, before: State, world: World, chosen: Command | None) -> None:
        if isinstance(chosen, Declined | PassedBy):
            self.declined[chosen.why.value, (before.day - 1) // 7 + 1, chosen.kind] += 1

    def record(self, before: State, after: State, world: World, command: Command) -> None:
        chosen = command.visit if isinstance(command, LetItGo) else None
        season = world.calendar.facts(before.day).season or "-"
        promised = {o.visit for o in before.ledger if o.promised}
        self.gave_way[season] += sum(how == "lapsed" for _, how in after.released[len(before.released):])
        for beat, result in after.results[len(before.results):]:
            if result not in NOTHING:
                continue
            if beat not in promised:
                self.undiagnosed[season] += 1
            elif beat == chosen:
                self.let_go[season] += 1
                self.first_let_go = before.day if self.first_let_go is None else self.first_let_go
            else:
                self.lapsed[season] += 1
