"""An ordinary customer let go at the counter has been at it, so their villager is met then and a story beat of theirs
later the same day opens with no second arrival (engine/standing/met.py)."""
from gotobeds_app.engine import arriving, met, new_game
from gotobeds_app.engine.counter.visits import go
from gotobeds_app.services import shipped

W = shipped().world()
BEAT = min(W.content.customers.visits if W.content.customers else ())


def test_a_customer_let_go_meets_their_villager() -> None:
    villager = W.content.visit_by_id[BEAT].villager
    gone = go(new_game(1, W), W, BEAT)
    assert villager in met(gone)
    assert arriving(gone, W.content, (villager,), ()) == ()
