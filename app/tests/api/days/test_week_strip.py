"""The week strip (`api/views/days/week.py`, `engine.week`): the seven days from today, each played or passing as ending slot
after slot plays out. Along sim runs, at every state: the strip's first leg is the landing `preview_end_slot` names, the
days a run passes are the ones the preview skips, the commissions falling due are the ledger's, and the End preview's line
for the skipped days is the one the command then says."""
from functools import cache

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.days import week as week_views
from gotobeds_app.api.time_views import passing
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.views.days.week import week_view
from gotobeds_app.sim import play
from gotobeds_app.sim.run import new_game
from tests.sim_contract.lib import library

RUNS = ((4, "diligent", 30), (2, "random", 30))
WORLD = library().world()


def states(seed: int, strategy: str, days: int) -> list[engine.State]:
    state = new_game(seed, WORLD)
    out: list[engine.State] = []
    for command in play(library(), seed, strategy, days, checked=False).log:
        out.append(state)
        state = engine.apply(state, command, WORLD)
    return out


@cache
def all_states() -> tuple[engine.State, ...]:
    return tuple(s for run in RUNS for s in states(*run))


def every_second() -> tuple[engine.State, ...]:
    """Half the states (the run's days are many and the week is slow to play out), for the checks that look at each."""
    return all_states()[::2]


def test_the_strip_is_seven_days_from_today_and_its_first_leg_is_the_end_previews_landing():
    passing_days = playing_days = 0
    for state in every_second():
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
    for state in every_second():
        week = {d.day.day: d for d in week_view(state, WORLD)}
        villagers = {v.id: v.villager for v in WORLD.content.visits}
        for o in state.ledger:
            if o.due in week:
                assert villagers[o.visit] in [p.id for p in week[o.due].due], f"{o.visit} due {o.due}"
                seen += 1
        assert sum(len(d.due) for d in week.values()) == sum(o.due in week for o in state.ledger)
    assert seen >= 3


def test_the_end_preview_says_the_command_s_line_without_its_opener():
    own = composed = bare = 0
    for state in all_states():
        view = end_slot_view(state, WORLD)
        if not view.skipped:
            assert view.skip_line is None
            continue
        after = engine.apply(state, engine.EndSlot(), WORLD)
        said = passing(state, after, engine.EndSlot(), WORLD)[1]
        assert len(said) == 1, "the command always says a line for days it passes"
        if engine.preview_end_slot(state, WORLD).skip_line is not None:
            own += 1
            assert [view.skip_line] == said
            continue
        text = said[0].spans[0].text
        if view.skip_line is None:
            bare += 1
            assert text.count(". ") == 0, "only the opener is left out, and it was the whole line"
        else:
            composed += 1
            assert text.endswith(view.skip_line.spans[0].text) and text != view.skip_line.spans[0].text
    assert composed >= 3 and bare >= 1, (own, composed, bare)


def test_from_the_walks_day_the_strip_shows_no_mark_and_no_deadline(monkeypatch: pytest.MonkeyPatch):
    def marked_later(state: engine.State) -> bool:
        return any(d.day.village_names for d in week_view(state, WORLD)[2:])

    state = next(s for s in all_states() if s.ledger and marked_later(s))
    def walk_in_two_days(s: engine.State, w: engine.World) -> int:
        return s.day + 2

    monkeypatch.setattr(week_views.engine, "walk_day", walk_in_two_days)
    walked = week_view(state, WORLD)
    assert not marked_later(state)
    assert all(d.day.events == [] and d.day.feast is None and d.due == [] for d in walked[2:])


def morning_of(day: int, seed: int = 4) -> engine.State:
    state = new_game(seed, WORLD)
    for command in play(library(), seed, "diligent", day + 2, checked=False).log:
        if state.day == day and state.slot.value == "morning":
            return state
        state = engine.apply(state, command, WORLD)
    raise AssertionError(f"no morning on day {day}")


def test_a_thaw_week_plays_every_day_while_two_commissions_stay_open_and_a_green_week_passes_its_wednesday_and_thursday():
    def played(state: engine.State) -> list[int]:
        return [d.day.day for d in week_view(state, WORLD) if d.played]

    assert played(morning_of(30)) == [30, 31, 32, 33, 34, 35, 36]
    green = morning_of(121, seed=1)
    assert engine.picking_closed(green, WORLD) and not green.ledger, "nothing open, and Bryony's walks have stopped"
    assert played(green) == [121, 124, 125, 126, 127]


def test_a_taken_commission_is_due_on_its_day_and_one_still_being_asked_is_not():
    asking = week_view(morning_of(30), WORLD)
    assert all(d.due == [] for d in asking), "Josiah's fog cough is not on the ledger until the counter takes it"
    state = new_game(4, WORLD)
    for command in play(library(), 4, "diligent", 32, checked=False).log:
        if state.day == 30 and any(o.visit == "josiah_fog_cough" for o in state.ledger):
            break
        state = engine.apply(state, command, WORLD)
    taken = week_view(state, WORLD)
    assert {d.day.day: [p.name for p in d.due] for d in taken if d.due} == {33: ["Josiah Thurlow"]}
