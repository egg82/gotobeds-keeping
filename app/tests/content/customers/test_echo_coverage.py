"""Every ordinary customer who can be let down has their echoes (`content/customers/echoes.py`): decline echoes for each
villager with a pool visit, let-go and lapse echoes for each with an owed one, read from the fields alone."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.content.customers.echoes import check_echoes
from gotobeds_app.services import shipped


@cache
def _content() -> engine.Content:
    return shipped().world().content


def _without(content: engine.Content, prefix: str) -> engine.Content:
    return replace(content, scenes=tuple(s for s in content.scenes if not s.id.startswith(prefix)))


def _pool_villagers(content: engine.Content) -> set[str]:
    assert content.customers is not None
    return {content.visit_by_id[c.visit].villager for c in content.customers.pool}


def test_the_shipped_pool_has_every_echo_it_needs() -> None:
    assert list(check_echoes(_content())) == []


def test_a_missing_kind_is_named_by_villager_and_result() -> None:
    content = _content()
    assert [p.detail for p in check_echoes(_without(content, "echo_tom_pool_lapsed"))] == [("tom", "none")]
    assert [p.detail for p in check_echoes(_without(content, "echo_nan_left"))] == [("nan", "left")]


def test_a_villager_with_no_owed_pool_visit_needs_no_let_go_or_lapse_echo_until_one_owes() -> None:
    content = _content()
    assert "nan" in _pool_villagers(content) and "cobb" not in _pool_villagers(content)
    assert not any(s.id.startswith(("echo_nan_let_go", "echo_nan_pool_lapsed", "echo_cobb")) for s in content.scenes)
    nan = next(v for v in content.visits if v.villager == "nan" and content.customers is not None
               and v.id in content.customers.visits)
    key = next(iter(nan.on_outcome))
    owing = replace(nan, on_outcome={**nan.on_outcome, key: replace(nan.on_outcome[key], hands_over="mustard_plaster")})
    planted = replace(content, visits=tuple(owing if v.id == nan.id else v for v in content.visits))
    assert sorted(p.detail for p in check_echoes(planted)) == [("nan", "let_go"), ("nan", "none")]
