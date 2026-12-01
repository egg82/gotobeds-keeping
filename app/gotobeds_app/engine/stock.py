"""What the shop holds (docs/systems.md, "Supply calendar"): ingredients and counter remedies counted by id on
`State.stock`. Day one holds each one's `on_hand`; trades, serves and making move it, only through `take` and `put`."""

from dataclasses import replace

from .content import Content
from .errors import Refused
from .state import State

Stock = tuple[tuple[str, int], ...]


def _pack(counts: dict[str, int]) -> Stock:
    return tuple(sorted((k, n) for k, n in counts.items() if n > 0))


def opening(content: Content) -> Stock:
    """Day one's stock: every ingredient's and counter remedy's `on_hand`."""
    return _pack({x.id: x.on_hand for x in (*content.ingredients, *content.remedies)})


def take(state: State, items: tuple[tuple[str, int], ...]) -> State:
    """`state` with each (id, count) taken from stock; Refused("not_in_stock") when any is held fewer times."""
    counts = dict(state.stock)
    for item, n in items:
        if counts.get(item, 0) < n:
            raise Refused("not_in_stock")
        counts[item] -= n
    return replace(state, stock=_pack(counts))


def put(state: State, items: tuple[tuple[str, int], ...]) -> State:
    """`state` with each (id, count) added to stock."""
    counts = dict(state.stock)
    for item, n in items:
        counts[item] = counts.get(item, 0) + n
    return replace(state, stock=_pack(counts))
