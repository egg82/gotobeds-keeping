"""Lettice's two cups in the close, on either offer (docs/decisions/endings.md, "The ending acknowledges what the player
did, then ends"): the second offer's answer stands in the first offer's beat, so the close's scenes keyed on it already
read both; exactly one scene of an ending's own family holds for each way the cups went, and the close plays that one."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Reached, close_chosen
from gotobeds_app.engine.passing.beat_state import holds, when_of
from tests.ending_contract.shipped_walk import kit_ring, overriding, shipped_world, walk

FAMILIES = [("nine_nights", "patron", "lettice", "close_cups_door_nine_nights"),
            ("honest_prices", "patron", "lettice", "close_cups_door_honest_prices"),
            ("something_new", "patron", "lettice", "close_cups_door_something_new"),
            ("the_broker", "mix", None, "close_cups_home"),
            ("boots_that_fit", "mix", None, "close_cups_away"),
            ("into_the_marsh", "marsh", None, "close_cups_marsh")]
WAYS = [("kept", (("lettice_offers_cups", "cups_kept"),)),
        ("returned", (("lettice_offers_cups", "cups_returned"),)),
        ("kept_again", (("lettice_offers_cups", "left"), ("lettice_cups_again", "cups_kept"))),
        ("returned_again", (("lettice_offers_cups", "left"), ("lettice_cups_again", "cups_returned")))]


def _expected(family: str, way: str) -> str:
    """The home family says what Lettice herself says, so a second refusal has her own scene there; the others name the
    cups on the shelf or behind the bar, which reads the same on both offers."""
    if family == "close_cups_home":
        return "close_cups_home_kept" if way == "kept_again" else f"close_cups_home_{way}"
    return f"{family}_returned" if way == "returned_again" else f"{family}_{way}"


@pytest.mark.parametrize(("way", "results"), WAYS)
@pytest.mark.parametrize(("ending", "kind", "door", "family"), FAMILIES)
def test_one_scene_of_the_family_holds_for_each_way_the_cups_went_and_the_close_plays_it(
        ending: str, kind: str, door: str | None, family: str, way: str, results: tuple[tuple[str, str], ...]):
    w = shipped_world()
    state = kit_ring(walk())
    state = replace(state, ending=Reached(ending, kind, "years", door), results=overriding(state, results))
    assert w.content.endings is not None and w.content.endings.close is not None
    group = next(g.scenes for g in w.content.endings.close.finale if f"{family}_kept" in g.scenes)
    holding = [s for s in group if s.startswith(family + "_") and holds(state, w, when_of(w, s))]
    assert holding[:1] == [_expected(family, way)]
    assert [s for s in close_chosen(state, w, ending) if s.startswith("close_cups_")] == holding[:1]
    assert len(holding) == 1 or (family, way) == ("close_cups_home", "returned_again")
