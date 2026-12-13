"""The skip invariant: days pass without play only with nothing open, as the preview showed them, ending on an arc's
line or none. Each check goes red on a planted violation and stays quiet on the control."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import ChapterSkip, EndSlot, Open, State, World, apply, new_game, preview_end_slot
from gotobeds_app.sim import play
from gotobeds_app.sim.skip import check_skip
from tests.sim_contract.lib import LATER, library
from tests.skip_contract.worlds import quiet
from tests.visits_contract import build as b

def _skip() -> tuple[State, State, World]:
    w = quiet()
    before = b.place(w, 1, "night")
    return before, apply(before, EndSlot(), w), w


def test_a_skip_that_runs_with_a_commission_open_goes_red() -> None:
    before, after, w = _skip()
    preview = preview_end_slot(before, w)
    assert after.day == 5 and check_skip(before, after, preview, w) == []
    assert check_skip(before, replace(after, ledger=(Open("d_three", 9),)), preview, w)
    lapsed = replace(after, results=(*before.results, ("d_three", "none")))
    assert check_skip(replace(before, ledger=(Open("d_three", 3),)), lapsed, preview, w)
    assert check_skip(replace(before, ledger=(Open("d_three", 1),)), lapsed, preview, w) == []


def test_days_whose_mornings_were_slept_pass_with_work_open_and_any_other_day_does_not() -> None:
    before, after, w = _skip()
    preview = preview_end_slot(before, w)
    owing = replace(after, ledger=(Open("d_three", 9),))
    assert check_skip(before, replace(owing, slept=(2, 3, 4)), preview, w) == []
    assert check_skip(before, replace(owing, slept=(2, 4)), preview, w)
    lapsed = replace(after, results=(*before.results, ("d_three", "none")), slept=(2,))
    assert check_skip(replace(before, ledger=(Open("d_three", 2),)), lapsed, preview, w) == []
    assert check_skip(replace(before, ledger=(Open("d_three", 3),)), lapsed, preview, w)


def test_a_skip_the_preview_did_not_show_or_showed_wrongly_goes_red() -> None:
    before, after, w = _skip()
    preview = preview_end_slot(before, w)
    assert check_skip(before, after, replace(preview, skipped=(), skip_line=None), w)
    assert check_skip(before, after, replace(preview, skipped=preview.skipped[1:]), w)
    assert check_skip(before, after, replace(preview, skip_line="l_req"), w)
    assert check_skip(before, after, replace(preview, skip_line=None), w) == []
    assert check_skip(before, replace(after, day=2), preview, w)


def test_a_skip_against_the_rules_goes_red() -> None:
    before, after, w = _skip()
    preview = preview_end_slot(before, w)
    assert check_skip(before, replace(after, day=6), preview, w)
    no_arc = b.world(((1, b.day_of(["s_one"])), (5, b.day_of(["s_two"]))))
    assert check_skip(before, after, preview, no_arc)


def test_the_shipped_content_with_a_later_played_day_skips_with_nothing_broken() -> None:
    lib = library()
    run = play(lib, 1, "obliging", LATER + 1)  # settles both week-one chilblains by day 7; diligent holds Ivy's open, so plays day 8
    assert run.failures == () and LATER in run.readout.played_days
    state, reached = new_game(1, lib.world()), set[int]()
    for command in run.log:
        state = apply(state, command, lib.world())
        reached.add(state.day)
    assert LATER in reached and reached.isdisjoint(range(8, LATER))


@pytest.mark.parametrize("player", ["random", "diligent", "obliging"])
def test_random_and_diligent_play_over_the_skip_keep_every_invariant(player: str) -> None:
    for seed in range(1, 4):
        assert play(library(), seed, player, LATER + 1).failures == ()


def test_an_engine_that_skips_with_work_open_fails_a_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def careless(world: World, night: int, open_at_dawn: tuple[Open, ...], wall: object, stop: int | None = None) -> ChapterSkip | None:
        land = min([LATER, *(o.due for o in open_at_dawn)])  # lapses nothing, so only the skip itself is wrong
        return ChapterSkip(tuple(range(night + 1, land)), land, None) if open_at_dawn and night + 1 < land else None
    monkeypatch.setattr("gotobeds_app.engine.end_slot.chapter_skip", careless)
    found = [f for seed in range(1, 8) for f in play(library(), seed, "random", LATER + 1).failures]
    kinds = {f.violation.invariant for f in found}
    # a skip past a remedy set aside leaves it uncollected too, and one from day 1 to day 10 passes eight days
    assert found and "chapter_skip" in kinds and kinds <= {"chapter_skip", "not_collected", "pass_over_week"}


def test_an_engine_that_offers_an_empty_slot_fails_a_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def never(state: State, world: World) -> bool:
        return False
    monkeypatch.setattr("gotobeds_app.engine.end_slot.passes", never)
    found = play(library(), 1, "diligent", 8).failures
    assert found and {f.violation.invariant for f in found} == {"empty_slot"}
