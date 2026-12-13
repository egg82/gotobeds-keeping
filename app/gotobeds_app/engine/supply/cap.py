"""The herb shelf's cap (docs/decisions/trade.md, "The herb shelf holds a few of each plant"): a sourcing with a `cap`
brings each thing only up to the cap less what is held of it.

`clip(sourcing, held)`: its `brings`, in content order, each count cut so `held` of that thing plus what it brings stays
within `cap`; what one thing holds never takes room from another. A thing already over the cap gets nothing and loses
nothing. Without a `cap`, `brings`.
`brought(state, sourcing)`: the same at `state`, what `Source` puts in stock and its offer shows.
`past_cap(content, inputs)`: each (ingredient, count) of `inputs` that asks more than the shop can ever hold of it, as
(ingredient, count, most): every way it comes in is a capped sourcing (no uncapped sourcing, no trade's goods), and
`most` is the largest of their caps. A binding past the cap can never be sourced, however long its window."""

from collections.abc import Callable, Iterable

from ..content import Content, Sourcing
from ..state import State


def clip(sourcing: Sourcing, held: Callable[[str], int]) -> tuple[tuple[str, int], ...]:
    cap = sourcing.cap
    if cap is None:
        return sourcing.brings
    return tuple((x, max(0, min(n, cap - held(x)))) for x, n in sourcing.brings)


def brought(state: State, sourcing: Sourcing) -> tuple[tuple[str, int], ...]:
    return clip(sourcing, state.held)


def _most(content: Content, item: str) -> int | None:
    caps = [s.cap for s in content.sourcing if any(x == item for x, _ in s.brings)]
    traded = any(item in v.offers for v in content.visits if v.kind == "trade")
    return None if not caps or traded or None in caps else max(c for c in caps if c is not None)


def past_cap(content: Content, inputs: Iterable[tuple[str, int]]) -> tuple[tuple[str, int, int], ...]:
    return tuple((x, n, most) for x, n in inputs if (most := _most(content, x)) is not None and n > most)
