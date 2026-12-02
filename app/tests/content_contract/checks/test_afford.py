"""`forgettings/afford.py`: each forgetting's cheapest burn is checked at load against the recipes a player on no patron's
route can have made by its visit's day. A case short of them is refused at its reply unless held in `afford_held.json`,
and a held line must come off the moment its case is in reach."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.forgettings import afford, check_affordable, recipes_offered
from gotobeds_app.content.load import Library

LIB = load_content()
WORLD = LIB.world()
WHERE = {r.forgets: f"visits[{i}].on_outcome.{k}.forgets"
         for i, v in enumerate(LIB.content.visits) for k, r in v.on_outcome.items() if r.forgets}


def check(lib: Library = LIB, data: dict[str, Any] | None = None) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_affordable(lib.content, lib.calendar, lib.forgettings, data)]


def test_the_shipped_forgettings_are_affordable_or_held() -> None:
    assert len(WHERE) >= 5, "the check scans the shipped forgettings"
    assert check() == []


def test_every_held_line_names_a_shipped_forgetting_and_its_issue() -> None:
    held = afford.shipped_held()["held"]
    assert held and all(h["case"] in WHERE and isinstance(h["issue"], int) for h in held)


def test_a_case_whose_cheapest_burn_outruns_the_recipes_offered_is_refused_at_its_reply() -> None:
    dearer = replace(LIB, forgettings={**LIB.forgettings, "lettice_brother": LIB.forgettings["hob_moss_gone"]})
    assert check(dearer) == [(WHERE["lettice_brother"], "unaffordable", ("3>2",))]


def test_with_nothing_held_tom_is_short_a_recipe_on_day_176() -> None:
    assert check(data={"held": []}) == [(WHERE["tom_bryony"], "unaffordable", ("3>2",))]


def test_a_held_case_now_in_reach_must_have_its_line_removed() -> None:
    stale = {"held": [*afford.shipped_held()["held"], {"case": "wilf_agnes", "issue": 303}]}
    assert check(data=stale) == [(WHERE["wilf_agnes"], "held_affordable", ("2<=2",))]


def test_the_loader_refuses_an_unaffordable_case(monkeypatch: pytest.MonkeyPatch) -> None:
    nothing: dict[str, Any] = {"held": []}
    monkeypatch.setattr(afford, "shipped_held", lambda: nothing)
    with pytest.raises(ContentCheckError) as e:
        load_content()
    assert [(p.where, p.reason) for p in e.value.problems] == [(WHERE["tom_bryony"], "unaffordable")]


def test_the_recipes_offered_leave_out_a_patrons_terms_a_kept_input_and_a_recipe_not_yet_known() -> None:
    assert recipes_offered(WORLD, 184) == ("sleep_tea", "fog_syrup")
    assert recipes_offered(WORLD, 185) == ("sleep_tea", "angelica_draught", "fog_syrup")
    assert {"chestnut_bottle", "salt_eel"} <= {r.id for r in WORLD.content.recipes} - set(recipes_offered(WORLD, 400))
