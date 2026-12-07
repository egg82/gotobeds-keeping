"""The regulars' callings-back after Moss as shipped (#302): Ivy's wedding ring on day 185, Amos's church bell on day 215
and Josiah's late wife's shawl on day 261, Tuesday's cart. Each comes only once Wat's First was sealed, keyed as Moss is
on `wat_teaches_calling`, so a late teaching on day 246 skips the two dated before it and still brings the shawl. Each is
an ask that can be turned down and is echoed, each bottle adds one idea (narrowing, the mirror, then both earlier ideas
with sundew), and each sealing pays a keeping's years and hangs a kept thing's ring. Each test starts from a state on
the day it needs."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    SLOT_HOURS, CallBack, Choose, Decline, Next, Slot, Source, State, apply, counter, keeping_price, years_spent,
)
from gotobeds_app.minigames import bottle

LIB = shipped()
WORLD = LIB.world()
DAYS = {b: (d.day, slot) for d in LIB.content.days.played for slot, beats in d.beats.items() for b in beats}
FIRST = ("wat_teaches_calling", "browband_called")
CASES = (("ivy_ring", 185, Slot.MORNING, "ivy_ring_owed", "wedding_ring", ("water", "braid", "honey")),
         ("amos_bell", 215, Slot.AFTERNOON, "amos_bell_owed", "church_bell", ("mere", "mirror", "honey")),
         ("josiah_shawl", 261, Slot.MORNING, "josiah_shawl_owed", "shawl", ("sundew", "fen", "thread", "honey")))


def at(day: int, slot: Slot = Slot.MORNING, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=slot, hours_left=SLOT_HOURS[slot], turn=0), **fields)


def beats_at_counter(state: State) -> list[str]:
    out: list[str] = []
    while (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


def test_the_cases_fall_on_the_rulings_days_and_ramp_two_items_at_a_time_under_the_ceiling() -> None:
    assert [DAYS[v] for v, *_ in CASES] == [(185, Slot.MORNING), (215, Slot.AFTERNOON), (261, Slot.MORNING)]
    assert DAYS["bryony_fen_edge"] == (261, Slot.AFTERNOON)
    assert [DAYS[f"echo_{v}"][0] for v, *_ in CASES] == [215, 246, 276]
    order = ("wat_browband", "hob_moss", "ivy_ring", "amos_bell", "josiah_shawl")
    assert [len(LIB.callings[c].case.items) for c in order] == [3, 3, 4, 4, 5]
    assert max(len(LIB.callings[c].case.items) for c in order) <= 6  # the bottle's ceiling


def test_each_comes_only_once_wats_first_was_sealed() -> None:
    for visit, day, slot, *_ in CASES:
        assert visit in beats_at_counter(at(day, slot, results=(FIRST,))), visit
        for result in ("none", "declined", "left", "unmet"):
            assert visit not in beats_at_counter(at(day, slot, results=(("wat_teaches_calling", result),))), (visit, result)


def test_a_late_teaching_skips_the_cases_before_it_and_brings_the_shawl() -> None:
    late = (("wat_teaches_calling", "left"), ("wat_teaches_again", "browband_called"))
    assert "josiah_shawl" in beats_at_counter(at(261, results=late))
    assert "bryony_fen_edge" in beats_at_counter(at(261, Slot.AFTERNOON, results=late))
    for visit, day, slot, *_ in CASES[:2]:  # on their days the late offer has not come yet
        assert visit not in beats_at_counter(at(day, slot, results=late[:1])), visit


def test_ivys_bottle_teaches_narrowing_and_amoss_the_mirror_and_the_shawl_has_no_guide() -> None:
    ivy, amos, shawl = (LIB.callings[v].case for v, *_ in CASES)
    for case, items, kind in ((ivy, ["water", "braid"], "narrow"), (amos, ["mere", "mirror"], "turn_back")):
        assert case.guide is not None and bottle.is_teach(case.guide)
        assert [s.act for s in case.guide.steps] == [bottle.Add(i) for i in items]
        assert case.item(items[1]).kind == kind and not bottle.check_case(case).failures
    assert shawl.guide is None and shawl.subject("shawl").fen and not bottle.check_case(shawl).failures
    assert all(v[-1] in bottle.winners(LIB.callings[v[0]].case) for v in CASES)


def test_each_sealing_pays_a_keepings_years_and_hangs_a_kept_things_ring() -> None:
    for visit, day, slot, pick, ring, sealed in CASES:
        owed = apply(at(day, slot, results=(FIRST,), workings=((150, "calling_back"),)), Choose(visit, pick), WORLD)
        assert [(o.calls, o.due) for o in owed.ledger] == [(visit, day + 4)]
        night = replace(owed, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], stock=(("sundew", 1),))
        done = apply(night, CallBack(visit, sealed), WORLD)
        [hung] = [h for h in done.wall if h.ring == ring]
        assert hung.due is None and hung.called == (visit, day) and not done.ledger, visit
        assert years_spent(done, WORLD) - years_spent(night, WORLD) == keeping_price(night) == 4, visit
    assert {r.id: r.calling_back for r in LIB.content.rings if r.id == "shawl"} == {"shawl": True}


def test_the_shawls_sundew_can_be_asked_of_bryony_that_afternoon_in_time() -> None:
    owed = apply(at(261, results=(FIRST,), made=(("sleep_tea", 1),), stock=(("sleep_tea", 1),)),
                 Choose("josiah_shawl", "josiah_shawl_owed"), WORLD)
    afternoon = replace(owed, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON], beat=0)
    assert counter(afternoon, WORLD) == "bryony_fen_edge"
    asked = apply(afternoon, Source("bryony_sundew"), WORLD)
    assert [(c.day, c.sourcing) for c in asked.coming] == [(263, "bryony_sundew")] and 263 <= owed.ledger[0].due


def test_turning_each_down_is_echoed_once_and_only_then() -> None:
    for visit, day, slot, *_ in CASES:
        declined = apply(at(day, slot, results=(FIRST,)), Decline(visit), WORLD)
        assert dict(declined.results)[visit] == "declined"
        echo_day = DAYS[f"echo_{visit}"]
        assert f"echo_{visit}" in beats_at_counter(at(*echo_day, results=declined.results)), visit
        assert f"echo_{visit}" not in beats_at_counter(at(*echo_day, results=(FIRST,))), visit
