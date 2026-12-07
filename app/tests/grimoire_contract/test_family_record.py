"""A row answered from the book (docs/decisions/counter.md, "A row can be answered from the book"): the case view's
record for a case family is the record of the family's visit written last, and empty while none is."""
from gotobeds_app.api.views.case_record import family_record
from gotobeds_app.engine import EndSlot, Serve, apply

from tests.grimoire_contract.test_case_record import named, record, world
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
