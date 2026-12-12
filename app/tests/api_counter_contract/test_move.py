"""Moving a set-aside unit over HTTP: a game dealt seed 6 and played by the diligent player reaches day 6 with Amos's plaster
set aside and Wilf's, for the same remedy, still owed. The wall note of the promise without a unit offers the move naming
the other villager; the move re-points the unit; each refusal is a 422 with its code and leaves the log as it was."""
import secrets
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.seeding.played import until
from tests.api.test_make_http import Maker, Save

SEED = 6


def squeezed(state: engine.State) -> bool:
    held = {o.owes for o in state.ledger if o.set_aside}
    return any(o.owes in held and not o.set_aside for o in state.ledger)


def fixed_bits(bits: int) -> int:
    return SEED


@pytest.fixture
def save(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> Save:
    monkeypatch.setattr(secrets, "randbits", fixed_bits)
    made = Save(make_client)
    seed(made, until(shipped(), world_of(made), "diligent", SEED, squeezed))
    return made


def notes(save: Save) -> dict[str, Any]:
    return {n["visit"]: n for n in save.state()["ledger"]}


def test_the_note_without_a_unit_offers_the_move_naming_the_villager_who_holds_one(save: Save) -> None:
    ledger = notes(save)
    assert (ledger["amos_ache_stiff"]["set_aside"], ledger["amos_ache_stiff"]["move"]) == (True, None)
    move = ledger["wilf_ache_stiff"]["move"]
    assert (move["source"], move["villager"]["id"], move["remedy"]["id"]) == ("amos_ache_stiff", "amos", "mustard_plaster")
    assert ledger["hob_hands_chapped"]["move"] is None, "nobody holds a goose fat rub for him to take"


def test_a_move_re_points_the_unit_and_the_offer_then_runs_the_other_way(save: Save) -> None:
    moved = save.send("move_aside", {"visit": "wilf_ache_stiff", "source": "amos_ache_stiff"})
    assert moved.status_code == 200
    ledger = notes(save)
    assert (ledger["wilf_ache_stiff"]["set_aside"], ledger["amos_ache_stiff"]["set_aside"]) == (True, False)
    assert (ledger["wilf_ache_stiff"]["move"], ledger["amos_ache_stiff"]["move"]["source"]) == (None, "wilf_ache_stiff")
    assert ledger["wilf_ache_stiff"]["calls_back"] is not None and ledger["amos_ache_stiff"]["calls_back"] is None


@pytest.mark.parametrize(("payload", "code"), [
    ({"visit": "nobody", "source": "amos_ache_stiff"}, "not_owed"),
    ({"visit": "wilf_ache_stiff", "source": "ivy_hands_chilblains"}, "not_same_remedy"),
    ({"visit": "amos_ache_stiff", "source": "wilf_ache_stiff"}, "already_set_aside"),
    ({"visit": "wilf_ache_stiff", "source": "wilf_ache_stiff"}, "nothing_set_aside"),
])
def test_a_move_the_rules_refuse_is_422_with_its_code_and_writes_nothing(save: Save, payload: dict[str, str], code: str) -> None:
    before = save.state()["ledger"]
    refused = save.send("move_aside", payload)
    assert (refused.status_code, refused.json()) == (422, {"error": code})
    assert save.state()["ledger"] == before
