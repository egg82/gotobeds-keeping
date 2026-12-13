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


def test_the_weighing_walks_nine_scenes_and_the_last_repeats() -> None:
    law = library().world().content.assessor
    assert law is not None and [len(s.again) for s in law.stages] == [9, 2, 1]
    for showing in (2, 3, 12, 13):
        n = min(showing - 1, 9)
        says = _shown(WEIGH, 11, (None,) * (showing - 1), (("salt", 1),))
        assert list(says)[0] == f"cobb_again_weigh_{n}_open" and list(says)[1] == f"cobb_again_weigh_{n}_signed"
        assert says[f"cobb_again_weigh_{n}_signed"].endswith("when I next call.") and "do more" in says[f"cobb_again_weigh_{n}_signed"]


@pytest.mark.parametrize("showing", range(2, 11))
def test_each_weighing_again_says_the_item_it_wrote_in_its_closing_line(showing: int) -> None:
    says = _shown(WEIGH, 11, ("sundew",) * (showing - 1), (("sundew", 1),))
    assert says[f"cobb_again_weigh_{min(showing - 1, 9)}_signed_item"].endswith("the law will have me take the sundew when I next call.")


def test_the_found_lines_name_the_same_item_again_or_set_a_new_one_beside_the_last() -> None:
    same = _shown(WEIGH, 11, ("sundew",), (("sundew", 1),))
    assert same["cobb_weigh_same"].startswith("He goes to the sundew first")
    assert same["cobb_weigh_same_said"].startswith("Your ledger did not account for the sundew when I last called")
    new = _shown(WEIGH, 11, ("sundew",), (("camphor", 1),))
    assert new["cobb_weigh_new"].endswith("writes the camphor on his form, in a new column beside the sundew.")
    assert new["cobb_weigh_new_said"].startswith("Last time, the sundew. Today, the camphor.")


def test_the_notice_walks_its_two_scenes_and_the_second_repeats() -> None:
    first = _shown(NOTICE, 18, (None,), (("sundew", 1),))
    assert list(first)[:1] == ["cobb_again_notice_1_door"] and "cobb_again_notice_1_text" in first
    last = _shown(NOTICE, 18, (None, None, None), ())
    assert list(last) == ["cobb_again_notice_2_door", "cobb_again_notice_2_text"]
