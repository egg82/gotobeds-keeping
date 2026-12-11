"""Unthreading's guided First plays on the first releasing whose board shows (`engine.board_shown`), not the first one done:
a releasing that plays in one tap as the ring is met leaves it unspent. The listing's `first` is that record."""
from dataclasses import replace

from gotobeds_app.api.back_room_views import release_work_view
from gotobeds_app.content.ring_tables import unthread_table_hanging
from gotobeds_app.engine import State, board_shown, new_game
from gotobeds_app.services import shipped
from tests.back_room_contract.test_release import owed, world

SHIPPED = shipped()
WORLD = SHIPPED.world()


def met(*cases: str) -> State:
    return replace(new_game(1, WORLD), results=tuple((f"visit_{c}", WORLD.releases[c].outcome) for c in cases))


def test_the_listing_says_first_until_a_board_has_shown() -> None:
    w = world()
    night = owed(w)
    assert [v.first for v in release_work_view(night, w)] == [True]
    one_tap = replace(night, results=(("v", w.releases["maud"].outcome),))
    assert [v.first for v in release_work_view(one_tap, w)] == [True], "a one-tap releasing does not use it up"
    board = replace(night, results=(("v", w.releases["first"].outcome),))
    assert [v.first for v in release_work_view(board, w)] == [False]


def test_a_one_tap_whole_release_met_after_the_years_leaves_the_first_and_maud_nights_plays_the_walk() -> None:
    missed = met("maud_years", "maud_whole")
    assert not board_shown(missed, WORLD), "maud_whole met on the ring maud_years left is one tap"
    table = unthread_table_hanging(SHIPPED.unthreadings["maud_nights"], (), ())
    assert table is not None and len(table.steps) > 0, "the next releasing with a board plays its walk"
    assert board_shown(met("maud_years", "maud_whole", "maud_nights"), WORLD)
