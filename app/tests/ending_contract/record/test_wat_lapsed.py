"""Wat's line on the shop's last morning when the easy end was promised and let lapse: it plays on that path, and the
scene is keyed on The shop alone, since its dates (the plea on 6 October, the ending day 12 November) are only true there."""
from dataclasses import replace

from gotobeds_app.engine import When
from gotobeds_app.engine.standing.lapsed import lapsed_promise
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import seen, shipped_world, walk

LINE = "shop_kit_easy_end_lapsed"


def _endings(when: When | None) -> list[tuple[str, tuple[str, ...]]]:
    """Every ending a `when` and the conditions it also holds name, with the colourings it names."""
    return [] if when is None else [*([(when.ending, when.states)] if when.ending else []),
                                    *(e for w in when.also for e in _endings(w))]


def test_the_lapsed_easy_end_line_is_keyed_on_the_shop_and_no_other_ending() -> None:
    scene = next(s for s in shipped().content.scenes if s.id == LINE)
    assert _endings(scene.when) == [("the_shop", ("few", "some", "many"))]


def test_a_player_who_promised_the_easy_end_and_let_it_lapse_hears_wat_say_so_beside_no_dead_kit() -> None:
    state = walk()
    state = replace(state, results=(*((b, r) for b, r in state.results if b != "wat_kit_cough"), ("wat_kit_cough", "none")),
                    diagnosed=(*state.diagnosed, ("wat_kit_cough", "kit_ready", "easy_end_kit")), ending=None)
    assert lapsed_promise(state, shipped_world(), "wat_kit_cough") == "wat_easy_end"
    beats = [b for _, _, b in seen(state, 284)[0]]
    assert LINE in beats and "shop_kit_easy_end" not in beats and "shop_kit_saltcote" not in beats
