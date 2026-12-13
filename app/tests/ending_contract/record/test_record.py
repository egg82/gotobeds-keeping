"""The counter's record (`engine/standing/record.py`): serves right by `Reply.met`, promises broken by ordinary customers'
let-gos and lapses and patrons' lapses, and the band and cause the edges give, on planted states."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (NO_CONTENT, Customer, Customers, Reply, Slot, State, Visit, World, calendar_from_data,
                                 villager_from_data)
from gotobeds_app.engine.standing.record import KEPT_BROKEN, POOR_BROKEN, Record, record
from tests.visits_contract.build import FakeCase

CURED, ASKED, NOTHING, OWED, UNWRITTEN = ("c1", "r1"), ("c1", "r2"), ("c1", "r3"), ("c2", "r1"), ("c2", "r2")
"""The (condition, remedy) served for each of the visits' replies, and one whose outcome no reply is written for."""
CASE = FakeCase({CURED: "cured", ASKED: "asked", NOTHING: "nothing", OWED: "owed", UNWRITTEN: "unwritten"})


def _visit(id: str, villager: str, case: str | None = "case") -> Visit:
    replies = {"cured": Reply("real_problem", "l"), "asked": Reply("request", "l"), "nothing": Reply("neither", "l"),
               "owed": Reply("real_problem", "l", hands_over="salve")}
    return Visit(id, villager, "diagnosis" if case else "trade", (), case, ("q",), replies, False, 3, (), (), "draft")


W = World(calendar_from_data({"first_day": "2026-02-02", "feasts": [], "events": [],
                              "moon": {"source": "test almanac", "phases": []}}),
          replace(NO_CONTENT,
                  villagers=tuple(villager_from_data({"id": v, "name": v, "role": r, "source": "draft"})
                                  for v, r in (("a", "patron"), ("b", "patron"), ("r", "regular"))),
                  visits=(_visit("p_ill", "r"), _visit("a_ill", "a"), _visit("b_ill", "b"), _visit("a_swap", "a", None)),
                  customers=Customers((Customer("p_ill", None, "draft"),), "draft")),
          cases={"case": CASE})


def served(visit: str, step: tuple[str, str]) -> tuple[str, str, str]:
    return (visit, *step)


def on(right: int = 0, wrong: int = 0, let_down: tuple[str, ...] = (), **fields: object) -> State:
    """A state with `right` serves meeting the real problem and `wrong` giving what was asked, at the counter's pool visit,
    and a let-down row of each result in `let_down`."""
    serves = (served("p_ill", CURED),) * right + (served("p_ill", ASKED),) * wrong
    state = State(seed=0, day=10, slot=Slot.MORNING, hours_left=4, turn=0, diagnosed=serves,
                  let_down=tuple(("p_ill", r, 5) for r in let_down))
    return replace(state, **fields)


def test_a_serve_is_right_only_when_its_reply_meets_the_real_problem() -> None:
    state = on(diagnosed=(served("p_ill", CURED), served("a_ill", CURED), served("p_ill", ASKED),
                          served("a_ill", NOTHING), served("p_ill", UNWRITTEN), served("a_swap", CURED)))
    assert record(state, W) == Record(serves=5, right=2, broken=0), \
        "ordinary and patron serves alike; a request, a neither and an unauthored outcome are wrong; no case, no serve"


def test_an_ordinary_customers_promise_let_go_or_lapsed_is_broken_and_one_turned_away_is_not() -> None:
    assert record(on(let_down=("none", "let_go", "left", "missed", "harmed")), W).broken == 2
    lapsed = on(let_down=("none",), diagnosed=(served("p_ill", OWED),), results=(("p_ill", "none"),))
    assert record(lapsed, W).broken == 1, "an ordinary lapse is read off the let-down rows only, never twice"


def test_a_patrons_lapse_is_broken_and_a_turn_away_or_decline_is_not() -> None:
    lapsed = on(diagnosed=(served("a_ill", OWED),), results=(("a_ill", "none"),))
    assert record(lapsed, W).broken == 1
    assert record(replace(lapsed, results=(("a_ill", "left"),)), W).broken == 0
    assert record(replace(lapsed, results=(("a_ill", "declined"),)), W).broken == 0
    unserved = on(results=(("b_ill", "none"),))
    assert record(unserved, W).broken == 0, "a visit never served promised nothing"


@pytest.mark.parametrize(("right", "wrong", "broken", "band", "cause"), [
    (3, 1, KEPT_BROKEN, "kept", "none"),
    (1, 0, 0, "kept", "none"),
    (0, 0, 0, "kept", "none"),
    (2, 1, 0, "mixed", "none"),
    (3, 1, KEPT_BROKEN + 1, "mixed", "none"),
    (1, 1, POOR_BROKEN - 1, "mixed", "none"),
    (1, 2, 0, "poor", "wrong"),
    (4, 0, POOR_BROKEN, "poor", "broken"),
    (0, 0, POOR_BROKEN, "poor", "broken"),
    (1, 3, POOR_BROKEN, "poor", "both"),
])
def test_the_edges_give_the_band_and_its_cause(right: int, wrong: int, broken: int, band: str, cause: str) -> None:
    found = record(on(right=right, wrong=wrong, let_down=("none",) * broken), W)
    assert (found.serves, found.right, found.broken) == (right + wrong, right, broken)
    assert (found.band, found.cause) == (band, cause)
