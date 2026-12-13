"""Rings slacken (story bible, Magic rules, "The worker pays"; `back_room/wall.py`): a ring hangs tight until its due
day, slack from it through `holds_through`, and gives way as the next day begins unless renewed; the previews of ending
a slot and of a wait say so before it happens, and the game never skips days over a slack ring."""
from dataclasses import replace

from gotobeds_app.engine import (
    SLACK_DAYS, Due, Hung, Slot, WaitFor, apply, holds_through, is_due, preview_end_slot, preview_wait,
)
from gotobeds_app.sim.skip import check_skip
from tests.back_room_contract.build import RING_DUE_DAY
from tests.rings_contract.build import HOLDERS, LATER, end_night, hung_and_clear, night_of, world

LAST = RING_DUE_DAY + SLACK_DAYS - 1


def test_a_ring_hangs_with_its_holders_and_holds_slack_for_the_stated_days() -> None:
    w = world()
    s = hung_and_clear(w)
    [ring] = s.wall
    assert ring == Hung("r", RING_DUE_DAY, HOLDERS) and holds_through(w, ring) == LAST and SLACK_DAYS >= 1


def test_a_slack_ring_still_hangs_through_its_last_day() -> None:
    w = world()
    for day in range(RING_DUE_DAY - 1, LAST):
        after = end_night(night_of(hung_and_clear(w), day), w)
        assert [h.ring for h in after.wall] == ["r"] and after.released == ()
    assert is_due(night_of(hung_and_clear(w), RING_DUE_DAY), hung_and_clear(w).wall[0])


def test_an_unrenewed_ring_gives_way_as_the_day_after_its_last_begins() -> None:
    w = world()
    night = night_of(hung_and_clear(w), LAST)
    preview = preview_end_slot(night, w)
    after = end_night(night, w)
    assert after.wall == () and after.released == (("r", "lapsed"),)
    assert after.day == LATER  # nothing hangs slack once it has given way, so the night skips to the next played day
    assert preview.lapses == (Due(LAST, "ring", "r"),)


def test_ending_the_night_before_the_last_previews_nothing_giving_way() -> None:
    w = world()
    assert preview_end_slot(night_of(hung_and_clear(w), LAST - 1), w).lapses == ()


def test_a_wait_past_a_rings_last_day_says_so_and_the_ring_gives_way() -> None:
    w = world()
    s = night_of(hung_and_clear(w), LAST - 1)
    preview = preview_wait(s, w, "thu")
    assert preview.arrives.day > LAST
    assert [d for d in preview.due if d.kind == "ring"] == [Due(LAST, "ring", "r")]
    after = apply(s, WaitFor("thu"), w)
    assert after.wall == () and after.released == (("r", "lapsed"),)


def test_a_night_skips_to_the_next_played_day_only_when_no_ring_goes_slack_on_the_way() -> None:
    far = world(due="06-01")
    skipped = end_night(night_of(hung_and_clear(far), 1), far)
    assert skipped.day == LATER and [h.ring for h in skipped.wall] == ["r"]
    w = world()
    held = end_night(night_of(hung_and_clear(w), 1), w)
    assert (held.day, held.slot) == (RING_DUE_DAY, Slot.NIGHT) and [h.ring for h in held.wall] == ["r"]


def test_the_simulator_reds_a_skip_that_passes_the_first_day_of_a_slack_window() -> None:
    far = world(due="06-01")
    night = night_of(hung_and_clear(far), 1)
    preview, after = preview_end_slot(night, far), end_night(night, far)
    assert after.day == LATER and check_skip(night, after, preview, far) == []
    crossing = replace(night, wall=(Hung("r", RING_DUE_DAY, HOLDERS),))
    [found] = check_skip(crossing, after, preview, far)
    assert found.invariant == "chapter_skip" and "slack" in found.detail


def test_a_skip_may_pass_the_slack_window_of_a_ring_chosen_to_give_way_and_says_it_gives_way() -> None:
    w = world()
    night = night_of(hung_and_clear(w), 1)
    chosen = replace(night, wall=tuple(replace(h, let_lapse=True) for h in night.wall))
    preview, after = preview_end_slot(chosen, w), end_night(chosen, w)
    assert after.day == LATER and after.released == (("r", "lapsed"),)
    assert Due(LAST, "ring", "r") in preview.lapses
    assert check_skip(chosen, after, preview, w) == []
    [found] = check_skip(night, after, preview, w)
    assert found.invariant == "chapter_skip" and "slack" in found.detail
