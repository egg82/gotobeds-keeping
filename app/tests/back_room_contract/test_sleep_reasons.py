"""What the back-room cards say before and after a morning is spent (#974): the views carry which working paid
tomorrow morning (`spent_by`), and, before the player commits, that taking one rules the other out. Every card a
working leaves dimmed carries `refused` and the field its code leans on (`spent_by` for `already_asleep`,
`night_taken_by` for `not_enough_hours`); the page's lines are walked in `client/test/backroom/dimmed-why.test.ts`."""
from dataclasses import replace

import pytest

from gotobeds_app.api.back_room_views import night_work_view, release_work_view, stay_up_view
from gotobeds_app.api.views.bottle import call_work_view
from gotobeds_app.api.views.forgetting import forget_work_view
from gotobeds_app.engine import NIGHT_TAKERS, StayUp, Unthread, World, State, apply, morning_spent_by, night_taken_by
from tests.back_room_contract import test_call, test_forgetting, test_release, test_stay_up
from tests.back_room_contract.test_release import WHOLE
from tests.back_room_contract.test_stay_up import owed, world


def _two_releasings():
    w = world()
    s = owed(w)
    return w, replace(s, ledger=(*s.ledger, replace(s.ledger[0], visit="v_reg", releases="maud")))


def test_nothing_spent_before_either_is_taken() -> None:
    w = world()
    night = owed(w)
    assert morning_spent_by(night) is None
    [card] = release_work_view(night, w)
    stay = stay_up_view(night, w)
    assert stay is not None
    assert (card.spent_by, stay.spent_by) == (None, None)


def test_a_stay_up_names_itself_on_both_cards() -> None:
    w = world()
    after = apply(owed(w), StayUp(), w)
    assert morning_spent_by(after) == "stay_up"
    [card] = release_work_view(after, w)
    stay = stay_up_view(after, w)
    assert stay is not None
    assert (card.refused, card.spent_by, stay.refused, stay.spent_by) == ("already_asleep", "stay_up") * 2


def test_a_releasing_names_itself_on_the_stay_up_and_the_releasings_left() -> None:
    w, night = _two_releasings()
    after = apply(night, Unthread("v_pat", WHOLE), w)
    assert morning_spent_by(after) == "releasing"
    [card] = release_work_view(after, w)
    stay = stay_up_view(after, w)
    assert stay is not None
    assert (card.refused, card.spent_by, stay.refused, stay.spent_by) == ("already_asleep", "releasing") * 2


def test_each_card_warns_before_commit_that_it_rules_the_other_out() -> None:
    w = world()
    night = owed(w)
    [card] = release_work_view(night, w)
    stay = stay_up_view(night, w)
    assert stay is not None and stay.rules_out_releasing and card.rules_out_stay_up


def test_no_warning_without_the_other_card_open() -> None:
    w = world()
    night = owed(w)
    threading_only = replace(night, ledger=night.ledger[1:])
    stay = stay_up_view(threading_only, w)
    assert stay is not None and not stay.rules_out_releasing
    releasing_only = test_release.owed(test_release.world())
    assert stay_up_view(releasing_only, w) is None
    [card] = release_work_view(releasing_only, w)
    assert not card.rules_out_stay_up


CODES = {"already_asleep", "not_enough_hours", "slot_closed", "too_few_memories"}
"""The refusals a card in the back room shows, which the page says a line for."""

NIGHTS = {"threading": test_stay_up, "release": test_stay_up, "call": test_call, "forget": test_forgetting}


def _after(state: State, taker: str, stayed_up: bool) -> State:
    """The night once `taker` has taken its hours (and tomorrow's morning, as a releasing does, or as a stay-up did first)."""
    slept = (state.day + 1,) if taker == "releasing" or stayed_up else ()
    return replace(state, hours_left=0, slept=slept, workings=(*state.workings, (state.day, taker)))


def _cards(state: State, world: World) -> list[tuple[str, str | None, str | None]]:
    views = [("threading", w.refused, None) for w in night_work_view(state, world)]
    views += [("release", w.refused, w.spent_by) for w in release_work_view(state, world)]
    views += [("call", w.refused, None) for w in call_work_view(state, world)]
    views += [("forget", w.refused, None) for w in forget_work_view(state, world)]
    stay = stay_up_view(state, world)
    return views + ([] if stay is None else [("stay_up", stay.refused, stay.spent_by)])


@pytest.mark.parametrize("stayed_up", [False, True])
@pytest.mark.parametrize("taker", NIGHT_TAKERS)
@pytest.mark.parametrize("kind", NIGHTS)
def test_every_dimmed_card_says_the_code_and_what_its_code_leans_on(kind: str, taker: str, stayed_up: bool) -> None:
    module = NIGHTS[kind]
    world = module.world()
    night = _after(test_forgetting.owed(world, made=()) if kind == "forget" else module.owed(world), taker, stayed_up)
    cards = [c for c in _cards(night, world) if c[0] == kind or kind in ("threading", "release") and c[0] == "stay_up"]
    assert cards, f"no {kind} card is listed after {taker}"
    dimmed = [c for c in cards if c[1] is not None]
    assert dimmed, f"no {kind} card is dimmed after {taker}"
    taken = night_taken_by(night)
    assert taken == taker
    for name, refused, spent_by in dimmed:
        assert refused in CODES, f"the {name} card is dimmed with {refused}"
        if refused == "already_asleep":
            assert spent_by in ("releasing", "stay_up"), f"the {name} card is dimmed already_asleep with spent_by {spent_by}"
