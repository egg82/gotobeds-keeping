"""The format and checks of terms (`content/checks.py`, `check_terms`; `engine/content/parse_visits.py`), each planted on a copy of
the shipped data so a check that saw nothing would fail."""
import copy
import json
from functools import cache
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.services import shipped
from gotobeds_app.content.load import DATA
from gotobeds_app.content.checks import check_terms
from gotobeds_app.engine import CONTENT_KINDS, OPTIONAL_CONTENT_KINDS, ContentFormatError, content_from_data

LIB = shipped()


@cache
def _shipped() -> dict[str, Any]:
    return {k: json.loads((DATA / f"{k}.json").read_text()) for k in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)
            if (DATA / f"{k}.json").exists()}


def data() -> dict[str, Any]:
    return copy.deepcopy(_shipped())


def reply(d: dict[str, Any], visit: str, outcome: str) -> dict[str, Any]:
    return next(v for v in d["visits"] if v["id"] == visit)["on_outcome"][outcome]


def problems(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_terms(content_from_data(d))]


def test_the_shipped_terms_are_sound_and_some_are_checked() -> None:
    d = data()
    assert problems(d) == []
    assert sum(len(r.get("terms", [])) for v in d["visits"] for r in v.get("on_outcome", {}).values()) > 0


def test_terms_on_work_that_is_not_night_work_or_not_a_patrons() -> None:
    d = data()
    reply(d, "wat_kit_renewal", "wat_told")["terms"] = reply(d, "wat_kit_renewal", "wat_renew")["terms"]
    reply(d, "nan_undo_gran", "nan_undone")["terms"] = reply(d, "bryony_keep_gran", "bryony_asked")["terms"]
    found = problems(d)
    assert any(r == "terms_without_night_work" and w.endswith("wat_told.terms") for w, r in found)
    assert any(r == "not_patron" and "nan_undone" in w for w, r in found)


def test_one_id_for_two_different_terms_and_a_secret_with_no_page() -> None:
    d = data()
    reply(d, "bryony_keep_cottage", "bryony_asked_cottage")["terms"][0]["brings"] = {"sundew": 2}
    d["grimoire"]["entries"] = [e for e in d["grimoire"]["entries"] if e["id"] != "spirits_wat"]
    found = problems(d)
    assert any(r == "duplicate_id" and w.endswith("terms[0].id") for w, r in found)
    assert any(r == "secret_without_entry" and "wat_kit_renewal" not in w and "terms[1]" in w for w, r in found)


def test_a_page_keyed_on_no_term_or_on_a_rarity() -> None:
    d = data()
    entries = d["grimoire"]["entries"]
    entries.append({**entries[-1], "id": "on_nothing", "learned": {"paid": "no_such_term"}})
    entries.append({**entries[-1], "id": "on_rarity", "learned": {"paid": "wat_chestnuts"}})
    found = problems(d)
    assert (f"grimoire.entries[{len(entries) - 2}].learned.paid", "unknown_id") in found
    assert (f"grimoire.entries[{len(entries) - 1}].learned.paid", "not_secret") in found


def test_a_term_on_no_band_and_a_nothing_kept_for_one_band() -> None:
    d = data()
    terms = reply(d, "wat_sedge_rings", "alms_release")["terms"]
    terms[0]["trust"] = ["sulky"]
    terms[-1]["trust"] = ["wary"]
    found = problems(d)
    assert any(r == "unknown_state" and w.endswith("alms_release.terms[0].trust[0]") for w, r in found)
    assert any(r == "bad_value" and w.endswith(f"alms_release.terms[{len(terms) - 1}].trust") for w, r in found)


@pytest.mark.parametrize("terms", [
    [{"id": "a", "kind": "nothing", "name": "x", "line": "wat_pays_nothing"}],
    [{"id": "a", "kind": "rarity", "name": "x", "line": "l", "brings": {"salt": 1}, "trust": []},
     {"id": "b", "kind": "nothing", "name": "y", "line": "l"}],
    [{"id": "a", "kind": "nothing", "name": "x", "line": "l"}, {"id": "b", "kind": "nothing", "name": "y", "line": "l"}],
    [{"id": "a", "kind": "rarity", "name": "x", "line": "l"}, {"id": "b", "kind": "nothing", "name": "y", "line": "l"}],
    [{"id": "a", "kind": "secret", "name": "x", "line": "l", "brings": {"salt": 1}},
     {"id": "b", "kind": "nothing", "name": "y", "line": "l"}],
])
def test_malformed_terms_are_refused_at_parse(terms: list[dict[str, Any]]) -> None:
    d = data()
    reply(d, "wat_kit_renewal", "wat_renew")["terms"] = terms
    with pytest.raises(ContentFormatError):
        content_from_data(d)


def test_a_visit_may_not_wait_on_terms_and_a_when_names_a_patron_and_a_kind() -> None:
    d = data()
    next(v for v in d["visits"] if v["id"] == "abner_maud_years")["when"] = {"terms": "abner", "is": ["rarity"]}
    next(s for s in d["scenes"] if s["id"] == "wat_terms_nothing")["when"] = {"terms": "wilf", "is": ["coin"]}
    found = [(p.where, p.reason) for p in check_whens(content_from_data(d), LIB.threadings, LIB.unthreadings)]
    assert any(r == "unsettled_state" and w.endswith("when.is[0]") for w, r in found)
    assert any(r == "unknown_id" and w.endswith("when.terms") for w, r in found)
    assert any(r == "unknown_state" for _, r in found)


@pytest.mark.parametrize("job", ["wat_kit_renewal", "bryony_gran_tired", "nobody"])
def test_a_job_on_terms_is_a_job_of_that_patron_offering_terms(job: str) -> None:
    d = data()
    next(s for s in d["scenes"] if s["id"] == "bryony_terms_sundew")["when"]["job"] = job
    found = [(p.where, p.reason) for p in check_whens(content_from_data(d), LIB.threadings, LIB.unthreadings)]
    assert [r for w, r in found if w.endswith("when.job")] == ["unknown_id"]
    next(s for s in d["scenes"] if s["id"] == "bryony_terms_sundew")["when"]["job"] = "bryony_keep_cottage"
    found = [(p.where, p.reason) for p in check_whens(content_from_data(d), LIB.threadings, LIB.unthreadings)]
    assert [r for w, r in found if w.endswith("when.job")] == []
