"""A remedy set aside is collected (docs/decisions/counter.md, "A promised remedy is set aside, and collected"): its
villager calls back for it in the slot `calls_back` named when it was set aside, so no commission is still set aside
once play has moved past that slot, and none set aside ever lapses."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Slot, State, World, calls_back

from .violation import NOT_COLLECTED, Violation


def _at(day: int, slot: Slot) -> tuple[int, int]:
    return day, list(Slot).index(slot)


def _awake(state: State, due: tuple[int, int]) -> tuple[int, int]:
    """`due`, moved on past a slot the shopkeeper sleeps through: a night's releasing makes the next morning slept through,
    and the villager then calls back in the slot after it."""
    day, i = due
    while state.asleep(day, list(Slot)[i]):
        i += 1
    return day, i


@dataclass
class Collected:
    """Per commission with a remedy set aside, the slot its villager was to call back in, as shown when set aside."""
    due: dict[str, tuple[int, int]] = field(default_factory=lambda: dict[str, tuple[int, int]]())

    def record(self, before: State, after: State, world: World) -> list[Violation]:
        found: list[Violation] = []
        was = {o.visit for o in before.ledger if o.set_aside}
        lapsed = {b for b, r in after.results[len(before.results):] if r == "none"}
        found += [Violation(NOT_COLLECTED, f"{v} lapsed with a remedy set aside") for v in sorted(was & lapsed)]
        for o in after.ledger:
            if o.set_aside and o.visit not in self.due:
                day, slot = calls_back(after, world, o.visit)
                self.due[o.visit] = _at(day, slot)
        now = _at(after.day, after.slot)
        left = {o.visit for o in after.ledger if o.set_aside}
        for visit in self.due:
            self.due[visit] = _awake(after, self.due[visit])
        for visit in sorted(self.due):
            if visit not in left:
                del self.due[visit]
            elif now > self.due[visit]:
                found.append(Violation(NOT_COLLECTED, f"{visit} still set aside on day {after.day} {after.slot.value}, past its call-back"))
                del self.due[visit]
        return found
