"""A `when` on whether this day's morning is slept through, any recipe or one named made, or a shelf's clue seen, reads the save as it stands."""
from dataclasses import replace

from gotobeds_app.engine import NO_CONTENT, State, When, World, calendar_from_data, holds
from tests.marsh_contract.build import calendar_data, on

W = World(calendar_from_data(calendar_data()), NO_CONTENT)
SLEPT = When(None, ("slept",), slept="today")
AWAKE = When(None, ("awake",), slept="today")


def test_a_morning_is_slept_through_only_on_the_day_itself() -> None:
    state: State = replace(on(41, ()), slept=(41,))
    assert holds(state, W, SLEPT) and not holds(state, W, AWAKE)
    later = replace(state, day=42)
    assert holds(later, W, AWAKE) and not holds(later, W, SLEPT), "an earlier slept morning does not carry to the next"
    assert holds(replace(state, day=40), W, AWAKE)


def test_a_clue_is_seen_once_its_shelf_is_on_the_save() -> None:
    seen, unseen = When(None, ("seen",), clue="ebba"), When(None, ("unseen",), clue="ebba")
    state = on(10, ())
    assert holds(state, W, unseen) and not holds(state, W, seen)
    found = replace(state, clues=(("ebba", 9),))
    assert holds(found, W, seen) and not holds(found, W, unseen)
    assert holds(replace(state, clues=(("other", 9),)), W, unseen), "another shelf's clue does not count"


def test_a_morning_slept_through_on_any_day_so_far_is_slept_ever() -> None:
    ever, never = When(None, ("slept",), slept="ever"), When(None, ("awake",), slept="ever")
    state = on(41, ())
    assert holds(state, W, never) and not holds(state, W, ever)
    slept = replace(state, slept=(12,))
    assert holds(slept, W, ever) and not holds(slept, W, never), "a morning slept on an earlier day counts"


def test_a_recipe_is_made_once_any_is_on_the_save() -> None:
    made, unmade = When(None, ("made",), made="any"), When(None, ("unmade",), made="any")
    state = on(10, ())
    assert holds(state, W, unmade) and not holds(state, W, made)
    brewed = replace(state, made=(("sleep_tea", 1),))
    assert holds(brewed, W, made) and not holds(brewed, W, unmade)


def test_a_named_recipe_is_made_only_once_that_one_is_on_the_save() -> None:
    made, unmade = When(None, ("made",), made="linctus"), When(None, ("unmade",), made="linctus")
    other = replace(on(10, ()), made=(("sleep_tea", 1),))
    assert holds(other, W, unmade) and not holds(other, W, made), "another recipe made does not count"
    brewed = replace(other, made=(("linctus", 1), ("sleep_tea", 1)))
    assert holds(brewed, W, made) and not holds(brewed, W, unmade)
