"""Wat's first visit as shipped (story bible, "Wat Fenner", visit 1): he asks for Kit's keeping renewed, the chart shows
the knot tight until Michaelmas and a boy who wants it to stop, and both answers play: renew anyway and thread the ring
at night for the years, or tell him what the chart showed."""
from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    EndSlot, Serve, State, Thread, World, apply, counter, is_due, new_game, night_work, trust, years_spent,
)
from gotobeds_app.minigames.diagnosis import check_case, winners
from gotobeds_app.minigames.ring import Place
from tests.guided import unheld

LIB = shipped()
VISIT = "wat_kit_renewal"


def wat_at_counter(world: World) -> State:
    """Bryony and the week let go, until Wat is at the counter."""
    state = new_game(1, world)
    while counter(state, world) != VISIT:
        state = apply(state, unheld(state, world, EndSlot()), world)
    return state


def guided_ring() -> tuple[str, ...]:
    guide = LIB.threadings["kit_keeping"].guide
    assert guide is not None
    places = [s.act for s in guide.steps if isinstance(s.act, Place)]
    return tuple(p.charm for p in sorted(places, key=lambda p: p.at))


def test_wat_is_a_patron_who_comes_after_week_one_with_kits_ring() -> None:
    [wat] = [v for v in LIB.content.villagers if v.id == "wat"]
    [day] = [d for d in LIB.content.days.played if any(VISIT in beats for beats in d.beats.values())]
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    [ring] = [r for r in LIB.content.rings if r.id == "kit"]
    assert wat.role == "patron" and day.day > 7
    assert (visit.due_in_days, visit.hangs, ring.villager, ring.threading) == (3, ("kit",), "wat", "kit_keeping")


def test_the_chart_reads_to_telling_him_and_renewing_is_the_request() -> None:
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    case = LIB.cases[visit.case or ""]
    assert check_case(case).ok
    assert {w.remedy for w in winners(case)} == {"tell_kit", "kit_asks_first"}
    told = visit.on_outcome["wat_told"]
    assert visit.on_outcome["wat_kit_to_ask"].meets == "real_problem" and visit.on_outcome["wat_kit_to_ask"].works is None
    renew = visit.on_outcome["wat_renew"]
    assert told.meets == "real_problem" and told.works is None
    assert (renew.meets, renew.works) == ("request", "kit")


def test_telling_him_spends_no_years_and_earns_the_most_trust() -> None:
    world = LIB.world()
    state = wat_at_counter(world)
    won = next(w for w in winners(LIB.cases["wat_kit_keeping"]) if w.remedy == "tell_kit")
    after = apply(state, Serve(VISIT, won.condition, won.remedy), world)
    assert (dict(after.results)[VISIT], years_spent(after, world), trust(after, "wat")) == ("wat_told", 0, 2)
    [hung] = after.wall
    assert hung.ring == "kit" and not is_due(after, hung)


def test_renewing_anyway_is_threaded_at_night_for_three_years_and_changes_nothing_on_the_wall() -> None:
    world = LIB.world()
    state = apply(wat_at_counter(world), Serve(VISIT, "keeping_slack", "renew"), world)
    while state.slot.value != "night":
        state = apply(state, EndSlot(), world)
    [work] = night_work(state, world)
    assert (work.ring, work.years, work.refused) == ("kit", 3, None)
    after = apply(state, Thread(VISIT, guided_ring()), world)
    assert (dict(after.results)[VISIT], years_spent(after, world), trust(after, "wat")) == ("kit_kept", 3, 1)
    assert after.wall == state.wall


def test_renewal_promised_and_not_done_breaks_wats_trust() -> None:
    world = LIB.world()
    state = apply(wat_at_counter(world), Serve(VISIT, "keeping_slack", "renew"), world)
    due = state.ledger[-1].due
    while state.day <= due:
        state = apply(state, EndSlot(), world)
    assert (dict(state.results)[VISIT], trust(state, "wat"), years_spent(state, world)) == ("none", -1, 0)
