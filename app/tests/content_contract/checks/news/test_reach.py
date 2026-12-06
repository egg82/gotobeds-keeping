"""A villager's own news candidates reach every diagnosis visit of theirs: a visit with no news list says none (`counter/news.py`),
so a villager's candidate line is stranded on it."""
from tests.content_contract.build import data, listing, put

NEWS = [{"line": "ann_ask", "when": {"years": "spent", "is": ["plain"]}}]


def test_a_villager_with_news_candidates_and_a_diagnosis_visit_with_no_news_list_is_reported() -> None:
    d = put(data(), ("villagers", 0, "news"), NEWS)
    assert [(w, r) for w, r, _ in listing(d)] == [("visits[0].news", "unreachable_news")]


def test_the_visit_is_reached_once_it_has_a_news_list_and_a_villager_without_candidates_is_not_checked() -> None:
    d = put(put(data(), ("villagers", 0, "news"), NEWS), ("visits", 0, "news"), [{"line": "ann_plain"}])
    assert listing(d) == []
    assert listing(data()) == []
