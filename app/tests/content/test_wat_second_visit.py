"""Wat's second visit as shipped (story bible, "Wat Fenner", visit 2): on day 40 he brings Mother Sedge's three rings
off Friday's cart and asks which one to drop. The chart shows the almswoman's kept for the wrong reason; letting her
ring give way and releasing her both answer it, and the chart offers the same two verbs for every ring."""
from collections.abc import Callable
from functools import cache

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.minigames.diagnosis import check_case, winners
from gotobeds_app.minigames.ring import unthread
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
VISIT = "wat_sedge_rings"
RINGS = ("sedge_ferry", "sedge_alms", "sedge_girl")


def visit() -> engine.Visit:
    return next(v for v in LIB.content.visits if v.id == VISIT)


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(200):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    raise AssertionError("never reached")


@cache
def wat_at_counter() -> engine.State:
    """Everyone before him let go, until Wat is at the counter on day 40."""
    return until(engine.new_game(1, WORLD), lambda s: engine.counter(s, WORLD) == VISIT)


def on_wall(state: engine.State, ring: str) -> bool:
    return any(h.ring == ring for h in state.wall)


def served(outcome: str) -> engine.State:
    [condition] = [c for c, rs in LIB.cases[VISIT].treats.items() if outcome in rs]
    return engine.apply(wat_at_counter(), engine.Serve(VISIT, condition, outcome), WORLD)


def test_wat_brings_three_rings_on_day_forty_one_due_in_two_days_and_two_on_one_night_in_six():
    [day] = [d.day for d in LIB.content.days.played if VISIT in d.beats[engine.Slot.MORNING]]
    assert (day, visit().hangs, visit().due_in_days) == (40, RINGS, 3)
    rings = {r.id: r for r in LIB.content.rings}
    falls_due = [WORLD.calendar.next_on(day, *(rings[r].due or (0, 0))) for r in RINGS]
    assert falls_due == [42, 46, 46]
    assert [engine.holds_through(WORLD, engine.Hung(r, d)) for r, d in zip(RINGS, falls_due)] == [42, 46, 46]


def test_the_chart_reads_to_the_almswoman_and_both_verbs_answer_it():
    case = LIB.cases[VISIT]
    verdict = check_case(case)
    assert verdict.ok and verdict.min_reading >= 2
    assert {w.remedy for w in winners(case)} == {"alms_lapse", "alms_release"}
    replies = visit().on_outcome
    assert {o for o, r in replies.items() if r.meets == "real_problem"} == {"alms_lapse", "alms_release"}
    assert {r.meets for o, r in replies.items() if not o.startswith("alms_")} == {"request"}


def test_every_ring_can_be_let_go_or_released_and_each_releasing_is_its_own_rings():
    replies = visit().on_outcome
    for ring in RINGS:
        verb = ring.removeprefix("sedge_")
        lapse, release = replies[f"{verb}_lapse"], replies[f"{verb}_release"]
        assert (lapse.releases, lapse.works, lapse.hands_over) == (None, None, None)
        assert release.releases is not None and LIB.unthreadings[release.releases].ring == ring


def test_letting_the_almswomans_ring_go_hangs_all_three_and_earns_the_most_trust():
    after = served("alms_lapse")
    assert dict(after.results)[VISIT] == "alms_lapse"
    assert engine.trust(after, "wat") == engine.trust(wat_at_counter(), "wat") + 2
    assert [(h.ring, h.due) for h in after.wall if h.ring in RINGS] == [(r, d) for r, d in zip(RINGS, (42, 46, 46))]


def test_left_unrenewed_her_ring_gives_way_as_day_47_begins():
    state = until(served("alms_lapse"), lambda s: s.day == 46 and s.slot is engine.Slot.NIGHT)
    assert on_wall(state, "sedge_alms")
    after = engine.apply(state, engine.EndSlot(), WORLD)
    assert not on_wall(after, "sedge_alms") and ("sedge_alms", "lapsed") in after.released


def test_releasing_her_takes_the_night_and_the_next_morning_and_ends_her_keeping():
    state = until(served("alms_release"), lambda s: s.slot is engine.Slot.NIGHT)
    [work] = engine.release_work(state, WORLD)
    assert (work.visit, work.ring, work.sleeps, work.refused) == (VISIT, "sedge_alms", 41, None)
    plan = unthread.winners(LIB.unthreadings[work.release].case)[0]
    after = engine.apply(state, engine.Unthread(VISIT, plan), WORLD)
    assert dict(after.results)[VISIT] == "almswoman_freed" and after.slept == (41,)
    assert not on_wall(after, "sedge_alms") and ("sedge_alms", "released") in after.released
    assert engine.trust(after, "wat") == engine.trust(wat_at_counter(), "wat") + 2


def test_a_releasing_promised_and_not_done_breaks_wats_trust():
    state = until(served("alms_release"), lambda s: s.day >= 44)
    assert dict(state.results)[VISIT] == "none"
    assert engine.trust(state, "wat") == engine.trust(wat_at_counter(), "wat") - 1


def test_a_shipped_one_tap_case_lists_exactly_the_charms_the_command_takes_off():
    """The cheap cases only: `maud_whole`'s solve alone takes over a second."""
    releases = LIB.world().releases
    for case_id in ("sedge_ferry_release", "sedge_alms_release", "gran_undone", "kit_whole"):
        release = releases[case_id]
        assert release.one_tap(), case_id
        assert release.takes_off() == release.unthread(()).taken != (), case_id
    assert releases["sedge_girl_release"].takes_off() == ()
