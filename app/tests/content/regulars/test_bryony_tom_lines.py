"""Bryony's and Tom's lines read true on the route the player took (#1090): Tom coughs on the cough routes and his news
settles the wedding a year on; Bryony speaks of Gran's church only while there is a wedding to walk into; a plea let go on
day 46 still gets a wedding scene; her birthday ask and her grey-hair line know Gran is dead once she is; her day-46
replies are her own, not day 4's again. Each run plays the shipped content with the steered simulator player."""
from collections.abc import Callable
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.engine.counter.customers import holding
from gotobeds_app.engine.counter.news import opening_lines
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run
from tests.content.test_wat_later_visits import morning

LIB = shipped()
WORLD = LIB.world()
CONTENT = WORLD.content
COUGH = (("bryony_tom_cough", "tom_cough"),)
COUGH_LATE = (("bryony_tom_cough", "bryony_settled"), ("bryony_tom_again", "tom_cough_again"))
GRAN_DEAD = (("bryony_keep_gran", "declined"), ("bryony_keep_cottage", "bryony_asked_cottage"))


@cache
def run(aims: tuple[Aim, ...], day: int, renews: bool = True) -> Run:
    chooser = steered(aims)
    if not renews:
        chooser = _no_renewals(chooser)
    return play(LIB, 1, "steered", day, using=chooser, checked=False)


def _no_renewals(chooser: Callable[..., engine.Command]) -> Callable[..., engine.Command]:
    """The steered player, ending the slot where it would renew a keeping: no years are spent before day 72."""
    def choose(state: engine.State, library: object, world: engine.World, rng: object) -> engine.Command:
        command = chooser(state, library, world, rng)
        return engine.EndSlot() if isinstance(command, engine.Renew) else command
    return choose


def opening(state: engine.State, visit: str) -> tuple[str, ...]:
    return opening_lines(state, WORLD, CONTENT.visit_by_id[visit])


def news_days(state: engine.State, villager: str, line: str, days: range) -> list[int]:
    """The days in `days` on which a news entry of `villager` saying `line` holds in `state`."""
    entries = [n for p in CONTENT.villagers if p.id == villager for n in p.news if n.line == line]
    assert entries, line
    return [d for d in days if any(holds(replace(state, day=d), WORLD, n.when) for n in entries)]


def test_on_the_cough_route_tom_coughs_at_his_door_and_on_lady_day_and_comes_back_after() -> None:
    done = run(COUGH, 55)
    results = dict(done.state.results)
    assert done.failures == () and results["bryony_tom_cough"] == "tom_cough"
    assert results.get("tom_lady_day_cough") == "seen" and "tom_lady_day" not in results
    door = opening(done.state, "tom_bottle")
    assert door[0] == "tom_bottle_coughs" and "tom_bottle_cottage_cough" in door and "tom_bottle_cottage" not in door
    assert CONTENT.customers is not None
    toms = {i for i, c in enumerate(CONTENT.customers.pool) if CONTENT.visit_by_id[c.visit].villager == "tom"}
    assert toms and toms <= holding(done.state, WORLD), "Tom's pool opens after Lady Day on this route too"
    assert news_days(done.state, "tom", "tom_news_cough_gone", range(55, 80))


def test_on_the_late_cough_route_tom_is_well_at_his_door_and_coughs_on_lady_day() -> None:
    done = run(COUGH_LATE, 55)
    results = dict(done.state.results)
    assert done.failures == () and results["bryony_tom_again"] == "tom_cough_again"
    assert results.get("tom_lady_day_cough_late") == "seen" and "tom_lady_day" not in results
    assert "tom_bottle_cottage" in opening(done.state, "tom_bottle") and "tom_bottle_coughs" not in opening(done.state, "tom_bottle")
    assert news_days(done.state, "tom", "tom_news_cough_gone", range(55, 80))


def test_with_no_cough_tom_passes_on_lady_day_and_his_cough_news_never_comes() -> None:
    done = run((("bryony_tom_cough", "bryony_settled"), ("bryony_tom_again", "none")), 55)
    results = dict(done.state.results)
    assert done.failures == () and results.get("tom_lady_day") == "seen"
    assert results.get("bryony_married_none") == "seen", "the plea let go on day 46 still gets its wedding scene"
    assert news_days(done.state, "tom", "tom_news_cough_gone", range(55, 120)) == []


def test_the_stiff_door_news_leans_on_the_lady_day_passing_so_never_plays_when_that_scene_did_not() -> None:
    entry = next(n for n in CONTENT.visit_by_id["tom_ache_stiff"].news if n.line == "tom_ache_stiff_news")
    def plays(results: tuple[tuple[str, str], ...]) -> bool:
        return holds(morning(60, results=results), WORLD, entry.when)

    assert plays((("tom_lady_day", "seen"),))
    assert not plays(()) and not plays((("tom_lady_day_cough", "seen"),))


def test_on_day_23_bryony_speaks_of_church_only_while_a_wedding_is_on() -> None:
    for aims, said in ((COUGH, "bryony_gran_church_cough"), ((("bryony_tom_cough", "bryony_told"),), "bryony_gran_church_off"),
                       ((("bryony_tom_cough", "bryony_settled"),), "bryony_gran_church")):
        done = run(aims, 24)
        lines = opening(done.state, "bryony_keep_gran")
        assert done.failures == () and [x for x in lines if x.startswith("bryony_gran_church")] == [said], aims


def test_her_day_46_replies_are_not_her_day_4_ones() -> None:
    first, again = (CONTENT.visit_by_id[v].on_outcome for v in ("bryony_tom_cough", "bryony_tom_again"))
    assert (again["tom_cough_again"].line, again["bryony_settled_again"].line) == ("bryony_takes_cough_week", "bryony_takes_drops_week")
    assert {first["tom_cough"].line, first["bryony_settled"].line}.isdisjoint({again["tom_cough_again"].line, again["bryony_settled_again"].line})


def test_after_grans_funeral_bryonys_birthday_ask_names_her() -> None:
    done = run(GRAN_DEAD, 90)
    results = dict(done.state.results)
    assert done.failures == () and "bryony_asks_seventeen" in results and results["bryony_keep_gran"] == "declined"
    lines = opening(done.state, "bryony_asks_seventeen")
    assert "bryony_eighteen_soon_gran" in lines and "bryony_eighteen_soon" not in lines


def test_with_no_years_spent_before_the_funeral_the_grey_hair_line_speaks_of_gran_as_gone() -> None:
    done = run(GRAN_DEAD, 100, renews=False)
    results = dict(done.state.results)
    assert done.failures == () and results.get("bryony_grey_hair_gran_gone") == "seen" and "bryony_grey_hair" not in results
