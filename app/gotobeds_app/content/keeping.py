"""The ring threading minigame's case as the engine's `Keeping`: the only place the two meet."""

from dataclasses import dataclass

from ..engine import Refused
from ..minigames import ring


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
