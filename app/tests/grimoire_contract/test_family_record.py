"""A row answered from the book (docs/decisions/counter.md, "A row can be answered from the book"): the case view's
record for a case family is the record of the family's visit written last that was seen to, else the one written last,
and empty while none is (docs/decisions/counter.md, "An ordinary customer let down is echoed")."""
from dataclasses import replace

from gotobeds_app.api.views.case_record import family_record
from gotobeds_app.engine import EndSlot, LetItGo, Next, Serve, apply

from tests.grimoire_contract.test_case_record import named, record, records, world
from tests.visits_contract import build as vb

FAMILY = "l_req"
"""The line every diagnosis visit of the visits contract's content opens on, so all of them are one family."""


def test_nothing_is_shown_while_no_visit_of_the_family_has_been_written_down() -> None:
    w = world(record("d_plain"))
    view = family_record(vb.start(w), w, named, FAMILY)
    assert (view.asked, view.written, view.record) == (None, None, None)
    assert family_record(vb.start(w), w, named, "no_such_line").asked is None


def test_a_served_visit_of_the_family_is_shown_with_the_day_it_was_written() -> None:
    w = world(record("d_plain"), record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))
    served = apply(vb.to_counter(vb.start(w), w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    view = family_record(served, w, named, FAMILY)
    assert view.asked == "asked at d_plain" and view.written is not None and view.written.day == served.day
    assert view.record is not None and view.record.lines[0] == "Found: Chill"


def test_of_two_records_the_one_written_later_is_shown() -> None:
    w = world(record("d_plain"), record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))
    state = vb.owing(vb.to_counter(vb.start(w), w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    while len(state.learned) < 2:
        state = apply(state, EndSlot(), w)
    last = state.learned[-1][0]
    view = family_record(state, w, named, FAMILY)
    assert view.asked == f"asked at {last.removeprefix('case_')}" and view.record is not None
    assert view.record.lines == ["Not seen to."]


SERVED = ["Found: Chill", "Rubbed it in.", "went well", "What was wrong."]
"""d_plain's record once served c1 with r1."""


def _owed_world():
    return world(record("d_plain"), record("d_nodue"), record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))


def test_served_then_turned_away_the_chart_keeps_the_served_record_and_the_page_lists_both() -> None:
    w = _owed_world()
    served = apply(vb.to_counter(vb.start(w), w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    refused = apply(vb.to_counter(served, w, "d_nodue"), Next(), w)
    assert refused.learned[-1][0] == "case_d_nodue", "control: the refusal is the record written last"
    view = family_record(refused, w, named, FAMILY)
    assert view.asked == "asked at d_plain" and view.record is not None and view.record.lines == SERVED
    assert records(w, refused) == [("asked at d_plain", {"lines": SERVED}), ("asked at d_nodue", {"lines": ["Not seen to."]})]


def test_turned_away_only_the_chart_says_not_seen_to() -> None:
    w = _owed_world()
    refused = apply(vb.to_counter(vb.start(w), w, "d_nodue"), Next(), w)
    view = family_record(refused, w, named, FAMILY)
    assert view.asked == "asked at d_nodue" and view.record is not None and view.record.lines == ["Not seen to."]


def test_served_then_a_promise_let_go_the_chart_keeps_the_served_record_and_the_page_says_had_to_let_it_go() -> None:
    """The `"let_go"` an ordinary customer's promise records is the engine's (tests/content/customers/echoes/test_pool_echoes.py);
    this content has no pool, so the let-go's `"none"` is rewritten as that result, and only the reading is tested."""
    w = _owed_world()
    owed = vb.owing(vb.to_counter(vb.start(w), w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    served = apply(vb.to_counter(owed, w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    gone = apply(served, LetItGo("d_owe"), w)
    let_go = replace(gone, results=tuple((b, "let_go") if (b, r) == ("d_owe", "none") else (b, r) for b, r in gone.results))
    assert ("d_owe", "let_go") in let_go.results and let_go.learned[-1][0] == "case_d_owe"
    view = family_record(let_go, w, named, FAMILY)
    assert view.asked == "asked at d_plain" and view.record is not None and view.record.lines == SERVED
    assert dict(records(w, let_go))["asked at d_owe"] == {"lines": ["Had to let it go."]}
