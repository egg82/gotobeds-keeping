"""A villager served at the counter while the shop holds their remedy takes it on the spot (docs/decisions/counter.md,
"A promised remedy is set aside, and collected"): the call-back is only for a remedy the shop does not have free when
they are served. Fixtures: `stocked.py` (case_a's `cured_a` owes `tea`)."""
from gotobeds_app.engine import Serve, SetAside, apply, counter

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED_ONE, CURED_THREE = Serve("d_one", "c1", "r1"), Serve("d_three", "c1", "r1")


def test_served_with_one_free_on_the_shelf_they_take_it_then_and_the_counter_moves_on() -> None:
    w = s.world(((1, b.day_of(["d_three", "s_one"])),), tea=1)
    after = apply(b.start(w), CURED_THREE, w)
    assert after.ledger == () and after.results == (("d_three", "cured_a"),) and after.held("tea") == 0
    assert counter(after, w) == "s_one" and after.hours_left == b.start(w).hours_left


def test_served_while_the_only_one_is_set_aside_for_someone_else_they_are_owed_and_nothing_is_taken_from_the_other() -> None:
    w = s.world(((1, b.day_of(["d_one", "d_three"], ["s_one"])),), tea=1)
    first = apply(b.owing(b.start(w), w, CURED_ONE, "tea"), SetAside("d_one"), w)
    assert first.held("tea") == 0 and counter(first, w) == "d_three"
    second = apply(first, CURED_THREE, w)
    assert [(o.visit, o.owes, o.set_aside) for o in second.ledger] == [("d_one", "tea", True), ("d_three", "tea", False)]
    assert second.results == ()

