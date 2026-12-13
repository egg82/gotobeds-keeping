"""Wat's terms over HTTP: promising his renewal keeps him at the counter with his terms and what each brings in, the
`terms` command takes one and he answers it, and a term not offered is refused."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed
from tests.api.test_make_http import Save

WORLD = shipped().world()
VISIT = "wat_kit_renewal"


def test_wats_terms_are_offered_taken_and_answered(make_client: Callable[[int], TestClient]) -> None:
    save = Save(make_client)
    seed(save, lambda s: None if engine.counter(s, WORLD) == VISIT else engine.EndSlot())
    sent = save.send("serve", {"visit": VISIT, "condition": "keeping_slack", "remedy": "renew"}).json()
    counter = sent["state"]["counter"]
    assert counter["beat"] == VISIT and [line["id"] for line in counter["lines"]] == ["wat_leaves_ring"]
    assert [(t["term"], t["kind"]) for t in counter["terms"]] == [
        ("wat_chestnuts", "rarity"), ("wat_spirits", "secret"), ("wat_nothing", "nothing")]
    refused = save.send("terms", {"visit": VISIT, "term": "bryony_sundew"})
    assert (refused.status_code, refused.json()) == (422, {"error": "unknown_term"})
    taken = save.send("terms", {"visit": VISIT, "term": "wat_spirits"}).json()
    said = [line["id"] for line in taken["said"]]
    [visit] = [v for v in WORLD.content.visits if v.id == VISIT]
    assert said == ["wat_pays_spirits", visit.leaves["promised"]]  # then he goes, on his own exit
    after, customers = taken["state"]["counter"], WORLD.content.customers
    assert after is None or (customers is not None and after["beat"] in customers.visits) or \
        WORLD.content.visit_by_id[after["beat"]].settles  # he has gone; any after him are ordinary customers or a standing trade
    [owed] = [e for e in taken["state"]["ledger"] if e["visit"] == VISIT]
    assert owed["terms"] == [] and owed["taken"]["page"] == "Spirits"
