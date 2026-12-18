"""How each ending closes in the policies' runs (docs/decisions/endings.md, "The ending acknowledges what the player did,
then ends"): from a run's last state, its fixed ending is played on to its end card, and the close's finale and
epilogue lines that came are counted. A readout of how many epilogue lines each ending plays; the one failure is a run
whose ending never reaches its end card (`END_CARD`)."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from gotobeds_app.engine import EndSlot, Next, State, World, apply, card_line, counter, over

from ..violation import END_CARD, Violation

STEPS = 600
"""Commands a fixed ending may take to reach its end card before it is called stuck."""


@dataclass(frozen=True)
class Closed:
    ending: str
    finale: int
    """Finale lines that came."""
    epilogue: int
    """Epilogue (pool) lines that came."""
    card: bool
    """The end card was reached, with a line."""
    scenes: frozenset[str] = frozenset()
    """The close's scenes that came."""


def _groups(world: World) -> tuple[frozenset[str], frozenset[str]]:
    close = None if world.content.endings is None else world.content.endings.close
    if close is None:
        return frozenset(), frozenset()
    return (frozenset(s for g in close.finale for s in g.scenes), frozenset(s for g in close.pool for s in g.scenes))


def close_of(state: State, world: World) -> Closed | None:
    """`state`'s fixed ending played on to its end card; None with no ending fixed."""
    if state.ending is None:
        return None
    finale, pool = _groups(world)
    ending = state.ending.id
    seen: list[str] = []
    for _ in range(STEPS):
        if over(state, world):
            break
        beat = counter(state, world)
        if beat is not None:
            seen.append(beat)
        state = apply(state, EndSlot() if beat is None else Next(), world)
    card = over(state, world) and card_line(state, world) is not None
    return Closed(ending, sum(b in finale for b in seen), sum(b in pool for b in seen), card,
                  (finale | pool) & {*seen, *(b for b, _ in state.results)})


def missed_card(closed: Closed) -> Violation | None:
    return None if closed.card else Violation(END_CARD, f"{closed.ending} never reached its end card")


def shown(closes: Iterable[Closed]) -> Counter[str]:
    """Per scene of the close, the runs that showed it on the way to their end card."""
    return Counter(s for c in closes if c.card for s in c.scenes)


def tally(closes: Iterable[Closed]) -> dict[str, tuple[int, Counter[int], int]]:
    """Per ending: runs, how many runs played each count of epilogue lines, and runs that reached the card."""
    out: dict[str, tuple[int, Counter[int], int]] = {}
    for c in closes:
        runs, counts, cards = out.get(c.ending, (0, Counter[int](), 0))
        counts[c.epilogue] += 1
        out[c.ending] = (runs + 1, counts, cards + c.card)
    return out
