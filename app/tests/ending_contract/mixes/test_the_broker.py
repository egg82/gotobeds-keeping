"""The broker in the shipped content: where Ebba stands, Kit's fate, Maud's fate, Mrs Cobb's bottle and Abner's terms for
Maud's whole release are each told by what happened. Years against sleep decides whether Ebba stays, in every version but
the light one, where she stays; memories, when heaviest, only adds its sign (design ruling on #258)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import State
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import fixed, kit_fate, result_sets, seen, shipped_world, standing_in

ENDING_DAY, CANDLEMAS = 284, 366
"""The ending day, Thursday 12 November; Tuesday 2 February."""
COLOURINGS = ["memories", "sleep", "years", "light"]


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = (), years: int = 0, slept: int = 0, hung: bool = True) -> State:
    """The walked save with The broker fixed, coloured so, with `years` keepings and `slept` mornings paid, and Kit's
    ring hung unless `hung` is False."""
    state = fixed("the_broker", "mix", colouring, None, results, terms, hung)
    return replace(state, workings=tuple((d, "keeping") for d in range(1, years + 1)), slept=tuple(range(2, 2 + slept)))


def _ours(state: State, day: int) -> list[str]:
    return [b for d, _, b in seen(state, day)[0] if d == day and b.startswith("broker_")]


@pytest.mark.parametrize(("workings", "stands"), [(0, False), (3, False), (8, True)])
def test_where_she_already_stands_at_the_step_the_calling_finds_her_still_there(workings: int, stands: bool):
    state = replace(_in(), workings=tuple((d, "forgetting") for d in range(100, 100 + workings)))
    ours = _ours(state, ENDING_DAY)
    assert ("broker_ebba_still" in ours) is stands and ("broker_ebba_step" in ours) is not stands
    if stands:
        assert ours[:3] == ["broker_calling_dusk", "broker_ebba_still", "broker_calling"]


@pytest.mark.parametrize(("colouring", "years", "slept", "after"), [
    ("years", 6, 2, ["broker_stays"]),
    ("sleep", 2, 6, ["broker_goes"]),
    ("memories", 3, 2, ["broker_stays", "broker_memories_written"]),
    ("memories", 2, 3, ["broker_goes", "broker_memories_blank"]),
    ("memories", 2, 2, ["broker_stays", "broker_memories_written"]),
    ("light", 1, 3, ["broker_light"]),
])
def test_years_against_sleep_decides_whether_she_stays_and_memories_only_adds_its_sign(
        colouring: str, years: int, slept: int, after: list[str]):
    seen = _ours(_in(colouring, years=years, slept=slept), CANDLEMAS)
    closing = {"broker_goes": "broker_close_goes", "broker_light": "broker_close_stays_light_hang"}.get(after[0], "broker_close_stays_hang")
    assert seen == ["broker_candlemas", "broker_queue", "broker_cobb_left", *after, closing]


@pytest.mark.parametrize("bottle", ["cobb_doorstep_made", "cobb_doorstep_linnet", "left"])
def test_the_queue_tells_what_became_of_mrs_cobb_s_bottle_in_exactly_one_scene(bottle: str):
    names = {"cobb_doorstep_made": "broker_cobb_made", "cobb_doorstep_linnet": "broker_cobb_linnet", "left": "broker_cobb_left"}
    ours = [b for b in _ours(_in("years", (("cobb_bottle", bottle),), years=6, slept=2), CANDLEMAS) if b.startswith("broker_cobb_")]
    assert ours == [names[bottle]]


@pytest.mark.parametrize("hung", [True, False])
def test_exactly_one_kit_fate_shows_for_every_result_his_visits_can_leave(hung: bool):
    w = shipped_world()
    fates = {f"broker_kit_{k}": k for k in ("grows", "saltcote", "easy_end", "kept", "gave")}
    for colouring in COLOURINGS:
        for results in result_sets("wat_kit_grow", "wat_kit_cough"):
            state = _in(colouring, results=tuple(results.items()), hung=hung)
            assert [fates[f] for f in fates if comes(state, w, f)] == [kit_fate(results, hung)], (colouring, results)


def _maud(results: dict[str, str]) -> str:
    """Maud's fate from her last three visits, worked out apart from the scenes' `when`s, as Something new reads it."""
    if results["abner_maud_changing"] == "maud_changing":
        return "changing"
    if results["abner_maud_water"] in ("abner_let_go", "abner_gate_goodbye"):
        return "water"
    if standing_in(results, "abner_maud_years") in ("maud_grey_hair", "maud_grey_warned"):
        return "grey"
    return "yesterday" if results["abner_maud_yesterday"] == "maud_yesterday" else "same"


def test_exactly_one_maud_fate_shows_for_every_result_her_visits_can_leave():
    w = shipped_world()
    fates = {f"broker_maud_{k}": k for k in ("changing", "grey", "same", "yesterday", "water")}
    for colouring in COLOURINGS:
        for results in result_sets("abner_maud_yesterday", "abner_maud_years", "abner_years_again", "abner_maud_changing", "abner_maud_water"):
            state = _in(colouring, results=tuple(results.items()))
            assert [fates[f] for f in fates if comes(state, w, f)] == [_maud(results)], (colouring, results)


@pytest.mark.parametrize(("term", "scene"), [("abner_sundew", "broker_terms_sundew"), ("abner_salt", "broker_terms_salt"),
                                             ("abner_nothing", "broker_terms_nothing")])
def test_what_you_asked_for_maud_s_whole_release_is_answered(term: str, scene: str):
    paid = _in("sleep", results=(("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing")),
               terms=(("abner_maud_changing", term),))
    assert _ours(paid, ENDING_DAY)[4:] == ["broker_maud_changing", scene]
