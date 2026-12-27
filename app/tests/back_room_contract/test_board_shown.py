"""Whether a done releasing opened on its board (`board_shown`), read off the shipped content: a releasing that plays in
one tap from the ring as it hangs shows no board, so the ring a partial releasing left can turn a case that has a board
when fresh into one that has none."""
from dataclasses import replace

from gotobeds_app.engine import State, World, board_shown, new_game
from gotobeds_app.services import shipped

WORLD: World = shipped().world()


def done(*cases: str) -> State:
    """A state whose releasings are the given cases, done in that order (only `results` is read)."""
    return replace(new_game(1, WORLD), results=tuple((f"visit_{c}", WORLD.releases[c].outcome) for c in cases))


def shown(*cases: str) -> bool:
    return board_shown(done(*cases), WORLD)


def test_a_release_that_is_one_tap_as_met_shows_no_board_though_it_has_one_fresh() -> None:
    assert WORLD.releases["maud_whole"].one_tap(("stone", "taper", "ring_gold", "nail", "ring_silver"), ("nights", "twelfth", "years"))
    for before in ("maud_years", "maud_years_warned"):
        assert not shown(before, "maud_whole")


def test_a_release_with_a_board_when_it_opens_shows_it() -> None:
    assert shown("maud_nights")
    assert shown("gran_undone", "sedge_girl_release")
    assert shown("kit_whole", "maud_years", "maud_whole", "maud_nights")
