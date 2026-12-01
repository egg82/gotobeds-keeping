"""A forager's sourcing (`engine/supply/source.py`): asked for while the forager's visit is at the counter, paid at
once, brought `arrives_in_days` later at dawn and shown on the calendar for that day (`supply/schedule.py`); and a
patron's payment on a reply (`Reply.pays`, put in stock as the visit concludes). Wilf is the forager here."""
from typing import Any

from gotobeds_app.content import check_content
from gotobeds_app.engine import (
    Arrival, Coming, HandOver, Next, Serve, Slot, Source, WaitFor, World, apply, content_from_data, offers, schedule,
)

from tests.source_contract import build as sb
from tests.visits_contract import build as vb


def test_offered_only_while_the_forager_is_at_the_counter() -> None:
    w = sb.forage_world()
    start = vb.start(w)
    assert [(o.sourcing.id, o.refused) for o in offers(start, w)] == [("ask", None)]
    gone = apply(start, Next(), w)
    assert offers(gone, w) == ()
    sb.refuses(gone, Source("ask"), w, "not_today")
    afternoon = sb.until(gone, w, 1, Slot.AFTERNOON)
    assert "ask" not in [o.sourcing.id for o in offers(afternoon, w)]
    sb.refuses(afternoon, Source("ask"), w, "not_today")


def test_another_villager_at_the_counter_is_not_the_forager() -> None:
    data = sb.forage_data({**sb.ASK, "from": {"kind": "forage", "villager": "ann"}})
    data["villagers"].append({"id": "ann", "name": "Ann", "role": "patron", "source": "draft"})
    data["ingredients"][-1] = {**sb.MOSS, "from": [{"kind": "forage", "villager": "ann"}]}
    w = World(vb.calendar(), content_from_data(data), vb.cases())
    assert offers(vb.start(w), w) == ()
    sb.refuses(vb.start(w), Source("ask"), w, "not_today")


def test_a_guided_visit_by_the_forager_offers_nothing_to_ask() -> None:
    data = sb.forage_data()
    data["visits"] = [{**v, "guided": True} for v in data["visits"]]
    w = World(vb.calendar(), content_from_data(data), vb.cases())
    assert offers(vb.start(w), w) == ()
    sb.refuses(vb.start(w), Source("ask"), w, "not_today")


def test_asking_pays_now_and_brings_later() -> None:
    w = sb.forage_world()
    start = vb.start(w)
    after = apply(start, Source("ask"), w)
    assert start.hours_left - after.hours_left == 1
    assert (after.held("bottle"), after.held("moss")) == (0, 0)
    assert after.coming == (Coming(3, "ask"),)
    sb.refuses(after, Source("ask"), w, "not_in_stock")


def test_the_calendar_shows_it_on_its_day() -> None:
    state = sb.asked(sb.forage_world())
    days = {d.day: d.arrivals for d in schedule(state, sb.forage_world()).certain}
    assert Arrival("forage", "wilf", ("moss",)) in days[3]
    assert all(a.by != "forage" for d in (1, 2) for a in days[d])


def test_it_arrives_at_the_dawn_of_its_day_and_once() -> None:
    w = sb.forage_world()
    state = sb.asked(w)
    day2 = sb.until(state, w, 2)
    assert day2.held("moss") == 0
    day3 = sb.until(day2, w, 3)
    assert day3.held("moss") == 1
    assert Arrival("forage", "wilf", ("moss",)) in schedule(day3, w).certain[0].arrivals
    day4 = sb.until(day3, w, 4)
    assert (day4.held("moss"), day4.coming) == (1, ())


def test_a_wait_past_its_day_still_brings_it() -> None:
    w = sb.forage_world()
    landed = apply(sb.asked(w), WaitFor("fri"), w)  # one dawn, on day 5, past the moss's day 3
    assert (landed.day, landed.held("moss"), landed.coming) == (5, 1, ())


def test_a_reply_that_pays_puts_it_in_stock_as_the_visit_concludes() -> None:
    w = sb.forage_world(pays={"root": 2}, tea=1)
    owed = sb.owe(w)
    assert owed.held("root") == 0
    done = apply(owed, HandOver("d_owe"), w)
    assert done.held("root") == 2


def test_a_reply_that_pays_puts_it_in_stock_when_served_outright() -> None:
    data = sb.forage_data()
    data["visits"] = [{**sb.D_OWE, "on_outcome": {"cured_a": {"meets": "real_problem", "line": "l_out", "pays": {"fern": 1}}}}]
    w = World(vb.calendar(), content_from_data(data), vb.cases())
    assert apply(vb.start(w), Serve("d_owe", "c1", "r1"), w).held("fern") == 1


def _problems(data: dict[str, Any]) -> list[tuple[str, str]]:
    found = check_content(content_from_data(data), vb.calendar(), {})
    return [(p.where, p.reason) for p in found if p.where.startswith(("sourcing", "ingredients", "visits[0].on_outcome"))]


def test_the_forage_shape_is_sound() -> None:
    assert _problems(sb.forage_data(pays={"root": 1})) == []


def test_forage_checks() -> None:
    assert ("sourcing[3].arrives_in_days", "past_certain_days") in _problems(sb.forage_data({**sb.ASK, "arrives_in_days": 3}))
    assert ("sourcing[3].from", "unknown_id") in _problems(sb.forage_data({**sb.ASK, "from": {"kind": "forage", "villager": "nobody"}}))
    late_bed = {**sb.SOURCING[0], "arrives_in_days": 1}
    data = sb.forage_data()
    data["sourcing"] = [late_bed, *data["sourcing"][1:]]
    assert ("sourcing[0].arrives_in_days", "not_forage") in _problems(data)
    data = sb.forage_data()
    data["sourcing"] = data["sourcing"][:3]
    assert ("ingredients[3].from[0]", "no_sourcing") in _problems(data)
    assert ("visits[0].on_outcome.cured_a.pays.ghost", "unknown_id") in _problems(sb.forage_data(pays={"ghost": 1}))
