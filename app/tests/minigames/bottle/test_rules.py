"""The witch bottle rules: each layer acting on the one beneath, the live reading, and sealing."""
import pytest

from gotobeds_app.minigames.bottle import Plan, Refused, add, reading, seal, start, take_out
from tests.minigames.bottle.sample import first, lettice

ANSWER = ("sundew", "water", "braid", "mirror", "honey")


def read(*layers: str):
    return reading(lettice(), Plan(layers))


def test_an_empty_bottle_calls_nothing() -> None:
    r = reading(lettice(), start(lettice()))
    assert (r.calls, r.comes, r.gentle, r.status) == ((), (), False, "open")


def test_a_layer_with_no_call_beneath_does_nothing() -> None:
    for kind in ("braid", "mirror", "honey", "salt"):
        assert read(kind).calls == (None,)
        assert read(kind).comes == ()


def test_a_call_with_no_sundew_beneath_brings_no_one_from_the_fen() -> None:
    r = read("water")
    assert r.calls[0] is not None and r.calls[0].who == ("drowned",) and not r.calls[0].far
    assert r.comes == ()


def test_sundew_beneath_a_call_lets_it_reach_the_fen_and_over_one_does_nothing() -> None:
    assert read("sundew", "water").comes == ("drowned",)
    assert read("water", "sundew").comes == ()
    assert read("water", "sundew").calls[1] == read("water").calls[0]


def test_the_way_sundew_opens_passes_up_through_layers_with_no_call_to_act_on() -> None:
    assert read("sundew", "honey", "water").comes == ("drowned",)
    assert read("sundew", "honey", "water").gentle is False


def test_a_call_replaces_any_call_beneath_it_and_comes_angry() -> None:
    r = read("sundew", "water", "honey", "braid")
    assert r.gentle and r.comes == ("jory", "lettice")
    r = read("sundew", "braid", "water")
    assert not r.gentle and r.comes == ("drowned",)


def test_the_braid_narrows_the_call_to_whom_it_names_keeping_its_reach() -> None:
    assert read("sundew", "water", "braid").comes == ("jory", "lettice")
    assert read("water", "braid").comes == ("lettice",)


def test_the_mirror_turns_the_living_back_and_the_dead_pass() -> None:
    assert read("sundew", "water", "braid", "mirror").comes == ("jory",)


def test_honey_makes_the_call_beneath_gentle() -> None:
    assert read("sundew", "water").gentle is False
    assert read("sundew", "water", "honey").gentle is True


def test_salt_blocks_the_layer_directly_beneath_it() -> None:
    assert read("water", "salt").calls == (read("water").calls[0], None)
    assert read("sundew", "water", "honey", "salt").gentle is False
    assert read("sundew", "water", "honey", "salt").comes == ("drowned",)
    assert read("sundew", "water", "salt").comes == ()
    assert read("salt").calls == (None,)


def test_the_goal_is_exactly_its_subjects_in_its_mood() -> None:
    assert read(*ANSWER).status == "answered"
    assert read("sundew", "water", "braid", "mirror").status == "open"
    assert read("sundew", "water", "braid", "honey").status == "open"
    assert read("water", "braid", "mirror", "honey").status == "open"


def test_adding_is_free_and_refused_as_the_rules_say() -> None:
    case = first()
    plan = add(case, start(case), "water")
    assert plan == Plan(("water",))
    for bad, code in (("nope", "unknown_item"), ("water", "item_used")):
        with pytest.raises(Refused) as e:
            add(case, plan, bad)
        assert e.value.reason == code
    full = add(case, plan, "honey")
    with pytest.raises(Refused) as e:
        add(case, full, "honey")
    assert e.value.reason == "item_used"
    with pytest.raises(Refused) as e:
        add(lettice(), Plan(ANSWER), "salt")
    assert e.value.reason == "bottle_full"
    assert take_out(case, full) == plan
    with pytest.raises(Refused) as e:
        take_out(case, start(case))
    assert e.value.reason == "nothing_added"


def test_sealing_an_answered_bottle_calls_and_names_what_it_uses() -> None:
    out = seal(lettice(), Plan(ANSWER))
    assert (out.kind, out.outcome, out.uses) == ("called", "jory_comes", ("sundew",))
    assert seal(first(), Plan(("water", "honey"))).uses == ()


def test_sealing_the_wrong_bottle_does_nothing() -> None:
    out = seal(lettice(), Plan(("water", "braid", "mirror", "honey")))
    assert (out.kind, out.outcome, out.uses) == ("uncalled", None, ())


def test_sealing_a_plan_the_rules_would_not_build_is_refused() -> None:
    with pytest.raises(Refused) as e:
        seal(first(), Plan(("water", "water")))
    assert e.value.reason == "item_used"
