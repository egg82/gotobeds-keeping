"""An `on_outcome` entry that owes a counter remedy (`hands_over`) and the line said when it is promised (`promised`)."""
import pytest

from tests.content_contract.build import GONE, Data, content, data, line, listing, put, returning
from tests.content_contract.test_format import refused

OWES = ("visits", 0, "on_outcome", "o_tea")


def owing(promised: tuple[str, ...] | None = ("ann_promise",)) -> Data:
    """`data()` with ann's tea outcome owing balm, promised with ann's own line `ann_promise`, and her return scene."""
    d = returning(data())
    d["lines"].append(line("ann_promise", "ann", "For me?"))
    put(d, (*OWES, "hands_over"), "balm")
    if promised is not None:
        put(d, (*OWES, "promised"), list(promised))
    return d


def test_a_promised_line_parses_and_is_heard_through_the_visit() -> None:
    d = owing()
    assert content(d).visits[0].on_outcome["o_tea"].promised == ("ann_promise",)
    assert "ann_promise" in content(d).visits[0].lines
    assert listing(d) == []


def test_promised_defaults_to_nothing_and_an_empty_one_is_refused() -> None:
    assert content(data()).visits[0].on_outcome["o_tea"].promised == ()
    error = refused(put(owing(), (*OWES, "promised"), "ann_promise"))
    assert (error.where, error.reason) == ("visits[0].on_outcome.o_tea.promised", "bad_type")
    assert refused(put(owing(), (*OWES, "promised"), [])).where == "visits[0].on_outcome.o_tea.promised"


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("unknown", put(owing(), (*OWES, "promised"), ["no_line"]),
     [("visits[0].on_outcome.o_tea.promised[0]", "unknown_id"), ("lines[8]", "unused_line")]),
    ("speaker", put(owing(), (*OWES, "promised"), ["bo_hi"]), [("visits[0]:bo_hi", "wrong_speaker"), ("lines[8]", "unused_line")]),
    ("no_due", put(owing(), ("visits", 0, "due_in_days"), GONE), [("visits[0].on_outcome.o_tea.hands_over", "owes_without_due")]),
    ("no_owes", put(owing(), (*OWES, "hands_over"), GONE), [("visits[0].on_outcome.o_tea.promised", "promised_without_hands_over"),
                                                            ("visits[0].returns", "return_without_hands_over")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_owing_entry_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert [(w, r) for w, r, _ in listing(d)] == expected


def test_owing_without_a_promised_line_is_sound() -> None:
    d = owing(promised=None)
    d["lines"].pop()
    assert listing(d) == []
