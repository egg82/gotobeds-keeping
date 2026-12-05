"""Trust bands and the floor (docs/decisions/trust.md, "Per-patron trust, no global meter"; design doc, "Consequences"):
trust below 0 is wary, from `BOND` up is close, between is even; once a patron's trust has reached `BOND`, a broken
promise takes it no lower than `BOND`, while trust under the bond still falls."""
import pytest

from gotobeds_app.engine import BANDS, BOND, BROKEN_PROMISE, Serve, TRUST_FOR, apply, band, new_game, trust
from tests.trust_contract.build import with_trust, world
from tests.visits_contract.build import to_slot


def test_the_bands_run_lowest_first_and_a_bond_lies_above_a_fresh_start() -> None:
    assert BANDS == ("wary", "even", "close")
    assert BOND > 0 > BROKEN_PROMISE


@pytest.mark.parametrize(("value", "expected"), [
    (-2, "wary"), (-1, "wary"), (0, "even"), (BOND - 1, "even"), (BOND, "close"), (BOND + 4, "close"),
])
def test_each_trust_stands_in_one_band(value: int, expected: str) -> None:
    assert band(with_trust(new_game(1, world()), value), "pat") == expected


def test_a_patron_never_moved_is_even() -> None:
    assert band(new_game(1, world()), "pat") == "even"


def _lapsed(start: int) -> int:
    """`pat`'s trust after starting at `start` and letting a promised threading lapse."""
    w = world()
    promised = apply(with_trust(new_game(1, w), start), Serve("v_pat", "c1", "renew"), w)
    after = to_slot(promised, w, 4, "morning")
    assert ("v_pat", "none") in after.results
    return trust(after, "pat")


@pytest.mark.parametrize("start", [BOND, BOND + 1])
def test_a_broken_promise_never_takes_an_earned_bond_below_the_floor(start: int) -> None:
    assert _lapsed(start) == max(start + BROKEN_PROMISE, BOND)


@pytest.mark.parametrize("start", [BOND - 1, 0])
def test_trust_under_the_bond_still_falls_for_a_broken_promise(start: int) -> None:
    assert _lapsed(start) == start + BROKEN_PROMISE


def test_a_kept_promise_still_raises_a_bond() -> None:
    w = world()
    after = apply(with_trust(new_game(1, w), BOND), Serve("v_pat", "c1", "real"), w)
    assert trust(after, "pat") == BOND + TRUST_FOR["real_problem"]
