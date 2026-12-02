"""Each invariant check goes red on a planted violation, and stays quiet on the unplanted control."""

from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    Command, Due, EndSlot, EndSlotPreview, Make, Next, Open, Reach, Recipe, Serve, SetAside, Slot, Source, State, Trade, Wait, WaitFor, Waitable, World,
    apply, counter, makeable, new_game, preview_end_slot, preview_wait, reach, replay, waitable, way_patrons,
)
from gotobeds_app.sim import Failure, Violation, check_cases, play, replay as replay_check
from gotobeds_app.sim.branches.steer import Aim, once_per_state, steered
from gotobeds_app.sim.dates import check_end_slot_date, check_wait_dates
from gotobeds_app.sim.making import check_make
from gotobeds_app.sim.previews import check_end_slot, check_wait
from gotobeds_app.sim.replay import check_replay
from gotobeds_app.sim.story import ways
from gotobeds_app.sim.story.ways import check_ways
from tests.sim_contract.lib import day_one_world, library


def _wait_case() -> tuple[State, State]:
    world = day_one_world()
    before = replace(new_game(1, world), ledger=(Open("bryony_gran_tired", 1),))
    return before, apply(before, WaitFor("carter"), world)


def test_a_wait_preview_that_misses_what_falls_due_goes_red():
    world, (before, after) = day_one_world(), _wait_case()
    preview = preview_wait(before, world, "carter")
    assert preview.due == (Due(1, "commission", "bryony_gran_tired"),)
    assert check_wait(before, after, preview, world) == []
    assert check_wait(before, after, replace(preview, due=()), world)
    assert check_wait(before, after, replace(preview, due=(*preview.due, Due(1, "commission", "ghost"))), world)


def test_a_wait_preview_that_lands_on_another_day_goes_red():
    world, (before, after) = day_one_world(), _wait_case()
    preview = preview_wait(before, world, "carter")
    assert check_wait(before, after, replace(preview, arrives=world.calendar.facts(after.day + 1)), world)


def test_a_date_shown_that_is_not_the_day_reached_goes_red():
    world = day_one_world()
    before = new_game(1, world)
    preview = preview_wait(before, world, "cobb")
    assert check_wait_dates(before, preview, world) == []
    wrong_day = replace(preview.arrives, day_of_month=preview.arrives.day_of_month + 1)
    assert check_wait_dates(before, replace(preview, arrives=wrong_day), world)
    assert check_wait_dates(before, replace(preview, days=preview.days[1:]), world)
    assert check_wait_dates(before, replace(preview, target="carter"), world)


def test_an_end_slot_preview_that_is_not_what_happens_goes_red():
    world = day_one_world()
    before = new_game(1, world)
    preview, after = preview_end_slot(before, world), apply(before, EndSlot(), world)
    assert check_end_slot(before, after, preview, world) == []
    assert check_end_slot(before, after, replace(preview, next_slot=Slot.NIGHT), world)
    assert check_end_slot(before, after, replace(preview, hours_unspent=before.hours_left + 1), world)
    assert check_end_slot(before, after, replace(preview, ahead=preview.ahead[:-1]), world)


def test_an_end_slot_date_that_is_wrong_goes_red():
    world = day_one_world()
    before = new_game(1, world)
    preview = preview_end_slot(before, world)
    assert check_end_slot_date(before, preview, world) == []
    assert check_end_slot_date(before, replace(preview, arrives=world.calendar.facts(before.day + 2)), world)
    assert check_end_slot_date(before, replace(preview, next_slot=before.slot), world)


def test_a_log_that_does_not_replay_to_the_state_goes_red():
    world = day_one_world()
    log = (Wait(1), EndSlot())
    final = apply(apply(new_game(5, world), log[0], world), log[1], world)
    assert check_replay(5, log, world, final) == []
    assert check_replay(5, log, world, replace(final, hours_left=final.hours_left + 1))
    assert check_replay(5, (Wait(99),), world, final)


def test_a_state_that_changes_through_its_stored_form_goes_red(monkeypatch: pytest.MonkeyPatch):
    world = day_one_world()
    log = (Wait(1), EndSlot())
    final = replay(5, log, world)
    assert check_replay(5, log, world, final) == []
    real = replay_check.state_from_wire

    def lossy(data: dict[str, object]) -> State:
        return replace(real(data), hours_left=0)

    monkeypatch.setattr(replay_check, "state_from_wire", lossy)
    found = check_replay(5, log, world, final)
    assert found and all(v.invariant == "replay" for v in found)


def test_a_case_with_no_solution_goes_red():
    lib = library()
    name, case = next(iter(lib.cases.items()))
    broken = replace(case, treats={c.id: () for c in case.conditions})
    assert check_cases(Library(lib.content, {**lib.cases, name: broken}, lib.calendar))


def test_a_run_that_cannot_reach_its_day_is_a_softlock():
    run = play(library(), 3, "random", 9999, max_steps=5)
    assert [f.violation.invariant for f in run.failures] == ["no_softlock"]
    assert run.failures[0].seed == 3 and len(run.failures[0].log) <= 5


def test_a_state_with_no_accepted_command_is_a_softlock(monkeypatch: pytest.MonkeyPatch):
    def refuse_all(state: State, command: Command, world: World) -> tuple[State | None, list[Violation]]:
        return None, []

    monkeypatch.setattr("gotobeds_app.sim.run.attempt", refuse_all)
    run = play(library(), 1, "random", 8)
    assert [f.violation.invariant for f in run.failures] == ["no_softlock"] and run.log == ()


def test_a_broken_preview_in_a_run_fails_with_its_seed_and_command_log(monkeypatch: pytest.MonkeyPatch):
    real = preview_end_slot
    def wrong(state: State, world: World) -> EndSlotPreview:
        return replace(real(state, world), hours_unspent=99)

    monkeypatch.setattr("gotobeds_app.sim.step.preview_end_slot", wrong)
    run = play(library(), 4, "diligent", 8)
    failure: Failure = run.failures[0]
    assert failure.violation.invariant == "end_slot_preview"
    assert (failure.seed, failure.player) == (4, "diligent") and failure.log and isinstance(failure.log[-1], EndSlot)


def test_a_waitable_listing_that_disagrees_with_the_engine_fails_a_run(monkeypatch: pytest.MonkeyPatch):
    def lying(state: State, world: World) -> tuple[Waitable, ...]:
        return tuple(replace(w, preview=None, refused="no_such_day") for w in waitable(state, library().world()))
    monkeypatch.setattr("gotobeds_app.sim.step.waitable", lying)
    found = [f for seed in range(1, 12) for f in play(library(), seed, "diligent", 8).failures]
    assert found and {f.violation.invariant for f in found} == {"waitable_listing"}


def _made(log: tuple[Command, ...], recipe: str) -> tuple[State, State, Recipe, World]:
    world = library().world()
    before = replay(1, log, world)
    shown = next(r for r in makeable(before, world) if r.id == recipe)
    return before, apply(before, Make(recipe), world), shown, world


def test_a_make_that_spends_other_hours_than_shown_goes_red():
    before, after, shown, world = _made((EndSlot(),), "sleep_tea")
    assert check_make(before, after, shown, world) == []
    assert check_make(before, after, replace(shown, hours=(shown.hours[0] + 1,)), world)
    assert check_make(before, replace(after, stock=before.stock), shown, world)
    assert check_make(before, replace(after, made=before.made), shown, world)


def test_a_make_whose_next_hours_rise_goes_red():
    before, after, shown, world = _made((EndSlot(),), "sleep_tea")
    assert check_make(before, after, replace(shown, hours=(1, 2)), world)


def test_a_make_that_changes_a_kept_input_goes_red():
    day_two = (Next(), EndSlot(), EndSlot(), Trade("wilf_eels"), EndSlot(), Trade("josiah_cart"), EndSlot())
    before, after, shown, world = _made(day_two, "salt_eel")
    assert after.held("cold_eel") == 1 and check_make(before, after, shown, world) == []
    eaten = tuple((k, n) for k, n in after.stock if k != "cold_eel")
    assert check_make(before, replace(after, stock=eaten), shown, world)


def test_a_make_listed_with_the_wrong_hours_fails_a_run(monkeypatch: pytest.MonkeyPatch):
    def wrong(state: State, world: World) -> tuple[Recipe, ...]:
        return tuple(replace(r, hours=(r.hours[0] + 1,)) for r in makeable(state, world))
    monkeypatch.setattr("gotobeds_app.sim.step.makeable", wrong)
    run = play(library(), 1, "diligent", 8)
    assert [f.violation.invariant for f in run.failures] == ["make_shown"]
    assert isinstance(run.failures[0].log[-1], Make)


def test_a_way_shown_closed_that_opens_again_or_outlives_its_last_chance_goes_red():
    world = library().world()
    start = new_game(1, world)
    s = apply(start, Serve("bryony_gran_tired", "gran_low", "cordial"), world)
    while counter(s, world) != "bryony_tom_cough":
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    hangs = apply(s, Serve("bryony_tom_cough", "tom_chesty", "cough_draught"), world)
    hangs = replace(hangs, results=(*hangs.results, ("bryony_friend_awake", "bryony_drops_again")))  # last chance: keeping Gran
    s = hangs
    while counter(s, world) != "bryony_keep_gran":
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    shut = apply(s, Next(), world)
    assert check_ways(hangs, s, world) == [] and check_ways(s, shut, world) == []
    assert check_ways(shut, start, world)  # planted: shown closed, then open again
    assert check_ways(s, replace(shut, trust=(("bryony", 9),)), world)  # planted: open past its last chance


def test_a_way_closing_through_a_visit_not_yet_on_the_calendar_goes_red():
    world = library().world()
    s = apply(new_game(1, world), Serve("bryony_gran_tired", "gran_low", "cordial"), world)
    while counter(s, world) != "bryony_tom_cough":
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    s = apply(s, Serve("bryony_tom_cough", "tom_chesty", "cough_draught"), world)  # Gran's visit, day 22, not shown yet
    s = replace(s, results=(*s.results, ("bryony_friend_awake", "bryony_drops_again")))
    assert check_ways(s, s, world) == []
    planted = replace(s, results=(*s.results, ("bryony_keep_gran", "left")))
    assert [v.invariant for v in check_ways(s, planted, world)] == ["way_closed"]


def test_a_visit_that_could_finish_a_way_shown_closed_coming_to_the_counter_goes_red(monkeypatch: pytest.MonkeyPatch):
    world = library().world()
    start = replace(new_game(1, world), day=246, results=(("wat_kit_grow", "none"),), trust=(("wat", 2),))
    owed = apply(start, Serve("wat_kit_cough", "kit_ready", "easy_end_kit"), world)
    back = apply(apply(replace(owed, stock=(("sleep_tea", 1),)), SetAside("wat_kit_cough"), world), EndSlot(), world)  # calls back after noon
    handed = apply(back, Next(), world)
    assert counter(handed, world) == "wat_teaches_again" and check_ways(back, handed, world) == []
    def closed(state: State, world: World, patron: str, last_chance: bool = True) -> Reach:  # planted: every way shown closed
        return Reach(finished=False, open=False)

    monkeypatch.setattr(ways, "_last", None)
    monkeypatch.setattr(ways, "reach", closed)
    assert [v.detail for v in check_ways(back, handed, world)] == [
        "wat's way was shown closed and wat_teaches_again, which could finish it, came"]


def _dated(monkeypatch: pytest.MonkeyPatch, by: Callable[[State], int], slot: Slot | None = None) -> None:
    """Plants a last chance's end: the page's own reading, with `by(state)` for its date and `slot` for its slot."""
    shown = ways.reach
    def planted(state: State, world: World, patron: str, last_chance: bool = True) -> Reach | None:
        r = shown(state, world, patron, last_chance)
        return replace(r, by=by(state), slot=slot) if r is not None and r.by is not None else r

    monkeypatch.setattr(ways, "_last", None)
    monkeypatch.setattr(ways, "reach", planted)


def test_a_way_closing_with_time_alone_before_its_last_chances_end_goes_red(monkeypatch: pytest.MonkeyPatch):
    world = library().world()
    start = replace(new_game(1, world), day=246, results=(("wat_kit_grow", "none"),), trust=(("wat", 2),))
    owed = apply(start, Serve("wat_kit_cough", "kit_ready", "easy_end_kit"), world)
    afternoon = apply(owed, EndSlot(), world)  # no tea set aside by noon: he cannot call back before his offer
    assert check_ways(owed, afternoon, world) == []
    _dated(monkeypatch, lambda _: 250)  # planted: Kit's visit's due day, as #313 found it
    assert [v.detail for v in check_ways(owed, afternoon, world)] == [
        "wat's way closed on day 246 with time alone, not after day 250, its last chance wat_kit_cough's last slot"]


def test_a_way_closed_by_the_working_that_pays_the_last_years_is_not_time_alone():
    world = library().world()
    s = apply(new_game(1, world), Serve("bryony_gran_tired", "gran_low", "cordial"), world)
    while counter(s, world) != "bryony_tom_cough":
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    s = apply(s, Serve("bryony_tom_cough", "tom_chesty", "cough_draught"), world)
    s = replace(s, results=(*s.results, ("bryony_friend_awake", "bryony_drops_again")), ledger=(Open("bryony_keep_gran", 29),))
    renewed = replace(s, workings=((s.day, "keeping"),) * 8)  # a renewal moves only the wall and the years
    assert reach(s, world, "bryony") == Reach(finished=False, open=True, risk="bryony_keep_gran", by=29)
    assert reach(renewed, world, "bryony") == Reach(finished=False, open=False)
    assert check_ways(s, renewed, world) == []


def test_a_way_closing_with_time_alone_within_its_last_chances_slot_goes_red(monkeypatch: pytest.MonkeyPatch):
    world = library().world()
    start = replace(new_game(1, world), day=246, results=(("wat_kit_grow", "none"),), trust=(("wat", 2),))
    owed = apply(start, Serve("wat_kit_cough", "kit_ready", "easy_end_kit"), world)
    afternoon = apply(owed, EndSlot(), world)
    shown = reach(owed, world, "wat")
    assert shown is not None and shown.slot is Slot.MORNING and check_ways(owed, afternoon, world) == []
    _dated(monkeypatch, lambda state: state.day, Slot.AFTERNOON)  # planted: a chance that outlasts the morning
    assert [v.detail for v in check_ways(owed, afternoon, world)] == [
        "wat's way closed on day 246 with time alone, not after day 246's afternoon, its last chance wat_kit_cough's last slot"]


def test_a_way_still_open_a_day_or_slot_past_its_last_chances_end_goes_red(monkeypatch: pytest.MonkeyPatch):
    world = library().world()
    s = apply(new_game(1, world), Serve("bryony_gran_tired", "gran_low", "cordial"), world)
    while counter(s, world) != "bryony_tom_cough":
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    s = apply(s, Serve("bryony_tom_cough", "tom_chesty", "cough_draught"), world)
    def shown(state: State) -> list[tuple[str, Reach]]:
        return [(p, r) for p in way_patrons(world) if (r := reach(state, world, p)) is not None and r.risk is not None]

    while s.slot is not Slot.NIGHT or not shown(s):
        s = apply(s, Next() if counter(s, world) else EndSlot(), world)
    [(patron, last)] = shown(s)
    dawn = apply(s, EndSlot(), world)
    assert last.by is not None and last.by > s.day and check_ways(s, dawn, world) == []
    _dated(monkeypatch, lambda state: state.day)  # planted: a date that ends today
    assert [v.detail for v in check_ways(s, dawn, world)] == [
        f"{patron}'s way stayed open past day {s.day}, its last chance {last.risk}'s last slot, with that visit unserved"]
    noon = apply(dawn, EndSlot(), world)
    assert check_ways(dawn, noon, world) == []
    _dated(monkeypatch, lambda state: dawn.day, Slot.MORNING)  # planted: a chance that ends with the morning
    assert [v.detail for v in check_ways(dawn, noon, world) if v.detail.startswith(patron)] == [
        f"{patron}'s way stayed open past day {dawn.day}'s morning, its last chance {last.risk}'s last slot, with that visit unserved"]


@pytest.mark.parametrize(("aims", "day"), [((("bryony_tom_cough", "source:bryony_sundew"),), 7),
    ((("bryony_keep_gran", "left"), ("jory_knocks", "left"), ("bryony_keep_cottage", "source:bryony_sundew")), 74)])
def test_a_steered_run_that_asks_bryony_for_sundew_keeps_its_calendar(aims: tuple[Aim, ...], day: int):
    """Regression: steered runs that ask Bryony for sundew on day 4 or 71 keep their calendar when her basket comes
    two days later, on a day already shown certain."""
    run = play(library(), 1, "steered", day, using=once_per_state(steered(aims)))
    assert Source("bryony_sundew") in run.log and run.failures == ()
