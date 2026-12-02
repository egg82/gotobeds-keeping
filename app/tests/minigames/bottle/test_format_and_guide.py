"""The witch bottle case format and its guided First, and the teach that guides only a first layer."""
from typing import Any

import pytest

from gotobeds_app.minigames.bottle import (Add, CaseFormatError, Plan, Seal, allowed, case_from_data, check_guide,
                                           current_step, is_teach)
from tests.minigames.bottle.sample import first, first_data, lettice, lettice_data


def test_the_samples_read() -> None:
    case = lettice()
    assert case.item("sundew").ingredient == "sundew"
    assert case.subject("jory").fen and not case.subject("jory").living
    assert case.goal.comes == ("jory",) and case.goal.gentle


DROP = object()


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("layers",), DROP, "layers", "missing_field"),
    (("extra",), 1, "extra", "unknown_field"),
    (("items", 0, "calls"), DROP, "items[0].calls", "missing_field"),
    (("items", 1, "calls"), ["band"], "items[1].calls", "unknown_field"),
    (("items", 0, "calls"), ["nobody"], "items[0].calls[0]", "unknown_id"),
    (("items", 0, "calls"), [], "items[0].calls", "too_few"),
    (("items", 0, "kind"), "boil", "items[0].kind", "bad_value"),
    (("items", 1, "id"), "water", "items", "duplicate_id"),
    (("subjects", 0, "fen"), "yes", "subjects[0].fen", "bad_type"),
    (("goal", "comes"), [], "goal.comes", "too_few"),
    (("goal", "comes"), ["nobody"], "goal.comes[0]", "unknown_id"),
    (("layers",), 4, "layers", "too_many"),
    (("items",), [], "items", "too_few"),
    (("guide", "steps", 0, "act", "item"), "nope", "guide.steps[0].act.item", "unknown_id"),
    (("guide", "steps", 0, "lights", 0, "kind"), "charm", "guide.steps[0].lights[0].kind", "bad_value"),
    (("guide", "done"), "", "guide.done", "bad_type"),
])
def test_bad_data_is_refused_where_it_is(path: tuple[Any, ...], value: object, where: str, reason: str) -> None:
    data = first_data()
    node: Any = data
    for p in path[:-1]:
        node = node[p]
    if value is DROP:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    with pytest.raises(CaseFormatError) as bad:
        case_from_data(data)
    assert (bad.value.where, bad.value.reason) == (where, reason)


def test_the_first_allows_one_action_per_step_until_it_seals() -> None:
    case = first()
    guide = case.guide
    assert guide is not None and not is_teach(guide)
    assert allowed(guide, Plan(()), Add("water"))
    assert not allowed(guide, Plan(()), Add("honey"))
    assert not allowed(guide, Plan(()), Seal())
    assert allowed(guide, Plan(("water",)), Add("honey"))
    step = current_step(guide, Plan(("water", "honey")))
    assert step is not None and step.act == Seal()
    assert check_guide(case, guide) == ()


def test_a_teach_guides_its_first_layer_then_steps_back() -> None:
    case = lettice()
    guide = case.guide
    assert guide is not None and is_teach(guide)
    assert allowed(guide, Plan(()), Add("sundew")) and not allowed(guide, Plan(()), Add("water"))
    assert current_step(guide, Plan(("sundew",))) is None
    assert allowed(guide, Plan(("sundew",)), Add("salt")) and allowed(guide, Plan(("sundew",)), Seal())
    assert check_guide(case, guide) == ()


def test_a_seal_before_the_last_step_or_a_refused_layer_fails_the_guide() -> None:
    data = first_data()
    data["guide"]["steps"].insert(0, {"act": {"kind": "seal"}, "lights": [], "do": "d", "why": "w"})
    case = case_from_data(data)
    assert case.guide is not None and check_guide(case, case.guide) == ("guide_seal_not_last",)
    data = lettice_data()
    data["guide"]["steps"].append(dict(data["guide"]["steps"][0]))
    case = case_from_data(data)
    assert case.guide is not None and check_guide(case, case.guide) == ("guide_refused",)
