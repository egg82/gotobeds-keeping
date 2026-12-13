"""The shipped herb bed under its cap of eight, on a planted shelf: a shop that pays its sage and bog myrtle to the cart
every day and tends the bed after still holds angelica, which no lot takes. The control swaps in content-order
clipping, and angelica is starved: the shelf fills with what comes before it in the bed's list."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app.engine import Slot, Source, State, World, apply, new_game
from gotobeds_app.engine.supply import cap

from tests.sim_contract.lib import library

PLANTED = {"valerian": 2, "sage": 2, "comfrey": 2, "bog_myrtle": 2, "angelica": 0}


def _fortnight(world: World) -> State:
    """Fourteen afternoons of paying one sage and one bog myrtle away, then tending the bed."""
    state = replace(new_game(1, world), day=3, slot=Slot.AFTERNOON, hours_left=4)
    state = replace(state, stock=tuple(sorted({**dict(state.stock), **PLANTED}.items())))
    for _ in range(14):
        paid = {**dict(state.stock), "sage": max(0, state.held("sage") - 1), "bog_myrtle": max(0, state.held("bog_myrtle") - 1)}
        state = apply(replace(state, stock=tuple(sorted(paid.items())), hours_left=4), Source("herb_bed"), world)
    return state


def _bed_total(state: State, world: World) -> int:
    bed = next(s for s in world.content.sourcing if s.id == "herb_bed")
    return sum(state.held(x) for x, _ in bed.brings)


def test_the_shipped_bed_caps_the_shelf_at_eight() -> None:
    world = library().world()
    assert next(s for s in world.content.sourcing if s.id == "herb_bed").cap == 8
    assert _bed_total(_fortnight(world), world) == 8


def test_angelica_is_not_starved_under_the_cap() -> None:
    world = library().world()
    assert _fortnight(world).held("angelica") >= 1


def test_content_order_clipping_would_starve_angelica(monkeypatch: pytest.MonkeyPatch) -> None:
    def content_order(brings: tuple[tuple[str, int], ...], held: Callable[[str], int]) -> list[tuple[str, int]]:
        return list(brings)
    monkeypatch.setattr(cap, "least_first", content_order)
    world = library().world()
    after = _fortnight(world)
    assert after.held("angelica") == 0 and _bed_total(after, world) == 8
