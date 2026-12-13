"""A `when` on the counter's record (`{"record": "counter" | "cause", "is": [...]}`): read from data, holding on the
band or the cause `engine/standing/record.py` gives."""
from gotobeds_app.engine import When, holds
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from gotobeds_app.engine.standing.record import POOR_BROKEN
from tests.ending_contract.record.build import W, on

KEPT = When(None, ("kept",), record="counter")
POOR = When(None, ("poor",), record="counter")
WRONG = When(None, ("wrong", "both"), record="cause")


def test_a_when_on_the_record_is_read_from_data() -> None:
    assert when_from_data({"record": "counter", "is": ["kept"]}, "when") == KEPT
    assert when_from_data({"record": "cause", "is": ["wrong", "both"]}, "when") == WRONG


def test_it_holds_on_the_band() -> None:
    assert holds(on(right=4), W, KEPT) and not holds(on(right=4), W, POOR)
    assert holds(on(right=1, wrong=3), W, POOR) and not holds(on(right=1, wrong=3), W, KEPT)


def test_a_cause_holds_only_for_the_edge_that_tripped() -> None:
    assert holds(on(right=1, wrong=3), W, WRONG)
    assert holds(on(right=1, wrong=3, let_down=("none",) * POOR_BROKEN), W, WRONG), "both"
    assert not holds(on(right=4, let_down=("none",) * POOR_BROKEN), W, WRONG), "broken alone"
    assert not holds(on(right=4), W, WRONG)
    assert holds(on(right=4), W, When(None, ("none",), record="cause")), "a record that is not poor has no cause"
