"""What the night card, the screen it opens, the line under the ring and the one action call a releasing, over the
shipped content: one that frees only part of its keeping names what it lets out, and one that undoes the whole keeping
names the ring (docs/decisions/workings.md, "A keeping slackens, then gives way")."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.back_room_views import ReleaseWorkView, release_work_view
from gotobeds_app.services import shipped

LIBRARY = shipped()
WORLD = LIBRARY.world()
LET_OUT = "You let the cord out. You don't take it down."
TAKE_DOWN = "There's only the one way to take this cord down."
PARTIAL = [id for id, u in LIBRARY.unthreadings.items() if u.case.partial]


def card(release: str, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> ReleaseWorkView:
    """The night's listing of `release`, its ring hanging with `off` gone from the cord and `settled` freed."""
    night = engine.new_game(1, WORLD)
    hung = engine.Hung(ring=WORLD.releases[release].ring, due=200, off=off, settled=settled)
    [work] = release_work_view(replace(night, day=10, slot=engine.Slot.NIGHT, hours_left=6, wall=(hung,),
                                       ledger=(engine.Open("wat_kit_renewal", 20, outcome="x", releases=release),)), WORLD)
    return work


def words(work: ReleaseWorkView) -> tuple[str, str, str | None, str | None]:
    return work.button, work.title, work.line, work.action


@pytest.mark.parametrize(("release", "off", "settled", "said"), [
    ("maud_nights", (), (), ("Release Maud's nights", "Maud's nights", None, None)),
    ("maud_yesterday", ("stone", "taper"), ("nights",),
     ("Let out one of Maud's days", "One of Maud's days", LET_OUT, "Let it out")),
    ("maud_years", ("stone", "taper", "ring_gold", "nail"), ("nights", "twelfth"),
     ("Let out Maud's years", "Maud's years", LET_OUT, "Let it out")),
    ("maud_years_warned", ("stone", "taper", "ring_gold", "nail"), ("nights", "twelfth"),
     ("Let out Maud's years", "Maud's years", LET_OUT, "Let it out")),
])
def test_a_partial_releasing_names_what_it_lets_out(release: str, off: tuple[str, ...], settled: tuple[str, ...],
                                                    said: tuple[str, str, str | None, str | None]) -> None:
    assert words(card(release, off, settled)) == said


def test_every_partial_releasing_leaves_the_whole_rings_name_off_its_card() -> None:
    assert len(PARTIAL) >= 4
    rings = {r.id: r.name for r in WORLD.content.rings}
    for release in PARTIAL:
        work = card(release)
        assert rings[work.ring] not in (work.button, work.title) and "Unthread" not in work.button, release


def test_a_whole_releasing_played_in_one_tap_unthreads_the_ring_by_name() -> None:
    assert words(card("kit_whole")) == ("Unthread Kit's keeping", "Kit's keeping", TAKE_DOWN, "Unthread it")
    assert card("sedge_alms_release").button == "Unthread the almswoman's keeping"


def test_the_last_releasing_is_whole_though_earlier_ones_let_the_ring_out() -> None:
    work = card("maud_whole", ("stone", "taper", "ring_gold", "nail", "ring_silver"), ("nights", "twelfth", "years"))
    assert words(work) == ("Unthread Maud's keeping", "Maud's keeping", TAKE_DOWN, "Unthread it")


def test_a_releasing_with_a_board_has_no_line_and_no_one_tap_action() -> None:
    assert words(card("sedge_girl_release")) == ("The miller's girl's keeping",) * 2 + (None, None)
