"""The herb shelf's cap (docs/decisions/trade.md, "The herb shelf holds eight"): a sourcing with a `cap` brings only
what keeps the held total of the things it brings within the cap.

`clip(sourcing, held)`: its `brings`, in content order, each count cut so the total `held` of its brings plus what it
brings stays within `cap`. The room goes to what is held least first, ties in content order, so no plant is starved by
the others filling the shelf. A shelf already over the cap gets nothing and loses nothing. Without a `cap`, `brings`.
`brought(state, sourcing)`: the same at `state`, what `Source` puts in stock and its offer shows."""

from collections.abc import Callable

from ..content import Sourcing
from ..state import State


def least_first(brings: tuple[tuple[str, int], ...], held: Callable[[str], int]) -> list[tuple[str, int]]:
    return sorted(brings, key=lambda b: held(b[0]))


def clip(sourcing: Sourcing, held: Callable[[str], int]) -> tuple[tuple[str, int], ...]:
    if sourcing.cap is None:
        return sourcing.brings
    room = sourcing.cap - sum(held(x) for x, _ in sourcing.brings)
    got: dict[str, int] = {}
    for x, n in least_first(sourcing.brings, held):
        got[x] = max(0, min(n, room))
        room -= got[x]
    return tuple((x, got[x]) for x, _ in sourcing.brings)


def brought(state: State, sourcing: Sourcing) -> tuple[tuple[str, int], ...]:
    return clip(sourcing, state.held)
