"""The ending rule (`engine/endings/pick.py`): the shop, Everyone else is all right, Spread thin, then the most trusted
patron with a finished way, the mix at three-quarters, and the second at the door."""
from gotobeds_app.engine import NO_DOOR, UNREACHED, State, door_state, ending, ending_state
from tests.ending_contract.build import DAY, on, world

W = world()


def _picked(state: State) -> tuple[str, str | None] | None:
    reached = ending(state, W)
    return None if reached is None else (reached.id, reached.door)


def test_nothing_is_reached_before_the_ending_day_or_without_endings_content():
    assert ending(on(day=DAY - 1, finished={"a": 1}), W) is None
    assert ending(on(finished={"a": 1}), world(None)) is None
    assert ending(on(day=DAY + 30, finished={"a": 1}), W) is not None


def test_a_back_room_never_opened_is_the_shop_whatever_the_trust():
    assert _picked(on(workings=(), trust={"a": 9}, finished={"a": 1})) == ("shop", None)


MET = (("a_ill", "cured"), ("r_gran", "gran_free"))
"""Each patron's fate in the toy world: a's by `a_ill`, b's by the regular's visit credited to b."""


def test_remedies_and_releases_alone_with_every_fate_met_is_everyone_else():
    assert _picked(on(workings=("releasing",), trust={"a": 4}, finished={"a": 1}, results=MET)) == ("all_right", None)
    asked = (("a_ill", "asked"), ("r_gran", "gran_free"))
    assert _picked(on(workings=("releasing",), trust={"a": 4}, finished={"a": 1}, results=asked)) == ("a_own", "b")
    assert _picked(on(workings=("releasing", "keeping"), trust={"a": 4}, finished={"a": 1}, results=MET)) == ("a_own", "b")


def test_no_way_finished_is_spread_thin():
    reached = ending(on(trust={"a": 5}, started=("c", "a")), W)
    assert reached is not None and (reached.id, reached.door) == ("thin", None)


def test_the_most_trusted_patron_with_a_finished_way_decides_and_the_next_waits_at_the_door():
    assert _picked(on(trust={"b": 4, "d": 2}, finished={"b": 1})) == ("b_own", "d")
    assert _picked(on(trust={"d": 8, "b": 4}, finished={"b": 1})) == ("b_own", "d"), "d's way is not finished"


def test_a_close_second_plays_the_pair_s_mix_and_a_far_one_does_not():
    assert _picked(on(trust={"a": 4, "b": 3}, finished={"a": 1, "b": 2})) == ("ab_mix", None), "3 is three-quarters of 4"
    assert _picked(on(trust={"a": 7, "b": 5}, finished={"a": 1, "b": 2})) == ("a_own", "b"), "just short of it"
    assert _picked(on(trust={"c": 4, "a": 8}, finished={"c": 1})) == ("ac_mix", None), "the pair in either order"


def test_a_mix_plays_only_with_the_ways_its_row_requires():
    assert _picked(on(trust={"a": 4, "b": 3}, finished={"a": 1})) == ("a_own", "b"), "b's way is not finished"
    assert _picked(on(trust={"c": 4, "a": 3}, finished={"c": 1, "a": 2})) == ("c_own", "a"), "a's way must not be finished"


def test_a_mix_needs_both_patrons_trust_above_nothing():
    assert _picked(on(trust={"a": 0, "b": 0}, finished={"a": 1, "b": 2})) == ("a_own", "b")
    assert _picked(on(trust={"a": 1, "b": 1}, finished={"a": 1, "b": 2})) == ("ab_mix", None)
    assert _picked(on(trust={"a": -1, "b": -1}, finished={"a": 1, "b": 2})) == ("a_own", "c"), "c and d at 0 outrank b"


def test_the_shop_beats_everyone_else_which_beats_spread_thin():
    assert _picked(on(workings=("releasing",), results=MET)) == ("all_right", None), "no way finished, yet every fate met"
    assert _picked(on(workings=())) == ("shop", None)


def test_a_close_pair_with_no_mix_plays_the_top_ending_with_the_second_at_the_door():
    assert _picked(on(trust={"b": 4, "c": 4}, finished={"b": 1})) == ("b_own", "c")


def test_ties_go_to_the_way_finished_first_then_to_content_order():
    assert _picked(on(trust={"b": 4, "d": 4}, finished={"d": 2, "b": 5})) == ("d_own", "b")
    assert _picked(on(trust={"b": 4, "d": 4}, finished={"d": 2, "b": 2})) == ("b_own", "d")
    assert _picked(on(trust={"c": 6}, finished={"c": 1})) == ("c_own", "a"), "a, b and d tie at 0: a is listed first"


def test_a_when_on_an_ending_stands_in_its_colouring_only_once_it_is_the_one_reached():
    assert ending_state(on(workings=()), W, "shop") == "some", "no serves is a mixed record"
    assert ending_state(on(workings=()), W, "thin") == UNREACHED
    assert ending_state(on(day=DAY - 1, workings=()), W, "shop") == UNREACHED


def test_a_when_on_an_ending_s_door_stands_on_the_patron_there_only_once_it_is_the_one_reached():
    assert door_state(on(trust={"b": 4, "c": 4}, finished={"b": 1}), W, "b_own") == "c"
    assert door_state(on(trust={"b": 4, "c": 4}, finished={"b": 1}), W, "c_own") == UNREACHED
    assert door_state(on(workings=()), W, "shop") == NO_DOOR
    assert door_state(on(day=DAY - 1, trust={"b": 4}, finished={"b": 1}), W, "b_own") == UNREACHED
