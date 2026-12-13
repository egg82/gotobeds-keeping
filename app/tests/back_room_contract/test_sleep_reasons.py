"""What the back-room cards say once a morning is spent (#974): the views carry which working paid tomorrow morning
(`spent_by`), whichever card is dimmed for it."""
from dataclasses import replace

from gotobeds_app.api.back_room_views import release_work_view, stay_up_view
from gotobeds_app.engine import StayUp, Unthread, apply, morning_spent_by
from tests.back_room_contract import test_release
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
