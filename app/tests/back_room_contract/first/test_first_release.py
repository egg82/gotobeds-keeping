"""Unthreading's guided First plays on the first releasing whose board shows (`engine.board_shown`), not the first one done:
a releasing that plays in one tap as the ring is met leaves it unspent. The listing's `first` is that record."""
from dataclasses import replace

from gotobeds_app.api.back_room_views import release_work_view
from tests.back_room_contract.test_release import owed, world


def test_the_listing_says_first_until_a_board_has_shown() -> None:
    w = world()
    night = owed(w)
    assert [v.first for v in release_work_view(night, w)] == [True]
    one_tap = replace(night, results=(("v", w.releases["maud"].outcome),))
    assert [v.first for v in release_work_view(one_tap, w)] == [True], "a one-tap releasing does not use it up"
    board = replace(night, results=(("v", w.releases["first"].outcome),))
    assert [v.first for v in release_work_view(board, w)] == [False]
