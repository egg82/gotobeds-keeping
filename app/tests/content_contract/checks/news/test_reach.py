"""A villager's own news candidates reach every customer pool visit of theirs: a visit with no news list says none
(`counter/news.py`), so a villager's candidate line is stranded on it."""
from tests.content_contract.build import Data, listing, put
from tests.content_contract.checks.test_checks_customers import pooled

NEWS = [{"line": "bo_ta", "when": {"years": "spent", "is": ["plain"]}, "tag": "ordinary"}]


def bo_news() -> Data:
    return put(pooled(), ("villagers", 1, "news"), NEWS)


def test_a_villager_with_news_candidates_and_a_pool_visit_with_no_news_list_is_reported() -> None:
    d = bo_news()
    where = next(i for i, v in enumerate(d["visits"]) if v["id"] == "bo_cough")
    assert [(w, r) for w, r, _ in listing(d)] == [(f"visits[{where}].news", "unreachable_news")]


def test_the_visit_is_reached_once_it_has_a_news_list_and_a_villager_without_candidates_is_not_checked() -> None:
    d = bo_news()
    next(v for v in d["visits"] if v["id"] == "bo_cough")["news"] = [{"line": "bo_ask"}]
    assert listing(d) == []
    assert listing(pooled()) == []

