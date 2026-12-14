"""A small world for the counter's record: a pool visit `p_ill` of the regular `r`, diagnosis visits `a_ill` and `b_ill`
of patrons `a` and `b`, and a visit `a_swap` with no case; `on` plants a state's serves and let-down rows."""
from dataclasses import replace

from gotobeds_app.engine import (NO_CONTENT, Customer, Customers, Reply, Slot, State, Visit, World, calendar_from_data,
                                 villager_from_data)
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
