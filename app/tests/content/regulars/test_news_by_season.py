"""A regular's news by season (#636): a line that tells what happened on the first days waits until it has, and a line
keyed on a season is said only in that season."""
from dataclasses import replace

from gotobeds_app.engine import SLOT_HOURS, News, Open, Slot, State, holds, request_lines
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()


def at(day: int) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0))


def candidate(speaker: str, line: str) -> News:
    return next(n for v in WORLD.content.villagers if v.id == speaker for n in v.news if n.line == line)


def test_hobs_heifer_is_not_news_until_josiahs_cart_has_brought_her() -> None:
    heifer = candidate("hob", "hob_news_heifer_bought")
    assert [holds(at(d), WORLD, heifer.when) for d in (1, 2, 3, 13)] == [False, False, True, True]
    assert not holds(at(14), WORLD, heifer.when), "and it is a winter line"


def test_a_season_line_is_said_by_a_customer_in_its_season_and_not_after() -> None:
    visit = next(v for v in WORLD.content.visits if v.villager == "amos" and v.news and v.kind == "diagnosis")
    assert request_lines(at(4), WORLD, visit)[-1] in {"amos_news_clock", "amos_news_old_hundredth"}
    assert request_lines(at(100), WORLD, visit)[-1] not in {"amos_news_clock", "amos_news_old_hundredth"}


def test_hobs_flooded_drove_is_said_in_winter_and_thaw_and_not_in_a_dry_season() -> None:
    flood = next(n for n in WORLD.content.visit_by_id["hob_stomach_chill"].news if n.line == "hob_stomach_chill_news")
    assert [holds(at(d), WORLD, flood.when) for d in (5, 40, 330)] == [True, True, True]
    assert [holds(at(d), WORLD, flood.when) for d in (150, 250)] == [False, False]


def test_the_basin_on_josiahs_step_is_harvest_news_while_his_cough_is_still_open_or_owed() -> None:
    basin = candidate("josiah", "josiah_news_sedge_basin")
    harvest = next(d for d in range(1, 430) if WORLD.calendar.facts(d).season == "harvest")
    cough = "josiah_fog_cough"
    standing = {"open": (Open(cough, harvest),), "owed": (Open(cough, harvest, outcome="josiah_syrup", owes="fog_syrup"),)}
    assert {k: holds(replace(at(harvest), ledger=v), WORLD, basin.when) for k, v in standing.items()} == {"open": True, "owed": True}
    assert not holds(at(harvest), WORLD, basin.when), "a cough that never came up leaves the basin to the thaw's broth line"
