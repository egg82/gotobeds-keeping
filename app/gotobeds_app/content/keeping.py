"""The ring minigames' cases as the engine's `Keeping` (a threading) and `Release` (an unthreading): the only place the
two meet."""

from dataclasses import dataclass
from functools import cache

from ..engine import Refused, Released
from ..minigames import ring
from ..minigames.ring import unthread
from .unthreadings import hanging


@dataclass(frozen=True)
class RingKeeping:
    case: ring.Case

    def tie(self, charms: tuple[str, ...]) -> str:
        """The held ring's `outcome` id. The minigame's refusal codes pass through as the engine's; a ring that does
        not hold is refused `slack`, so it costs nothing."""
        try:
            plan = ring.start(self.case)
            for at, charm in enumerate(charms):
                plan = ring.place(self.case, plan, charm, at)
            result = ring.commit(self.case, plan)
        except ring.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused("slack")
        return result.outcome


@dataclass(frozen=True)
class RingRelease:
    ring: str
    case: unthread.Case

    @property
    def outcome(self) -> str:
        return self.case.outcome

    def one_tap(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> bool:
        """The releasing plays in one tap from the ring as it hangs (`unthread.one_tap`)."""
        return _one_tap(self.case, off, settled) is not None

    def takes_off(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> tuple[str, ...]:
        """The charms a one-tap releasing takes off, which `unthread` with no charms takes; empty when it does not play in
        one tap."""
        return _one_tap(self.case, off, settled) or ()

    def unthread(self, charms: tuple[str, ...], off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> Released:
        """The releasing done on the ring as it hangs (`unthreadings.hanging`): its `outcome` id, whether it is partial
        and the subjects it leaves freed. No charms, on a releasing that plays in one tap, take off its one winning
        set. The minigame's refusal codes pass through as the engine's; a plan that does not release is refused
        `unreleased`, so it costs nothing."""
        case = hanging(self.case, off, settled)
        charms = charms or _one_tap(self.case, off, settled) or ()
        try:
            plan = unthread.start(case)
            for charm in charms:
                plan = unthread.take(case, plan, charm)
            result = unthread.commit(case, plan)
        except unthread.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused("unreleased")
        return Released(result.outcome, result.partial, case.frees, plan.taken)


@cache  # the back room lists it on every state the releasing is owed in
def _one_tap(case: unthread.Case, off: tuple[str, ...], settled: tuple[str, ...]) -> tuple[str, ...] | None:
    return unthread.one_tap(hanging(case, off, settled))
