"""The story promises' lapse echoes (#1022) and Bryony's word on Gran kept (#1021 C5): each lapse echo comes on the first
played day after its visit's due day that is not a quiet one, no later than the ending day; a Coldhythe death after a
promised release that lapsed comes beside its plain death line; and on day 44 Bryony comes
in once, saying the C5 line on her way out after whichever echo of her friend's visit plays."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.content.when_checks import placed_days
from gotobeds_app.services import shipped

LAPSE_ECHOES = ("echo_wat_kit_renewal_lapsed", "echo_wat_kit_again_lapsed", "echo_abner_maud_sleep_lapsed",
                "echo_abner_years_again_lapsed", "echo_abner_maud_changing_lapsed", "echo_hob_moss_lapsed",
                "echo_hob_forget_lapsed", "echo_ivy_forget_lapsed", "echo_josiah_fog_cough_lapsed")
DEATHS = {"echo_sedge_ferry_promised": "echo_sedge_ferry_gone", "echo_sedge_girl_promised": "echo_sedge_girl_gone",
          "echo_alms_promise_lapsed": "echo_alms_ring_down"}
"""Each Coldhythe death after a promised release that lapsed, with the death line it stands beside."""


def test_each_lapse_echo_comes_on_the_first_played_day_after_the_due_day() -> None:
    content = shipped().content
    days, end = placed_days(content), content.endings.day if content.endings is not None else 0
    played = sorted((d.day, d.quiet) for d in content.days.played)
    for echo in LAPSE_ECHOES:
        when = content.scene_by_id[echo].when
        [visit] = {v for c in (when.conditions if when is not None else ()) for v in c.lapsed or ()}
        due = days[visit] + (content.visit_by_id[visit].due_in_days or 0)
        first = next(d for d, quiet in played if d > due and not quiet)
        assert days[echo] == first <= end, echo


def test_each_coldhythe_death_after_a_lapsed_promise_comes_beside_its_plain_death_line() -> None:
    days = placed_days(shipped().content)
    assert all(days[promised] == days[plain] for promised, plain in DEATHS.items())


FRIEND = "bryony_friend_awake"
DOOR = "echo_bryony_turns_round"


def _day_44(friend: str) -> list[str]:
    """The lines of day 44's morning beats, in the order they come, with Gran kept and Bryony's friend's visit ended as
    `friend`."""
    world = shipped().world()
    state = replace(engine.State(seed=0, day=44, slot=engine.Slot.MORNING, hours_left=4, turn=0), beat=0,
                    results=(("bryony_keep_gran", "gran_kept"), (FRIEND, friend)))
    seen: list[str] = []
    for _ in range(4):
        view = counter_view(state, world)
        if view is None:
            break
        seen += [x.id for x in view.lines if x.id not in seen]
        state = engine.apply(state, engine.Next(), world)
    return seen


def _bryony_openers() -> set[str]:
    content = shipped().content
    morning = content.played_by_day[44].beats[engine.Slot.MORNING]
    return {content.scene_by_id[b].lines[0] for b in morning if b in content.scene_by_id and "bryony" in content.scene_by_id[b].cast}


@pytest.mark.parametrize("friend", [*shipped().content.visit_by_id[FRIEND].on_outcome, "declined", "none", "left"])
def test_bryony_comes_in_once_on_day_44_and_says_gran_s_line_last(friend: str) -> None:
    seen = _day_44(friend)
    openers = [x for x in seen if x in _bryony_openers()]
    assert DOOR in openers and openers[-1] == DOOR, openers
    assert len(openers) <= 2 and not shipped().content.line_by_id[DOOR].enters
