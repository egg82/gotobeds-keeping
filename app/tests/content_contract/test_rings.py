"""Rings in content: the optional `rings` kind parses at its paths, every reference to a ring or from one resolves, a
reply that works a ring needs a due day, and the loader hands each threading case to the engine as a `Keeping`."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import Problem, check_rings, load_content, threadings_from_data
from gotobeds_app.engine import ContentFormatError, Refused
from tests.content_contract.build import calendar, content, data, entry, lapse_echo, listing, put, write


def ring(**extra: Any) -> dict[str, Any]:
    return {"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29", "gives_way": "If it gives way, the cough is back.", "holders": ["ann"], "source": "draft",
            **extra}


def with_ring(**reply: Any) -> dict[str, Any]:
    d = data()
    d["rings"] = [ring()]
    visit = entry(d, "visits", "ann_visit")
    visit["hangs"] = ["rg"]
    visit["on_outcome"]["o_tonic"] |= reply
    return d


def test_a_content_set_without_rings_has_none() -> None:
    assert content(data()).rings == ()


def test_a_ring_parses_with_its_due_date_and_the_visit_that_hangs_it() -> None:
    c = content(with_ring(works="rg", asker="ann", promised=["ann_tonic"]))
    [r] = c.rings
    assert (r.id, r.villager, r.threading, r.due) == ("rg", "ann", "ring_a", (9, 29))
    assert r.gives_way == "If it gives way, the cough is back."
    visit = next(v for v in c.visits if v.id == "ann_visit")
    assert visit.hangs == ("rg",) and visit.on_outcome["o_tonic"].works == "rg"
    assert listing(with_ring(works="rg", asker="ann", promised=["ann_tonic"])) == []


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("rings", 0, "due"), "02-29", "rings[0].due", "bad_value"),
    (("rings", 0, "due"), "9-29", "rings[0].due", "bad_value"),
    (("rings", 0, "extra"), 1, "rings[0].extra", "unknown_field"),
    (("rings", 0, "source"), "guess", "rings[0].source", "bad_value"),
    (("rings", 0, "slack"), 0, "rings[0].slack", "bad_value"),
    (("rings", 0, "slack"), True, "rings[0].slack", "bad_type"),
    (("visits", 0, "hangs"), [], "visits[0].hangs", "bad_value"),
    (("visits", 0, "on_outcome", "o_tonic", "hands_over"), "balm", "visits[0].on_outcome.o_tonic", "conflicting_fields"),
])
def test_malformed_ring_data_is_refused_at_its_path(path: tuple[Any, ...], value: Any, where: str, reason: str) -> None:
    d = put(with_ring(works="rg", asker="ann"), path, value)
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_a_ring_names_who_it_keeps_or_no_one() -> None:
    d = with_ring()
    d["rings"].append(ring(id="rg2", kept="ann"))
    assert [(r.id, r.kept) for r in content(d).rings] == [("rg", None), ("rg2", "ann")]


def test_a_ring_without_kept_is_refused() -> None:
    d = with_ring()
    del d["rings"][0]["kept"]
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("rings[0].kept", "missing_field")


def test_a_ring_that_keeps_nobody_known_is_refused() -> None:
    d = with_ring()
    d["rings"][0]["kept"] = "nobody"
    assert [(w, r) for w, r, _ in listing(d)] == [("rings[0].kept", "unknown_id")]


def test_a_ring_names_its_own_slack_or_takes_the_shared_days() -> None:
    d = with_ring()
    d["rings"].append(ring(id="rg2", slack=1))
    assert [(r.id, r.slack) for r in content(d).rings] == [("rg", None), ("rg2", 1)]


def test_a_duplicate_ring_id_is_refused() -> None:
    d = with_ring()
    d["rings"].append(ring())
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("rings[1].id", "duplicate_id")


def test_every_reference_to_or_from_a_ring_must_resolve() -> None:
    d = with_ring(works="nope", asker="ann")
    entry(d, "visits", "ann_visit")["hangs"] = ["gone"]
    d["rings"][0]["villager"] = "nobody"
    assert [(w, r) for w, r, _ in listing(d)] == [
        ("visits[0].on_outcome.o_tonic.works", "unknown_id"), ("visits[0].hangs[0]", "unknown_id"),
        ("rings[0].villager", "unknown_id")]


def test_a_reply_that_works_a_ring_needs_a_due_day_and_may_promise() -> None:
    d = with_ring(works="rg", asker="ann", promised=["ann_tonic"])
    del entry(d, "visits", "ann_visit")["due_in_days"]
    assert [(w, r) for w, r, _ in listing(d)] == [("visits[0].on_outcome.o_tonic.works", "owes_without_due")]


def test_a_ring_whose_threading_case_is_missing_is_a_problem() -> None:
    d = with_ring()
    assert check_rings(content(d), threadings_from_data(d["threadings"])) == ()
    d["rings"][0]["threading"] = "elsewhere"
    assert check_rings(content(d), threadings_from_data(d["threadings"])) == (Problem("rings[0].threading", "unknown_id"),)


def test_a_calling_back_ring_carries_no_due_date_and_no_threading() -> None:
    d = with_ring()
    d["rings"][0] = {k: v for k, v in ring().items() if k not in ("due", "threading", "gives_way")} | {"calling_back": True}
    c = content(d)
    assert [(r.calling_back, r.due, r.threading) for r in c.rings] == [(True, None, None)]
    assert check_rings(c, threadings_from_data(d["threadings"])) == ()


@pytest.mark.parametrize(("extra", "drop", "problems"), [
    ({"calling_back": True}, (), [("rings[0].due", "calling_back_dated"), ("rings[0].threading", "calling_back_threaded")]),
    ({}, ("due", "gives_way"), [("rings[0].due", "missing_due")]),
    ({}, ("threading",), []),
    ({"unhung": True}, (), [("rings[0].due", "dated_unhung")]),
    ({"unhung": True}, ("due", "gives_way"), []),
    ({"calling_back": True, "slack": 1}, ("due", "threading", "gives_way"), [("rings[0].slack", "calling_back_slack")]),
    ({"slack": 1}, (), []),
    ({}, ("gives_way",), [("rings[0].gives_way", "missing_gives_way")]),
    ({"calling_back": True, "gives_way": "x"}, ("due", "threading"), [("rings[0].gives_way", "gives_way_undated")]),
    ({"unhung": True}, ("due",), [("rings[0].gives_way", "gives_way_undated")]),
    ({"unhung": True}, ("due", "threading", "gives_way"), [("rings[0].threading", "missing_threading")]),
])
def test_a_ring_with_the_wrong_dates_for_its_kind_is_a_problem(extra: dict[str, Any], drop: tuple[str, ...],
                                                                problems: list[tuple[str, str]]) -> None:
    """A ring a visit hangs was worked before and carries its date; one the shop is first to tie is dated by the night it
    is threaded, so it carries none."""
    d = with_ring()
    if extra.pop("unhung", False):
        del entry(d, "visits", "ann_visit")["hangs"]
    d["rings"][0] = {k: v for k, v in ring(**extra).items() if k not in drop}
    found = check_rings(content(d), threadings_from_data(d["threadings"]))
    assert [(p.where, p.reason) for p in found] == problems


def test_a_ring_a_reply_works_needs_a_threading_and_one_only_renewed_from_the_wall_does_not() -> None:
    """A hung ring is renewed from the wall in one tap and plays no case; a ring a commission owes is threaded."""
    d = with_ring(works="rg", asker="ann", promised=["ann_tonic"])
    d["rings"][0] = {k: v for k, v in ring().items() if k != "threading"}
    found = check_rings(content(d), threadings_from_data(d["threadings"]))
    assert [(p.where, p.reason) for p in found] == [("rings[0].threading", "missing_threading")]


def test_a_reply_cannot_work_a_calling_back_ring() -> None:
    d = with_ring(works="rg", asker="ann", promised=["ann_tonic"])
    d["rings"][0] = {k: v for k, v in ring().items() if k not in ("due", "threading", "gives_way")} | {"calling_back": True}
    found = check_rings(content(d), threadings_from_data(d["threadings"]))
    assert [(p.where, p.reason) for p in found] == [("visits[0].on_outcome.o_tonic.works", "works_calling_back")]


def test_a_reply_may_let_go_only_a_ring_its_visit_hangs() -> None:
    d = with_ring(lapses="rg")
    assert check_rings(content(d), threadings_from_data(d["threadings"])) == ()
    del entry(d, "visits", "ann_visit")["hangs"]
    found = check_rings(content(d), threadings_from_data(d["threadings"]))
    assert [(p.where, p.reason) for p in found if p.reason == "lapses_not_hung"] == [("visits[0].on_outcome.o_tonic.lapses", "lapses_not_hung")]


def test_a_reply_cannot_let_a_ring_give_way_and_owe_work() -> None:
    d = with_ring(lapses="rg", works="rg", asker="ann", promised=["ann_tonic"])
    with pytest.raises(ContentFormatError):
        content(d)


def test_the_loader_reads_rings_only_when_the_file_is_there(tmp_path: Path) -> None:
    assert load_content(write(data(), tmp_path / "without"), calendar()).content.rings == ()
    d = lapse_echo(with_ring(works="rg", asker="ann", promised=["ann_tonic"]))
    directory = write(d, tmp_path / "with")
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    assert [r.id for r in load_content(directory, calendar()).content.rings] == ["rg"]


def test_the_world_ties_each_threading_case_through_the_minigame(tmp_path: Path) -> None:
    keeping = load_content(write(data(), tmp_path), calendar()).world().keepings["ring_a"]
    assert keeping.tie(("n", "h", "r")) == "o_kept"
    for charms, code in ((("n", "h", "f"), "slack"), (("n", "h"), "incomplete_plan"), (("n", "x", "r"), "unknown_charm")):
        with pytest.raises(Refused) as e:
            keeping.tie(charms)
        assert e.value.reason == code
