"""The simulator's ring checks go red when a preview and the engine disagree about a ring giving way, or when the wall's
renewal listing promises what `Renew` refuses, and stay quiet when they agree."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (
    SLACK_DAYS, Due, EndSlot, Renew, Renewal, State, WaitFor, World, apply, preview_end_slot, preview_wait, renewals,
)
from gotobeds_app.sim.landing import check_landing
from gotobeds_app.sim.night import attempt_thread
from gotobeds_app.sim.previews import check_end_slot, check_wait
from tests.back_room_contract.build import RING_DUE_DAY
from tests.rings_contract.build import RING, hung_and_clear, night_of, world

LAST = RING_DUE_DAY + SLACK_DAYS - 1


def test_ending_the_night_a_ring_gives_way_is_quiet_as_previewed_and_red_when_unsaid() -> None:
    w = world()
    before = night_of(hung_and_clear(w), LAST)
    preview = preview_end_slot(before, w)
    after = apply(before, EndSlot(), w)
    assert check_end_slot(before, after, preview, w) == []
    silent = replace(preview, lapses=tuple(d for d in preview.lapses if d.kind != "ring"))
    assert [v.invariant for v in check_end_slot(before, after, silent, w)] == ["end_slot_preview"]


def test_a_ring_left_hanging_past_its_last_day_goes_red() -> None:
    w = world()
    before = night_of(hung_and_clear(w), LAST)
    preview = preview_end_slot(before, w)
    kept = replace(apply(before, EndSlot(), w), wall=before.wall, released=())
    assert len(check_end_slot(before, kept, preview, w)) == 2


def test_a_wait_past_a_rings_last_day_is_quiet_as_previewed_and_red_when_unsaid() -> None:
    w = world()
    before = night_of(hung_and_clear(w), LAST - 1)
    preview = preview_wait(before, w, "thu")
    after = apply(before, WaitFor("thu"), w)
    assert check_wait(before, after, preview, w) == []
    silent = replace(preview, due=tuple(d for d in preview.due if d != Due(LAST, "ring", "r")))
    assert [v.invariant for v in check_wait(before, after, silent, w)] == ["wait_preview"]


UNCHANGED = "unchanged"


def plant(monkeypatch: pytest.MonkeyPatch, years: int = 0, hours: int = 0, refused: str | None = UNCHANGED) -> None:
    """The sim sees the renewal listing with `years` and `hours` added and `refused` set; the engine is untouched."""
    def shown(state: State, w: World) -> tuple[Renewal, ...]:
        out = tuple(replace(r, years=r.years + years, hours=r.hours + hours) for r in renewals(state, w))
        return out if refused == UNCHANGED else tuple(replace(r, refused=refused) for r in out)
    monkeypatch.setattr("gotobeds_app.sim.night.renewals", shown)


def test_a_renewal_is_quiet_when_the_listing_comes_true() -> None:
    w = world()
    after, found = attempt_thread(night_of(hung_and_clear(w), RING_DUE_DAY), Renew("r", RING), w)
    assert after is not None and found == []


@pytest.mark.parametrize(("years", "hours", "refused"), [(1, 0, UNCHANGED), (0, -1, UNCHANGED), (0, 0, "not_night")])
def test_a_renewal_listing_that_does_not_come_true_goes_red(monkeypatch: pytest.MonkeyPatch, years: int, hours: int,
                                                            refused: str | None) -> None:
    plant(monkeypatch, years, hours, refused)
    w = world()
    _, found = attempt_thread(night_of(hung_and_clear(w), RING_DUE_DAY), Renew("r", RING), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_a_refused_renewal_listed_as_open_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    plant(monkeypatch, refused=None)
    w = world()
    morning = replace(night_of(hung_and_clear(w), RING_DUE_DAY), slot=hung_and_clear(w).slot)
    _, found = attempt_thread(morning, Renew("r", RING), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_a_night_whose_only_work_is_a_slack_ring_is_not_an_empty_slot() -> None:
    w = world()
    night = night_of(hung_and_clear(w), RING_DUE_DAY)
    assert not night.ledger and [r.ring for r in renewals(night, w) if r.refused is None] == ["r"]
    assert check_landing(night, w) == []
    assert [v.invariant for v in check_landing(night_of(hung_and_clear(w), RING_DUE_DAY - 1), w)] == ["empty_slot"]
