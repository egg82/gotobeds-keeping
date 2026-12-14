"""Amos and Ivy can never both stand `gave_comfrey` on day 12's morning (#1109), so the echo pair never meets the state
where an ordered rule would play `echo_break_12a` for two hand-overs. Each `gave_comfrey` hands over a camphor ointment,
made from camphor, and the only camphor is the cart's lump: the lots on days 1 to 11 bring fewer lumps than the two
ointments need, and nothing else brings camphor or the ointment. Each control plants a second source and sees it."""
from dataclasses import replace

from gotobeds_app.engine import World
from gotobeds_app.engine.supply.lots import lots_on
from tests.sim_contract.lib import library

PAIR = 12
CHILBLAINS = ("amos_hands_chilblains", "ivy_hands_chilblains")
CAMPHOR, OINTMENT = "camphor", "camphor_ointment"


def _brought(pairs: tuple[tuple[str, int], ...]) -> int:
    return sum(n for x, n in pairs if x in (CAMPHOR, OINTMENT))


def ointments_by(world: World, last_day: int) -> int:
    """The most camphor ointments the shop can hold by `last_day`: what it starts with, plus one for each lot of camphor
    each recipe can turn into one (a lot is bought once a day)."""
    c = world.content
    on_cart = {(s.id, d): _brought(s.brings) for d in range(1, last_day + 1) for s in lots_on(world, d)}
    lumps = sum(on_cart.values()) + sum(x.on_hand for x in c.ingredients if x.id == CAMPHOR)
    per = min(dict(r.inputs).get(CAMPHOR, 0) for r in c.recipes if r.makes == OINTMENT)
    assert per >= 1
    return lumps // per + sum(x.on_hand for x in c.remedies if x.id == OINTMENT)


def other_sources(world: World) -> list[str]:
    """Everything outside the cart's event lots that brings camphor or the ointment."""
    c = world.content
    return [*(s.id for s in c.sourcing if s.supply.kind != "event" and _brought(s.brings)),
            *(r.id for r in c.recipes if r.makes == CAMPHOR),
            *(v.id for v in c.visits if {CAMPHOR, OINTMENT} & set(v.offers)),
            *(t.id for v in c.visits for r in v.on_outcome.values() for t in r.terms if _brought(t.brings))]


def test_both_comfrey_hand_overs_want_the_ointment() -> None:
    world = library().world()
    for visit in CHILBLAINS:
        assert world.content.visit_by_id[visit].on_outcome["gave_comfrey"].hands_over == OINTMENT


def test_days_1_to_11_hold_too_little_camphor_for_both_promises() -> None:
    world = library().world()
    assert other_sources(world) == []
    assert ointments_by(world, PAIR - 1) < len(CHILBLAINS)


def test_control_a_second_lump_would_cover_both() -> None:
    world = library().world()
    lots = tuple(replace(s, brings=((CAMPHOR, 2),)) if s.id == "cart_camphor" else s for s in world.content.sourcing)
    assert ointments_by(replace(world, content=replace(world.content, sourcing=lots)), PAIR - 1) >= len(CHILBLAINS)


def test_control_an_ointment_on_the_shelf_would_cover_both() -> None:
    world = library().world()
    shelf = tuple(replace(r, on_hand=1) if r.id == OINTMENT else r for r in world.content.remedies)
    assert ointments_by(replace(world, content=replace(world.content, remedies=shelf)), PAIR - 1) >= len(CHILBLAINS)


def test_control_a_forager_bringing_camphor_is_another_source() -> None:
    world = library().world()
    forage = next(s for s in world.content.sourcing if s.supply.kind == "forage")
    lots = tuple(replace(s, brings=((CAMPHOR, 1),)) if s is forage else s for s in world.content.sourcing)
    assert other_sources(replace(world, content=replace(world.content, sourcing=lots))) == [forage.id]
