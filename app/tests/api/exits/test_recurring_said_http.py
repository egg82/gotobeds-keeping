"""A recurring visit served again after an earlier episode of it lapsed says what this serve did, never what the
earlier episode ended on (docs/decisions/counter.md, "Every visit ends with the visitor going"), over the real API."""
import secrets
from collections.abc import Callable

import pytest

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.seeding.played import until
from tests.api.test_make_http import Maker, Save

VISIT = "ivy_hands_chilblains"
SEED = 0


def lapsed_and_back(world: engine.World) -> Callable[[engine.State], bool]:
    """The diligent player's game from seed 0 to the morning Ivy's chilblains come back, after her first promise lapsed."""
    return lambda s: engine.counter(s, world) == VISIT and any(b == VISIT for b, _ in s.results)


def fixed_bits(bits: int) -> int:
    return SEED


@pytest.fixture
def save(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> Save:
    monkeypatch.setattr(secrets, "randbits", fixed_bits)
    made = Save(make_client)
    world = world_of(made)
    state = seed(made, until(shipped(), world, "diligent", SEED, lapsed_and_back(world)))
    assert [r for b, r in state.results if b == VISIT] == ["none"]
    return made


def test_serving_the_returned_visit_says_its_new_promise_not_the_lapse_before(save: Save) -> None:
    sent = save.send("serve", {"visit": VISIT, "condition": "chilblains", "remedy": "comfrey"})
    assert sent.status_code == 200
    body = sent.json()
    assert [line["id"] for line in body["said"]][:1] == ["customer_promised"] and body["meets"] is None
