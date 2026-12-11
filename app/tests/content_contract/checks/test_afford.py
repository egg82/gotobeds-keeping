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
from gotobeds_app.content.load import Library
from gotobeds_app.engine import Calendar, Slot, World

SHIPPED = load_content()
MADE = frozenset({"barley_water", "oil_of_cloves", "camphor_ointment", "warm_ginger", "goose_fat_rub", "mustard_plaster", "hot_salt_bag"})
"""The recipes a pool customer's promise is made up with: each one more memory a forgetting can burn, so the checks that
count recipes read the shop as it stood without them, and only the shipped-content check reads the full shop."""
LIB = replace(SHIPPED, content=replace(SHIPPED.content, recipes=tuple(r for r in SHIPPED.content.recipes if r.id not in MADE)))
WORLD = LIB.world()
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
    assert check(SHIPPED) == []


def test_every_held_line_names_a_shipped_forgetting_and_its_issue() -> None:
    assert all(h["case"] in WHERE and isinstance(h["issue"], int) for h in afford.shipped_held()["held"])


def test_a_case_whose_cheapest_burn_outruns_the_recipes_offered_is_refused_at_its_reply() -> None:
    dearer = replace(LIB, forgettings={**LIB.forgettings, "lettice_brother": LIB.forgettings["hob_moss_gone"]})
    assert check(dearer) == [(WHERE["lettice_brother"], "unaffordable", ("3>2",))]


def test_tom_is_short_a_recipe_on_day_177_but_has_it_by_his_due_day() -> None:
    assert len(recipes_offered(WORLD, TOM_ASK)) == 2 and len(recipes_offered(WORLD, RECIPES_REACHED)) == 3
    assert check(data={"held": []}) == []


def test_a_forgetting_whose_recipes_come_after_its_due_day_is_refused() -> None:
    def sooner(v: Any) -> Any:
        return replace(v, due_in_days=RECIPES_REACHED - TOM_ASK - 1) if any(r.forgets == "tom_bryony" for r in v.on_outcome.values()) else v
    content = replace(LIB.content, visits=tuple(sooner(v) for v in LIB.content.visits))
    assert check(replace(LIB, content=content)) == [(WHERE["tom_bryony"], "unaffordable", ("3>2",))]


def test_a_forgetting_whose_recipes_come_on_the_due_day_with_no_night_left_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)
    assert check() == [(WHERE["tom_bryony"], "unaffordable", (f"no_slot:{TOM_ASK + 10}",))]


def test_a_forgetting_whose_first_make_slot_falls_after_the_due_day_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is not Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)
    assert check() == [(WHERE["tom_bryony"], "unaffordable", (f"no_slot:{TOM_DUE}",))]


def test_a_make_on_the_day_after_the_recipes_arrive_still_pays(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: d == RECIPES_REACHED)
    assert check() == []


def test_a_held_case_now_in_reach_must_have_its_line_removed() -> None:
    stale = {"held": [{"case": "wilf_agnes", "issue": 303}]}
    assert check(data=stale) == [(WHERE["wilf_agnes"], "held_affordable", ("2<=2",))]


def test_the_loader_refuses_an_unaffordable_case(monkeypatch: pytest.MonkeyPatch) -> None:
    close(monkeypatch, lambda d, s: s is Slot.NIGHT and RECIPES_REACHED <= d <= TOM_DUE)

    def without_made(world: World, day: int) -> tuple[str, ...]:
        return tuple(x for x in recipes_offered(world, day) if x not in MADE)
    monkeypatch.setattr(afford, "recipes_offered", without_made)
    with pytest.raises(ContentCheckError) as e:
        load_content()
    assert [(p.where, p.reason) for p in e.value.problems] == [(WHERE["tom_bryony"], "unaffordable")]


def test_the_recipes_offered_leave_out_a_patrons_terms_a_kept_input_and_a_recipe_not_yet_known() -> None:
    assert recipes_offered(WORLD, 184) == ("sleep_tea", "fog_syrup")
    assert recipes_offered(WORLD, 185) == ("sleep_tea", "angelica_draught", "fog_syrup")
    assert {"chestnut_bottle", "salt_eel"} <= {r.id for r in WORLD.content.recipes} - set(recipes_offered(WORLD, 400))
