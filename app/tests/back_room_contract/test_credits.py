"""A reply's `credits` (`engine/content/__init__.py`, the visit format; `standing/patrons.py`): when the work concludes,
the trust that moves is the credited patron's, not the visit's villager's, by what the work met; a broken promise still
falls on the visit's villager. The reference check names a credit to no villager, or to one who is not a patron."""
from typing import Any

from gotobeds_app.engine import TRUST_FOR, EndSlot, Next, Serve, State, World, apply, content_from_data, new_game, trust
from tests.back_room_contract.build import Case, Keeping, content_data
from tests.content_contract.build import data as checked_data, entry, listing
from tests.visits_contract.build import calendar, do, owing


def _world(reply: str) -> World:
    d: dict[str, Any] = content_data()
    d["visits"][1]["on_outcome"][reply]["credits"] = "pat"
    return World(calendar(), content_from_data(d), {"case": Case()}, {"k": Keeping()})


def _served(w: World, remedy: str) -> State:
    return do(new_game(1, w), w, Next(), Serve("v_reg", "c1", remedy))


def test_a_regulars_work_credited_to_a_patron_moves_that_patrons_trust() -> None:
    w = _world("o_real")
    assert trust(_served(w, "real"), "pat") == TRUST_FOR["real_problem"]
    assert trust(_served(_world("o_odd"), "real"), "pat") == 0  # only the credited reply moves it


def test_a_broken_promise_falls_on_the_visits_villager_not_the_credited_patron() -> None:
    w = _world("o_tea")
    owed = owing(apply(new_game(1, w), Next(), w), w, Serve("v_reg", "c1", "tea"), "tea")
    assert [o.visit for o in owed.ledger if o.owes is not None] == ["v_reg"]
    state = owed
    while any(o.visit == "v_reg" for o in state.ledger):
        state = apply(state, EndSlot(), w)
    assert dict(state.results)["v_reg"] == "none" and trust(state, "pat") == 0


def test_the_check_names_a_credit_to_no_villager_or_to_one_not_a_patron() -> None:
    def found(who: str) -> list[tuple[str, str]]:
        d = checked_data()
        entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"]["credits"] = who
        return [(w, r) for w, r, _ in listing(d) if w.endswith(".credits")]
    roles = {v["id"]: v.get("role") for v in checked_data()["villagers"]}
    patron = next(v for v, role in roles.items() if role == "patron")
    regular = next(v for v, role in roles.items() if role != "patron")
    assert found(patron) == []
    assert found("nobody") == [("visits[0].on_outcome.o_tonic.credits", "unknown_id")]
    assert found(regular) == [("visits[0].on_outcome.o_tonic.credits", "not_patron")]
