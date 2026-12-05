"""Patrons' trust (docs/decisions/trust.md, "Per-patron trust, no global meter"; story bible, "Trust"): it rises when a
promise is kept, by more for the real problem said aloud than for the request, falls when promised work lapses, and
never moves for a regular or for a visit that was let go unserved."""
from gotobeds_app.engine import BROKEN_PROMISE, TRUST_FOR, EndSlot, HandOver, Next, Serve, Thread, apply, new_game, trust
from tests.back_room_contract.build import world
from tests.visits_contract.build import do, owing, to_slot


def test_fixing_the_real_problem_earns_more_than_doing_what_was_asked() -> None:
    assert TRUST_FOR["real_problem"] > TRUST_FOR["request"] > TRUST_FOR["neither"] == 0 > BROKEN_PROMISE


def test_a_concluding_serve_moves_the_patrons_trust_by_what_it_met() -> None:
    w = world()
    for remedy, meets in (("real", "real_problem"), ("odd", "neither")):
        after = apply(new_game(1, w), Serve("v_pat", "c1", remedy), w)
        assert trust(after, "pat") == TRUST_FOR[meets]


def test_a_regular_keeps_no_trust() -> None:
    w = world()
    s = do(new_game(1, w), w, Next(), Serve("v_reg", "c1", "real"))
    assert s.trust == ()


def test_owed_work_moves_trust_when_it_is_done_not_when_it_is_promised() -> None:
    w = world()
    owed = owing(new_game(1, w), w, Serve("v_pat", "c1", "tea"), "tea")
    assert trust(owed, "pat") == 0
    assert trust(apply(owed, HandOver("v_pat"), w), "pat") == TRUST_FOR["request"]
    renew = to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night")
    assert trust(renew, "pat") == 0
    assert trust(apply(renew, Thread("v_pat", ("a", "b", "c")), w), "pat") == TRUST_FOR["request"]


def test_a_promise_that_lapses_breaks_trust_and_an_unserved_visit_does_not() -> None:
    w = world()
    promised = to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 4, "morning")
    assert promised.ledger == () and ("v_pat", "none") in promised.results
    assert trust(promised, "pat") == BROKEN_PROMISE
    neglected = to_slot(do(new_game(1, w), w, EndSlot()), w, 4, "morning")
    assert ("v_pat", "none") in neglected.results and trust(neglected, "pat") == 0
