"""A calling back is held by the water (story bible, Magic rules, "The worker pays"): its ring hangs with no due date and
never slackens, offers a renewal, gives way, or stops the game skipping days (`back_room/wall.py`)."""
from dataclasses import replace

from gotobeds_app.engine import (
    SLACK_DAYS, Hung, World, content_from_data, holds_through, is_due, preview_end_slot, renewals,
)
from gotobeds_app.sim.players import ring_horizon
from tests.back_room_contract import build as back_room
from tests.rings_contract.build import HOLDERS, LATER, Case, content_data, end_night, hung_and_clear, night_of
from tests.visits_contract.build import calendar


def world() -> World:
    d = content_data()
    d["rings"][0] = {k: v for k, v in d["rings"][0].items() if k not in ("due", "threading")} | {"calling_back": True}
    d["rings"].append({**d["rings"][0], "id": "other", "due": "02-05", "calling_back": False})
    return World(calendar(), content_from_data(d), {"case": Case()}, {"k": back_room.Keeping()})


def test_a_calling_back_hangs_with_no_due_date_and_never_falls_due() -> None:
    w = world()
    s = hung_and_clear(w)
    [ring] = s.wall
    assert ring == Hung("r", None, HOLDERS) and holds_through(w, ring) is None
    far = night_of(s, 300)
    assert not is_due(far, ring) and renewals(far, w) == ()


def test_it_survives_every_day_and_the_game_still_skips_to_the_next_played_day() -> None:
    w = world()
    after = end_night(night_of(hung_and_clear(w), 1), w)
    assert after.day == LATER and [h.ring for h in after.wall] == ["r"] and after.released == ()
    assert preview_end_slot(night_of(hung_and_clear(w), 1), w).lapses == ()




def test_the_simulated_player_waits_as_far_as_it_likes_past_a_calling_back() -> None:
    w = world()
    s = night_of(hung_and_clear(w), 1)
    assert ring_horizon(s, w) == s.day + 10**6
    assert ring_horizon(replace(s, wall=(*s.wall, Hung("other", 5, HOLDERS))), w) == 5 + SLACK_DAYS - 1
