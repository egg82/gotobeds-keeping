"""The ring minigames' cases as the engine's `Keeping` (a threading) and `Release` (an unthreading): the only place the
two meet."""

from dataclasses import dataclass

from ..engine import Refused, Released
from ..minigames import ring
from ..minigames.ring import unthread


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

    def unthread(self, charms: tuple[str, ...]) -> Released:
        """The releasing done: its `outcome` id and whether it is partial. The minigame's refusal codes pass through as
        the engine's; a plan that does not release is refused `unreleased`, so it costs nothing."""
        try:
            plan = unthread.start(self.case)
            for charm in charms:
                plan = unthread.take(self.case, plan, charm)
            result = unthread.commit(self.case, plan)
        except unthread.Refused as refused:
            raise Refused(refused.reason) from None
        if result.outcome is None:
            raise Refused("unreleased")
        return Released(result.outcome, result.partial)
