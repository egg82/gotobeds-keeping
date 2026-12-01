"""Abner's first visit as shipped (story bible, "Abner Thew", visit 1, and "The regulars", Wilf): he asks for something
to make Maud sleep; the chart shows she is kept, so the real answer is a releasing, the first, worked at night through
its guided First and paid in the next morning's sleep. Wilf's eels die the week after, only if she was released."""
from dataclasses import replace

from gotobeds_app.content import load_content
from gotobeds_app.engine import EndSlot, Next, Serve, State, Unthread, World, apply, counter, new_game, release_work, trust
from gotobeds_app.minigames.diagnosis import check_case, winners
from gotobeds_app.minigames.ring.unthread import Plan, Take, reading

LIB = load_content()
VISIT = "abner_maud_sleep"
RELEASE = "maud_nights"


def abner_at_counter(world: World) -> State:
    state = new_game(1, world)
    while counter(state, world) != VISIT:
        state = apply(state, EndSlot(), world)
    return state


def to_night(state: State, world: World) -> State:
    while state.slot.value != "night":
        state = apply(state, EndSlot(), world)
    return state


def guided_plan() -> tuple[str, ...]:
    guide = LIB.unthreadings[RELEASE].case.guide
    assert guide is not None
    return tuple(s.act.charm for s in guide.steps if isinstance(s.act, Take))


def test_abner_is_a_patron_on_day_31_who_brings_mauds_ring() -> None:
    [abner] = [v for v in LIB.content.villagers if v.id == "abner"]
    [day] = [d for d in LIB.content.days.played if any(VISIT in beats for beats in d.beats.values())]
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    [ring] = [r for r in LIB.content.rings if r.id == "maud"]
    assert (abner.role, day.day, visit.due_in_days, visit.hangs) == ("patron", 31, 4, ("maud",))
    assert (ring.villager, ring.holders, LIB.unthreadings[RELEASE].ring) == ("abner", ("abner",), "maud")
    assert (ring.calling_back, ring.due, ring.threading) == (True, None, None)


def test_the_chart_reads_to_the_releasing_and_sleep_tea_is_the_request() -> None:
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    case = LIB.cases[visit.case or ""]
    assert check_case(case).ok
    [won] = winners(case)
    real = visit.on_outcome[case.remedy(won.remedy).outcome]
    assert (real.meets, real.releases) == ("real_problem", RELEASE)
    assert visit.on_outcome["abner_sleep_tea"].meets == "request"


def test_the_guided_release_frees_her_nights_sleeps_through_the_morning_and_leaves_her_kept() -> None:
    world = LIB.world()
    state = abner_at_counter(world)
    [won] = winners(LIB.cases["abner_maud_sleep"])
    state = to_night(apply(state, Serve(VISIT, won.condition, won.remedy), world), world)
    [work] = release_work(state, world)
    assert (work.release, work.ring, work.sleeps, work.refused) == (RELEASE, "maud", state.day + 1, None)
    after = apply(state, Unthread(VISIT, guided_plan()), world)
    assert dict(after.results)[VISIT] == "maud_sleeps"
    assert after.slept == (state.day + 1,) and trust(after, "abner") > 0
    assert [h.ring for h in after.wall] == [h.ring for h in state.wall] and "maud" in [h.ring for h in after.wall]


def test_mauds_ring_carries_abners_later_releasings_in_the_bibles_order() -> None:
    """Each later releasing starts from the ring as the one before left it, and frees the next of her subjects while
    the rest stay held: her days (visit 2), her years (visit 3), then Maud herself (visit 4, the whole releasing).
    Four subjects that all start held is why her ring has nine places."""
    case = LIB.unthreadings[RELEASE].case
    taken = guided_plan()
    later = [(("taper", "ring_gold"), "twelfth"), (("nail",), "years"), (("grass",), "maud")]
    freed = ["nights"]
    for plan, subject in later:
        left = tuple(c for c in case.charms if c.id not in taken)
        named = {c.names for c in left}
        freed.append(subject)
        step = replace(case, charms=left, subjects=tuple(s for s in case.subjects if s.id in named),
                       frees=tuple(f for f in freed if f in named), hours=len(plan), guide=None)
        assert reading(step, Plan(plan)).status == "released", subject
        taken = (*taken, *plan)
    assert len(case.charms) == 9 and {s.id for s in case.subjects} == set(freed)


def _wilf_on_day_40(state: State, world: World) -> str:
    """Which of Wilf's eel beats comes to the counter after day 31, and on what day: day 40, in either branch."""
    while state.day <= 31 or counter(state, world) not in ("wilf_eels_dead", "wilf_eels_still"):
        state = apply(state, Next() if state.day > 31 and counter(state, world) else EndSlot(), world)
    return f"{state.day}:{counter(state, world)}"


def test_wilfs_eels_die_the_week_after_the_release() -> None:
    world = LIB.world()
    state = abner_at_counter(world)
    [won] = winners(LIB.cases["abner_maud_sleep"])
    night = to_night(apply(state, Serve(VISIT, won.condition, won.remedy), world), world)
    assert _wilf_on_day_40(apply(night, Unthread(VISIT, guided_plan()), world), world) == "40:wilf_eels_dead"


def test_without_a_release_the_eels_are_still_alive() -> None:
    world = LIB.world()
    state = apply(abner_at_counter(world), Serve(VISIT, "maud_restless", "sleep_tea_maud"), world)
    assert _wilf_on_day_40(state, world) == "40:wilf_eels_still"
