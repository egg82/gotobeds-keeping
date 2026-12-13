"""Which rare item the weighing writes (#970, amendment B; docs/decisions/marsh.md, "The weighing writes down a rare item"):
the first rare item held, in the weighing's order, that no earlier weighing wrote; when every one held was written before,
the one written most recently. Day 11 is a weighing on the shipped content."""
from dataclasses import replace

from gotobeds_app import engine
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

WEIGH = "cobb_weighs"


def _written(stock: tuple[tuple[str, int], ...], before: tuple[tuple[str, str], ...] = ()) -> str | None:
    """The item the weighing on day 11 writes with `stock` held, after the weighings whose rows `before` records."""
    world = library().world()
    state = replace(on(11, (2,)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0,
                    results=(("cobb_introduced", "seen"), *before), met=("cobb",), stock=stock)
    while engine.counter(state, world) != WEIGH:
        state = engine.apply(state, engine.Next(), world)
    after = engine.apply(state, engine.Next(), world)
    rows = [r for r in after.results[len(state.results):] if r[0] == WEIGH]
    assert rows[-1] == (WEIGH, "seen")
    return rows[0][1] if len(rows) == 2 else None


def _weighed(*items: str | None) -> tuple[tuple[str, str], ...]:
    """The rows of earlier weighings, one per item (None: it wrote nothing)."""
    return tuple(r for x in items for r in ((() if x is None else ((WEIGH, x),)) + ((WEIGH, "seen"),)))


def test_the_order_runs_sundew_horse_chestnut_spirits_camphor() -> None:
    every = (("camphor", 1), ("spirits", 1), ("horse_chestnut", 1), ("sundew", 1))
    assert _written(every) == "sundew"
    assert _written(every[:3]) == "horse_chestnut"
    assert _written(every[:2]) == "spirits"
    assert _written(every[:1]) == "camphor"


def test_an_item_written_before_gives_way_to_one_never_written() -> None:
    held = (("sundew", 2), ("camphor", 1))
    assert _written(held, _weighed("sundew")) == "camphor"
    assert _written(held, _weighed("camphor", None)) == "sundew"


def test_when_every_held_item_was_written_the_latest_written_is_written_again() -> None:
    held = (("sundew", 1), ("spirits", 1))
    assert _written(held, _weighed("spirits", "sundew")) == "sundew"
    assert _written(held, _weighed("sundew", "spirits")) == "spirits"
    assert _written(held, _weighed("spirits", "camphor", "sundew", "camphor")) == "sundew"


def test_nothing_rare_held_writes_nothing() -> None:
    assert _written((("salt", 2),), _weighed("sundew")) is None
