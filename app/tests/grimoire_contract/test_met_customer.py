"""An ordinary customer let go at the counter has been at it, so their villager is met then and a story beat of theirs
later the same day opens with no second arrival (engine/standing/met.py). Every villager the pool brings."""
import pytest

from gotobeds_app.engine import arriving, met, new_game
from gotobeds_app.engine.counter.visits import go
from gotobeds_app.services import shipped

W = shipped().world()
POOL = sorted(W.content.customers.visits if W.content.customers else ())


@pytest.mark.xfail(strict=True, reason="a customer let go records nothing, so their villager stays unmet (#482)")
@pytest.mark.parametrize("beat", POOL)
def test_a_customer_let_go_meets_their_villager(beat: str) -> None:
    villager = W.content.visit_by_id[beat].villager
    gone = go(new_game(1, W), W, beat)
    assert villager in met(gone, W.content)
    assert arriving(gone, W.content, (villager,)) == ()
