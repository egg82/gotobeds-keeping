"""The week strip (`api/week_views.py`, `engine.week`): the seven days from today, each played or passing as ending slot
after slot plays out. Along sim runs, at every state: the strip's first leg is the landing `preview_end_slot` names, the
days a run passes are the ones the preview skips, the commissions falling due are the ledger's, and the End preview's line
for the skipped days is the one the command then says."""
from functools import cache

import pytest

from gotobeds_app import engine
from gotobeds_app.api import week_views
from gotobeds_app.api.time_views import passing
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.week_views import week_view
from gotobeds_app.sim import play
from gotobeds_app.sim.run import new_game
from tests.sim_contract.lib import library

RUNS = ((4, "diligent", 30), (2, "random", 30))
WORLD = library().world()


def states(seed: int, strategy: str, days: int) -> list[engine.State]:
    state, out = new_game(seed, WORLD), []
    for command in play(library(), seed, strategy, days, checked=False).log:
        out.append(state)
        state = engine.apply(state, command, WORLD)
    return out


@cache
def all_states() -> tuple[engine.State, ...]:
    return tuple(s for run in RUNS for s in states(*run))


def test_the_strip_is_seven_days_from_today_and_its_first_leg_is_the_end_previews_landing():
    passing_days = playing_days = 0
    for state in all_states():
        week = week_view(state, WORLD)
        assert [d.day.day for d in week] == list(range(state.day, state.day + 7))
        assert week[0].played
        preview = engine.preview_end_slot(state, WORLD)
        skipped = {d.day for d in preview.skipped}
        for d in week:
            if d.day.day in skipped:
                assert not d.played, f"day {d.day.day} from {state.day}"
                passing_days += 1
        assert all(d.played for d in week if d.day.day == preview.arrives.day)
        playing_days += sum(d.played for d in week)
    assert passing_days >= 5 and playing_days >= 5, (passing_days, playing_days)


def test_each_commission_falls_due_on_its_day_of_the_strip():
    seen = 0
    for state in all_states():
        week = {d.day.day: d for d in week_view(state, WORLD)}
        villagers = {v.id: v.villager for v in WORLD.content.visits}
        for o in state.ledger:
            if o.due in week:
                assert villagers[o.visit] in [p.id for p in week[o.due].due], f"{o.visit} due {o.due}"
                seen += 1
        assert sum(len(d.due) for d in week.values()) == sum(o.due in week for o in state.ledger)
    assert seen >= 3


def test_the_end_preview_says_the_line_the_command_says():
    own = composed = 0
    for state in all_states():
        view = end_slot_view(state, WORLD)
        if not view.skipped:
            assert view.skip_line is None
            continue
        after = engine.apply(state, engine.EndSlot(), WORLD)
        assert view.skip_line is not None and [view.skip_line] == passing(state, after, engine.EndSlot(), WORLD)[1]
        own += engine.preview_end_slot(state, WORLD).skip_line is not None
        composed += engine.preview_end_slot(state, WORLD).skip_line is None
    assert composed >= 3, (own, composed)


def test_from_the_walks_day_the_strip_shows_no_mark_and_no_deadline(monkeypatch: pytest.MonkeyPatch):
    def marked_later(state: engine.State) -> bool:
        return any(d.day.village_names for d in week_view(state, WORLD)[2:])

    state = next(s for s in all_states() if s.ledger and marked_later(s))
    monkeypatch.setattr(week_views.engine, "walk_day", lambda s, w: s.day + 2)
    walked = week_view(state, WORLD)
    assert not marked_later(state)
    assert all(d.day.events == [] and d.day.feast is None and d.due == [] for d in walked[2:])
