"""The herb shelf's cap (docs/decisions/trade.md, "The herb shelf holds a few of each plant"): a sourcing with a `cap`
brings each thing only up to the cap less what is held of it.

`clip(sourcing, held)`: its `brings`, in content order, each count cut so `held` of that thing plus what it brings stays
within `cap`; what one thing holds never takes room from another. A thing already over the cap gets nothing and loses
nothing. Without a `cap`, `brings`.
`brought(state, sourcing)`: the same at `state`, what `Source` puts in stock and its offer shows."""

from collections.abc import Callable

from ..content import Sourcing
from ..state import State


def clip(sourcing: Sourcing, held: Callable[[str], int]) -> tuple[tuple[str, int], ...]:
    cap = sourcing.cap
    if cap is None:
        return sourcing.brings
    return tuple((x, max(0, min(n, cap - held(x)))) for x, n in sourcing.brings)


def brought(state: State, sourcing: Sourcing) -> tuple[tuple[str, int], ...]:
    return clip(sourcing, state.held)
