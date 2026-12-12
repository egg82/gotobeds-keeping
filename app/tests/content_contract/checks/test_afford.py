"""`forgettings/afford.py`: each forgetting's cheapest burn is checked at load to be payable before it lapses, by a player
on no patron's route: the recipes offered by the due day, then an open day slot and an open night, both by the due day. A
case short of them is refused at its reply unless held in `afford_held.json`, and a held line must come off the moment its
case is in reach."""
from collections.abc import Callable
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.forgettings import afford, check_affordable, recipes_offered
from gotobeds_app.content import load
from gotobeds_app.content.load import Library
from gotobeds_app.engine import Calendar, Slot

LIB = load_content()
WORLD = LIB.world()
MAIN_RECIPES = ("sleep_tea", "salt_eel", "angelica_draught", "fog_syrup", "chestnut_bottle")
PLANTED = replace(LIB, content=replace(LIB.content, recipes=tuple(r for r in LIB.content.recipes if r.id in MAIN_RECIPES)))
PLANTED_WORLD = PLANTED.world()
WHERE = {r.forgets: f"visits[{i}].on_outcome.{k}.forgets"
         for i, v in enumerate(LIB.content.visits) for k, r in v.on_outcome.items() if r.forgets}


def check(lib: Library = LIB, data: dict[str, Any] | None = None) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_affordable(lib.content, lib.calendar, lib.forgettings, data)]


TOM_ASK, TOM_DUE = 177, 187
RECIPES_REACHED = 185


def close(monkeypatch: pytest.MonkeyPatch, shut: Callable[[int, Slot], bool]) -> None:
    was = Calendar.is_closed

    def is_closed(self: Calendar, day: int, slot: Slot, ending: str | None = None) -> bool:
        return shut(day, slot) or was(self, day, slot, ending)
    monkeypatch.setattr(Calendar, "is_closed", is_closed)


def test_the_shipped_forgettings_are_affordable_and_none_is_held() -> None:
    assert len(WHERE) >= 5, "the check scans the shipped forgettings"
    assert len(MAIN_RECIPES) == len(PLANTED.content.recipes) < len(LIB.content.recipes), "the planted set is a restriction of the shipped one"
    assert check() == [] and check(PLANTED, {"held": []}) == []


def test_every_held_line_names_a_shipped_forgetting_and_its_issue() -> None:
    assert all(h["case"] in WHERE and isinstance(h["issue"], int) for h in afford.shipped_held()["held"])


def test_a_case_whose_cheapest_burn_outruns_the_recipes_offered_is_refused_at_its_reply() -> None:
    dearer = {**LIB.forgettings, "lettice_brother": LIB.forgettings["hob_moss_gone"]}
    assert check(replace(PLANTED, forgettings=dearer)) == [(WHERE["lettice_brother"], "unaffordable", ("3>2",))]
    assert check(replace(LIB, forgettings=dearer)) == []


def test_tom_is_short_a_recipe_on_day_177_with_the_planted_set_but_is_payable_from_his_asking_day_with_the_shipped_one() -> None:
    assert len(recipes_offered(PLANTED_WORLD, TOM_ASK)) == 2 and len(recipes_offered(PLANTED_WORLD, RECIPES_REACHED)) == 3
    assert check(PLANTED, {"held": []}) == []
    assert len(recipes_offered(WORLD, TOM_ASK)) >= 3


def test_a_forgetting_whose_recipes_come_after_its_due_day_is_refused() -> None:
    def sooner(v: Any) -> Any:
        return replace(v, due_in_days=RECIPES_REACHED - TOM_ASK - 1) if any(r.forgets == "tom_bryony" for r in v.on_outcome.values()) else v
    content = replace(PLANTED.content, visits=tuple(sooner(v) for v in LIB.content.visits))
    assert check(replace(PLANTED, content=content)) == [(WHERE["tom_bryony"], "unaffordable", ("3>2",))]


def test_a_forgetting_whose_recipes_come_on_the_due_day_with_no_night_left_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)
    assert check(PLANTED) == [(WHERE["tom_bryony"], "unaffordable", (f"no_slot:{TOM_ASK + 10}",))]


def test_a_forgetting_whose_first_make_slot_falls_after_the_due_day_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is not Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)
    assert check(PLANTED) == [(WHERE["tom_bryony"], "unaffordable", (f"no_slot:{TOM_DUE}",))]


def test_a_make_on_the_day_after_the_recipes_arrive_still_pays(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: d == RECIPES_REACHED)
    assert check(PLANTED) == []


def test_a_held_case_now_in_reach_must_have_its_line_removed() -> None:
    stale = {"held": [{"case": "wilf_agnes", "issue": 303}]}
    assert check(PLANTED, stale) == [(WHERE["wilf_agnes"], "held_affordable", ("2<=2",))]
    assert check(data=stale) == [(WHERE["wilf_agnes"], "held_affordable", (f"2<={len(recipes_offered(WORLD, 85))}",))]


def test_the_loader_refuses_an_unaffordable_case(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)
    real = load.check_affordable

    def planted(_: Any, calendar: Calendar, forgettings: Any) -> Any:
        return real(PLANTED.content, calendar, forgettings)
    monkeypatch.setattr(load, "check_affordable", planted)
    with pytest.raises(ContentCheckError) as e:
        load_content()
    assert [(p.where, p.reason) for p in e.value.problems] == [(WHERE["tom_bryony"], "unaffordable")]


def test_the_recipes_offered_leave_out_a_patrons_terms_a_kept_input_and_a_recipe_not_yet_known() -> None:
    assert recipes_offered(PLANTED_WORLD, 184) == ("sleep_tea", "fog_syrup")
    assert recipes_offered(PLANTED_WORLD, 185) == ("sleep_tea", "angelica_draught", "fog_syrup")
    assert {"chestnut_bottle", "salt_eel"} <= {r.id for r in WORLD.content.recipes} - set(recipes_offered(WORLD, 400))
