"""The shop's last morning for an ask put off and never answered: Wat's about Kit's cough and Abner's about Maud and the
water. A promise that lapsed stands `"none"` too, so Wat's line also reads that no promise lapsed (`engine/standing/lapsed.py`)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import When
from gotobeds_app.engine.standing.lapsed import NEVER, lapsed_promise
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import seen, shipped_world, walk

KIT, MAUD = "shop_kit_unanswered", "shop_maud_unanswered"
KIT_SIBLINGS = ("shop_kit_easy_end_lapsed", "shop_kit_easy_end", "shop_kit_saltcote")


def _endings(when: When | None) -> list[tuple[str, tuple[str, ...]]]:
    return [] if when is None else [*([(when.ending, when.states)] if when.ending else []),
                                    *(e for w in when.also for e in _endings(w))]


def _morning(results: dict[str, str], diagnosed: tuple[tuple[str, str, str], ...] = ()) -> list[str]:
    state = walk()
    kept = tuple((b, r) for b, r in state.results if b not in results)
    state = replace(state, results=(*kept, *results.items()), diagnosed=(*state.diagnosed, *diagnosed), ending=None)
    return [b for _, _, b in seen(state, 284)[0]]


@pytest.mark.parametrize("scene", [KIT, MAUD])
def test_each_unanswered_line_is_keyed_on_the_shop_and_no_other_ending(scene: str) -> None:
    found = next(s for s in shipped().content.scenes if s.id == scene)
    assert _endings(found.when) == [("the_shop", ("few", "some", "many"))]


def test_an_ask_about_kit_put_off_is_no_promise_so_wat_says_he_asked_and_no_other_wat_line_plays() -> None:
    state = replace(walk(), results=(*walk().results, ("wat_kit_cough", "none")))
    assert lapsed_promise(state, shipped_world(), "wat_kit_cough") is None
    beats = _morning({"wat_kit_cough": "none"})
    assert KIT in beats and not set(KIT_SIBLINGS) & set(beats)


def test_a_promised_easy_end_that_lapsed_plays_its_own_line_and_not_the_unanswered_one() -> None:
    beats = _morning({"wat_kit_cough": "none"}, (("wat_kit_cough", "kit_ready", "easy_end_kit"),))
    assert "shop_kit_easy_end_lapsed" in beats and KIT not in beats


@pytest.mark.parametrize("result", ["kit_to_saltcote", "wat_easy_end", "wat_linctus", "declined", "unmet"])
def test_any_other_standing_of_the_kit_visit_leaves_the_unanswered_line_silent(result: str) -> None:
    assert KIT not in _morning({"wat_kit_cough": result})


def test_the_unanswered_line_reads_that_no_promise_lapsed() -> None:
    scene = next(s for s in shipped().content.scenes if s.id == KIT)
    lapses = [c for c in scene.when.also if c.lapsed] if scene.when else []
    assert [(c.lapsed, c.states) for c in lapses] == [(("wat_kit_cough",), (NEVER,))]


def test_abner_says_he_never_had_his_answer_where_the_water_stands_unanswered_and_only_there() -> None:
    assert MAUD in _morning({"abner_maud_water": "none"})
    for result in ("declined", "abner_let_go", "unmet"):
        assert MAUD not in _morning({"abner_maud_water": result})
