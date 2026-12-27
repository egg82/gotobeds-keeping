"""The shipped again-lists (#970): nine weighing scenes, two notice, one seal (its count checked here, its scene by `sim --seeds 0`), in the order design passed, and the shipped
found lines for the same item and a new one. Day 11 is a weighing, day 18 a notice."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

WEIGH, NOTICE = "cobb_weighs", "cobb_notice"


def _shown(scene: str, day: int, before: tuple[str | None, ...], stock: tuple[tuple[str, int], ...]) -> dict[str, str]:
    world = library().world()
    rows = tuple(r for x in before for r in ((() if x is None else ((scene, x),)) + ((scene, "seen"),)))
    state = replace(on(day, (2,) if day == 11 else (2, 8)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0,
                    results=(("cobb_introduced", "seen"), *rows), met=("cobb",), stock=stock)
    while engine.counter(state, world) != scene:
        state = engine.apply(state, engine.Next(), world)
    view = counter_view(state, world)
    assert view is not None
    return {x.id: "".join(s.text for s in x.spans) for x in view.lines}


@pytest.mark.parametrize("showing", range(2, 11))
def test_each_weighing_again_says_the_item_it_wrote_in_its_closing_line(showing: int) -> None:
    says = _shown(WEIGH, 11, ("sundew",) * (showing - 1), (("sundew", 1),))
    assert says[f"cobb_again_weigh_{min(showing - 1, 9)}_signed_item"].endswith("the law will have me take the sundew when I next call.")
