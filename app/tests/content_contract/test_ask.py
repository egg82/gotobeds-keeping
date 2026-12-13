"""Ask visits in content: a patron asking outright for a keeping, with picks before the asking is finished. The format
parses at its paths, every pick has its reply and every reply promises night work (a keeping or a releasing), and a
promised keeping always names who asked for it."""
import copy
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import content, data, entry, listing, put

ASK: dict[str, Any] = {
    "id": "ann_asks", "villager": "ann", "kind": "ask", "source": "bible", "due_in_days": 4,
    "opening": ["ann_plain"],
    "picks": [{"outcome": "o_hers", "name": "Let her", "lines": ["ann_tonic"]},
              {"outcome": "o_mine", "name": "Ask it", "lines": ["shop_says", "ann_cordial"]}],
    "on_outcome": {"o_hers": {"meets": "request", "line": "ann_tea", "works": "rg", "asker": "ann"},
                   "o_mine": {"meets": "request", "line": "ann_tea", "works": "rg", "asker": "shop"}},
}


def with_ask() -> dict[str, Any]:
    d = data()
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29", "holders": ["ann"], "source": "draft"}]
    d["visits"].append(copy.deepcopy(ASK))
    d["days"]["played"].append({"day": 2, "morning": ["ann_asks"], "afternoon": [], "night": [], "source": "design"})
    return d


def test_an_ask_visit_parses_with_its_picks_in_order_and_each_asker() -> None:
    assert listing(with_ask()) == []
    visit = next(v for v in content(with_ask()).visits if v.id == "ann_asks")
    assert visit.kind == "ask" and visit.case is None and visit.request == ()
    assert [(p.outcome, p.name, p.lines) for p in visit.picks] == [
        ("o_hers", "Let her", ("ann_tonic",)), ("o_mine", "Ask it", ("shop_says", "ann_cordial"))]
    assert {k: r.asker for k, r in visit.on_outcome.items()} == {"o_hers": "ann", "o_mine": "shop"}
    assert visit.lines == ("ann_plain", "ann_tonic", "shop_says", "ann_cordial", "ann_tea", "ann_tea")


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("visits", 2, "picks"), [], "visits[2].picks", "bad_value"),
    (("visits", 2, "picks"), [ASK["picks"][0], ASK["picks"][0]], "visits[2].picks", "bad_value"),
    (("visits", 2, "picks", 0, "lines"), [], "visits[2].picks[0].lines", "bad_value"),
    (("visits", 2, "picks", 0, "extra"), 1, "visits[2].picks[0].extra", "unknown_field"),
    (("visits", 2, "opening"), [], "visits[2].opening", "bad_value"),
    (("visits", 2, "case"), "case_a", "visits[2].case", "unknown_field"),
])
def test_malformed_ask_data_is_refused_at_its_path(path: tuple[Any, ...], value: Any, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        content(put(with_ask(), path, value))
    assert (e.value.where, e.value.reason) == (where, reason)


@pytest.mark.parametrize("field", ["picks", "on_outcome"])
def test_an_ask_visit_needs_its_picks_and_replies(field: str) -> None:
    d = with_ask()
    del entry(d, "visits", "ann_asks")[field]
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == (f"visits[2].{field}", "missing_field")


def test_an_ask_that_owes_work_needs_a_due_day() -> None:
    d = with_ask()
    del entry(d, "visits", "ann_asks")["due_in_days"]
    assert ("visits[2].on_outcome.o_hers.works", "owes_without_due") in [(w, r) for w, r, _ in listing(d)]


def test_each_pick_has_a_reply_and_each_reply_a_pick_and_a_keeping() -> None:
    d = with_ask()
    replies = entry(d, "visits", "ann_asks")["on_outcome"]
    replies["o_stray"] = {"meets": "request", "line": "ann_tea"}
    del replies["o_mine"]
    assert [(w, r) for w, r, _ in listing(d)] == [
        ("visits[2].on_outcome", "missing_outcome"), ("visits[2].on_outcome.o_stray", "unknown_outcome"),
        ("visits[2].on_outcome.o_stray.works", "ask_without_work")]


def test_an_ask_may_have_one_pick_and_owe_a_releasing_instead() -> None:
    d = with_ask()
    ask = entry(d, "visits", "ann_asks")
    ask["picks"] = ask["picks"][:1]
    ask["on_outcome"] = {"o_hers": {"meets": "request", "line": "ann_tea", "releases": "rel_a"}}
    visit = next(v for v in content(d).visits if v.id == "ann_asks")
    assert [p.outcome for p in visit.picks] == ["o_hers"] and visit.on_outcome["o_hers"].releases == "rel_a"
    assert [(w, r) for w, r, _ in listing(d) if w.startswith("visits[2]")] == []


def test_a_promised_keeping_names_its_asker_and_only_a_keeping_does() -> None:
    d = with_ask()
    del entry(d, "visits", "ann_asks")["on_outcome"]["o_hers"]["asker"]
    entry(d, "visits", "ann_visit")["on_outcome"]["o_tea"]["asker"] = "ann"
    assert sorted((w, r) for w, r, _ in listing(d)) == [
        ("visits[0].on_outcome.o_tea.asker", "asker_without_works"),
        ("visits[2].on_outcome.o_hers.asker", "works_without_asker")]


def test_an_asker_and_a_picks_lines_must_resolve() -> None:
    d = with_ask()
    visit = entry(d, "visits", "ann_asks")
    visit["on_outcome"]["o_hers"]["asker"] = "nobody"
    visit["picks"][0]["lines"] = ["gone"]
    found = [(w, r) for w, r, _ in listing(d)]
    assert ("visits[2].on_outcome.o_hers.asker", "unknown_id") in found
    assert ("visits[2].picks[0].lines[0]", "unknown_id") in found
    assert ("visits[2]:ann_tonic", "wrong_speaker") not in found


def test_only_an_unannounced_ask_may_wait() -> None:
    """`waits_until` keeps a visit coming on later days, which the calendar could never show for an announced one."""
    d = with_ask()
    entry(d, "visits", "ann_asks")["waits_until"] = 9
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[2].waits_until", "unknown_field")


def test_a_wait_that_ends_before_the_visits_own_day_is_refused() -> None:
    d = with_ask()
    ask = entry(d, "visits", "ann_asks")
    ask.update({"unannounced": True, "when": {"trust": "ann", "is": ["close"]}, "waits_until": 1})
    assert ("visits[2].waits_until", "waits_before_own_day") in [(w, r) for w, r, _ in listing(d)]
    ask["waits_until"] = 2
    assert ("visits[2].waits_until", "waits_before_own_day") not in [(w, r) for w, r, _ in listing(d)]
