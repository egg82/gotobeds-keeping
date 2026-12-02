"""Boots that fit in the shipped content: at dusk on the first of the next year's nine nights nobody walks Ebba's way,
because Wat's work filled every night; Kit's fate is told in every version, and where he is still kept Bryony has tied
his ring herself, which closes her way (in the light version she has let it go again, and her way stays closed). Ebba
stands no nearer, and the colouring closes the scene."""
import pytest

from gotobeds_app.engine import Slot, State
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import fixed, kit_fate, result_sets, seen, shipped_world, walk

FIRST_NIGHT = 408
"""Tuesday 16 March, the first of the nine nights."""


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = ()) -> State:
    return fixed("boots_that_fit", "mix", colouring, None, results)


def _ours(state: State) -> list[tuple[int, Slot, str]]:
    return [(d, s, b) for d, s, b in seen(state, FIRST_NIGHT)[0] if b.startswith("boots_")]


@pytest.mark.parametrize(("colouring", "kit", "scene"), [("memories", "boots_kit_kept", "boots_memories"),
                                                         ("sleep", "boots_kit_kept", "boots_sleep"),
                                                         ("years", "boots_kit_kept", "boots_years"),
                                                         ("light", "boots_kit_let_go", "boots_light")])
def test_the_first_night_passes_with_no_lamp_and_kit_s_fate_before_the_colouring(colouring: str, kit: str, scene: str):
    assert _ours(_in(colouring)) == [(FIRST_NIGHT, Slot.AFTERNOON, b) for b in ("boots_dusk", kit, "boots_ebba", scene)]


def test_exactly_one_kit_fate_shows_for_every_result_his_visits_can_leave():
    w = shipped_world()
    fates = {"boots_kit_grows": "grows", "boots_kit_saltcote": "saltcote", "boots_kit_easy_end": "easy_end",
             "boots_kit_kept": "kept", "boots_kit_let_go": "kept"}
    for colouring in ("memories", "sleep", "years", "light"):
        for results in result_sets("wat_kit_grow", "wat_kit_cough"):
            state = _in(colouring, results=tuple(results.items()))
            assert [fates[f] for f in fates if comes(state, w, f)] == [kit_fate(results)], (colouring, results)


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "boots_that_fit" for c in s.when.conditions)}
    assert "boots_dusk" in ours and not ours & {b for _, _, b in seen(walk(), FIRST_NIGHT)[0]}
