"""The daylight checks on the shipped content (`content/daylight/checks.py`): no problem as it stands, a goal that reaches
an animal or a villager or a thing is `not_harm`, and a day that gives a front slot more customers and forms than the
busiest slot of any day goes red, its customers counted after the forms displace them; the shipped bottle days are
measured to sit well inside it."""
from collections.abc import Mapping
from dataclasses import replace

from gotobeds_app.content import Problem
from gotobeds_app.content.daylight import check_daylight
from gotobeds_app.engine import Daylit, Slot
from gotobeds_app.services import shipped


def _forms() -> dict[str, Mapping[str, Daylit]]:
    return {"bottle": dict(shipped().callings), "knot": shipped().world().knots}


def _bottle_days() -> list[tuple[int, int, str]]:
    """Each shipped played day that places a daylight form: its index, the day and the slot."""
    content = shipped().content
    forms = {v.id for v in content.visits if any(r.daylight is not None for r in v.on_outcome.values())}
    return [(i, d.day, s.value) for i, d in enumerate(content.days.played) for s, beats in d.beats.items() if forms & set(beats)]


def test_the_shipped_content_passes() -> None:
    assert check_daylight(shipped().content, _forms()) == ()


def test_the_shipped_bottle_days_sit_on_afternoons_with_no_customers_in_them() -> None:
    days = shipped().content.days.played
    placed = _bottle_days()
    assert [d for _, d, _ in placed] == [10, 30, 46, 89, 176, 215] and {s for _, _, s in placed} == {"afternoon"}
    assert [days[i].customers.get(Slot.AFTERNOON, 0) for i, _, _ in placed] == [0] * 6
    assert max(n for d in days for n in d.customers.values()) == 3


def test_a_goal_that_reaches_an_animal_goes_red() -> None:
    lib = shipped()
    case = lib.callings["wilf_step"]
    subjects = tuple(replace(s, kind="animal") if s.id in case.case.goal.comes else s for s in case.case.subjects)
    planted = {**lib.callings, "wilf_step": replace(case, case=replace(case.case, subjects=subjects))}
    [found] = check_daylight(lib.content, {"bottle": planted})
    visit = next(i for i, v in enumerate(lib.content.visits) if v.id == "wilf_bottle")
    assert found == Problem(f"visits[{visit}].on_outcome.wilf_step_made.daylight.case", "not_harm", ("animal",))


def test_a_form_takes_a_customers_place_and_more_forms_than_the_busiest_slot_go_red() -> None:
    lib = shipped()
    i, _, _ = _bottle_days()[0]
    days = list(lib.content.days.played)
    days[i] = replace(days[i], customers={Slot.MORNING: 3, Slot.AFTERNOON: 3})
    content = replace(lib.content, days=replace(lib.content.days, played=tuple(days)))
    assert check_daylight(content, _forms()) == (), "3 written, one displaced by the form: 2 + 1"
    four = ("wilf_bottle", "hob_bottle", "tom_bottle", "josiah_bottle")
    days[i] = replace(days[i], beats={**days[i].beats, Slot.AFTERNOON: four}, customers={Slot.MORNING: 3})
    planted = replace(content, days=replace(content.days, played=tuple(days)))
    assert check_daylight(planted, _forms()) == (Problem(f"days.played[{i}].afternoon", "over_busiest", ("4>3",)),)
