"""A villager served while the shop holds their remedy takes it then: the serve says their thanks and shows them go on
the served exit, and says nothing they would say about coming back (docs/decisions/counter.md, "A promised remedy is set
aside, and collected")."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.services import shipped

WORLD = shipped().world()
SERVE = engine.Serve("lettice_son_walks", "sleepwalking", "bedtime_tea")
VISIT = WORLD.content.visit_by_id["lettice_son_walks"]


def _day_30(**fields: object) -> engine.State:
    start = engine.State(seed=1, day=30, slot=engine.Slot.MORNING, hours_left=engine.SLOT_HOURS[engine.Slot.MORNING], turn=0)
    return replace(start, **fields)


def test_served_with_the_tea_on_the_shelf_she_thanks_you_and_goes() -> None:
    before = _day_30(stock=(("sleep_tea", 1),))
    after = engine.apply(before, SERVE, WORLD)
    said, meets = said_lines(before, after, SERVE, WORLD)
    reply = WORLD.content.visit_by_id["lettice_son_walks"].on_outcome["boy_sleep_tea"]
    assert [s.id for s in said][0] == reply.line and said[-1].id == VISIT.leaves["served"] and len(said) == 2
    assert meets == reply.meets


def test_served_with_none_she_says_what_was_promised_and_goes_owed() -> None:
    before = _day_30()
    after = engine.apply(before, SERVE, WORLD)
    said, meets = said_lines(before, after, SERVE, WORLD)
    reply = WORLD.content.visit_by_id["lettice_son_walks"].on_outcome["boy_sleep_tea"]
    assert [s.id for s in said][:-1] == list(reply.promised) and meets is None


def test_with_no_exit_of_her_own_she_goes_on_a_shared_one_naming_her_and_the_day() -> None:
    visits = tuple(replace(v, leaves={}) if v.id == VISIT.id else v for v in WORLD.content.visits)
    world = replace(WORLD, content=replace(WORLD.content, visits=visits))
    before = _day_30()
    after = engine.apply(before, SERVE, world)
    said, _ = said_lines(before, after, SERVE, world)
    text = "".join(s.text for s in said[-1].spans)
    assert said[-1].id in (world.content.exits or {})["owed"]
    assert text.startswith("Lettice ") and "the day it falls due" not in text
