"""`source_checks.check_capped`: no recipe, calling or forgetting binds more of one plant than the herb bed's per-plant
cap lets the shelf hold. The cap is 3; at 2 the shipped forgetting that binds three is
refused, and a recipe or calling planted past the cap is caught."""
from dataclasses import replace

from gotobeds_app.content import load_content
from gotobeds_app.content.load import Library
from gotobeds_app.content.source_checks import check_capped

LIB = load_content()


def _capped(cap: int, lib: Library = LIB) -> Library:
    sourcing = tuple(replace(s, cap=cap) if s.cap is not None else s for s in lib.content.sourcing)
    return replace(lib, content=replace(lib.content, sourcing=sourcing))


def check(lib: Library) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_capped(lib.content, lib.callings, lib.forgettings)]


def test_a_lower_cap_refuses_the_bundles_that_bind_more() -> None:
    found = check(_capped(2))
    assert ("forgettings.tom_bryony", "past_cap", ("bog_myrtle", "3", "2")) in found
    assert all(r == "past_cap" and w.startswith("forgettings.") for w, r, _ in found)


def test_a_recipe_planted_past_the_cap_is_caught() -> None:
    i, fog = next((i, r) for i, r in enumerate(LIB.content.recipes) if r.id == "fog_syrup")
    recipes = tuple(replace(r, inputs=(("angelica", 4),)) if r is fog else r for r in LIB.content.recipes)
    lib = replace(LIB, content=replace(LIB.content, recipes=recipes))
    assert check(lib) == [(f"recipes[{i}].inputs.angelica", "past_cap", ("angelica", "4", "3"))]


def test_a_calling_planted_past_the_cap_is_caught() -> None:
    i, (k, calling) = next((i, kc) for i, kc in enumerate(LIB.callings.items())
                           if any(t.ingredient is not None for t in kc[1].case.items))
    items = tuple(replace(t, ingredient="sage") for t in calling.case.items) * 4
    lib = replace(LIB, callings={**LIB.callings, k: replace(calling, case=replace(calling.case, items=items))})
    assert (f"callings[{i}]", "past_cap") in {(w, r) for w, r, _ in check(lib)}
