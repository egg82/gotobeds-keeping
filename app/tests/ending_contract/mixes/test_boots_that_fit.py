"""Boots that fit in the shipped content: it plays only while Kit is still kept when Wat's arc ends (its row's `when`),
and otherwise Wat's own ending plays with Bryony at the door (design ruling on #258). Its years scene says Bryony's ring
hangs only while she is kept."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Hung, Slot, State, ending
from tests.ending_contract.shipped_walk import fixed, kit_fate, result_sets, seen, shipped_world, walk

FIRST_NIGHT = 408
"""Tuesday 16 March, the first of the nine nights."""


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = ()) -> State:
    return fixed("boots_that_fit", "mix", colouring, None, results)


def _ours(state: State) -> list[tuple[int, Slot, str]]:
    return [(d, s, b) for d, s, b in seen(state, FIRST_NIGHT)[0] if b.startswith("boots_") and d == FIRST_NIGHT]


def test_the_mix_plays_only_while_kit_is_still_kept_and_his_ring_is_hung_and_otherwise_wat_s_ending_has_bryony_at_the_door():
    w = shipped_world()
    base = replace(walk(), trust=(("bryony", 5), ("wat", 6)), learned=(*walk().learned, ("wat_way_taught", 150)),
                   workings=((100, "calling_back"),), ending=None)
    for wall in ((Hung("kit", 605),), ()):
        for results in result_sets("wat_kit_grow", "wat_kit_cough"):
            reached = ending(replace(base, wall=wall, results=(*base.results, *results.items())), w)
            assert reached is not None
            wanted = ("boots_that_fit", None) if kit_fate(results) == "kept" and wall else ("honest_prices", "bryony")
            assert (reached.id, reached.door) == wanted, (results, wall)


@pytest.mark.parametrize(("seventeen", "said"), [("bryony_kept", "boots_years_kept"), ("declined", "boots_years")])
def test_the_years_scene_says_her_ring_hangs_on_the_wall_only_while_she_is_kept(seventeen: str, said: str):
    shown = [b for _, _, b in _ours(_in("years", (("bryony_asks_seventeen", seventeen),))) if b.startswith("boots_years")]
    assert shown == [said]
