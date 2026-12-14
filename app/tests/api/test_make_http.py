"""Stock, recipes and the make command over HTTP, against the shipped days one and two."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.api.stock_views import recipes_view
from gotobeds_app.services import shipped
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
BRYONY_NOTE = "Bryony, for the cuts on her hands. She won't ask till they're bad, so don't let Wilf have the last of it."


class Save:
    def __init__(self, make_client: Maker) -> None:
        self.client = make_client(1)
        self.id = self.client.post("/api/saves", headers=W).json()["save_id"]
        self.log = 0

    @classmethod
    def of(cls, client: TestClient, save_id: int) -> "Save":
        """A `Save` over a save `client` already made, with nothing in its log yet."""
        save = cls.__new__(cls)
        save.client, save.id, save.log = client, save_id, 0
        return save

    def send(self, kind: str, payload: Mapping[str, object] | None = None):
        body = {"after": self.log, "kind": kind, "payload": payload or {}}
        sent = self.client.post(f"/api/saves/{self.id}/commands", headers=W, json=body)
        if sent.status_code == 200:
            self.log += 1
        return sent

    def promise_first(self):
        """Promises the guided First her sleep tea, which leaves her commission open on the wall till she calls back."""
        return self.send("serve", {"visit": FIRST.visit, "condition": "bryony_sleepless", "remedy": "sleep_tea"})

    def past_first(self):
        """Serves the guided First its neutral answer (`tests/guided.py`): the engine holds the day until she is answered."""
        return self.send("serve", {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy})

    def state(self) -> dict[str, Any]:
        return self.client.get(f"/api/saves/{self.id}/state").json()


def test_day_one_opens_with_its_stock_and_nothing_to_make(make_client: Maker):
    state = Save(make_client).state()
    assert state["stock"] == [
        {"id": "bottled_stock", "kind": "remedy", "name": "Bottled remedies for Coldhythe", "icon": "water", "count": 1, "no_more": False, "ebba_notes": []},
        {"id": "reed_salve", "kind": "remedy", "name": "Salve for reed cuts", "icon": "honey", "count": 1, "no_more": True, "ebba_notes": [BRYONY_NOTE]},
        {"id": "valerian", "kind": "ingredient", "name": "Valerian", "icon": "valerian", "count": 1, "no_more": False, "ebba_notes": []},
    ]
    assert state["recipes"] == []


def test_ebbas_label_offers_the_sleep_tea_with_its_hours_and_making_it_moves_the_stock(make_client: Maker):
    save = Save(make_client)
    afternoon = save.past_first().json()["state"]
    assert afternoon["counter"]["beat"] == "sleep_tea_label"
    assert afternoon["recipes"] == [{
        "id": "sleep_tea", "makes": {"id": "sleep_tea", "name": "Sleep tea"}, "hours": 2, "refused": None, "missing": [], "author": "ebba", "forgotten": False,
        "inputs": [{"ingredient": {"id": "valerian", "name": "Valerian", "icon": "valerian"}, "count": 1}],
        "owed_to": [], "preselected": None, "held_for": [],
    }]
    made = save.send("make", {"recipe": "sleep_tea"}).json()
    assert (made["said"], made["meets"], made["passed"]) == ([], None, [])
    assert made["state"]["hours_left"] == afternoon["hours_left"] - 2
    assert [(s["id"], s["kind"], s["count"]) for s in made["state"]["stock"]] == [
        ("bottled_stock", "remedy", 1), ("reed_salve", "remedy", 1), ("sleep_tea", "remedy", 1)]
    assert [(r["id"], r["refused"], [m["ingredient"]["id"] for m in r["missing"]]) for r in made["state"]["recipes"]] == [
        ("sleep_tea", "not_in_stock", ["valerian"])], "the valerian is used: the card stays, saying it needs more"
    assert save.state() == made["state"]


def test_a_make_the_rules_refuse_is_422_with_its_code_and_writes_nothing(make_client: Maker):
    save = Save(make_client)
    for payload, code in [({"recipe": "sleep_tea"}, "unknown_recipe"), ({"recipe": "nothing"}, "unknown_recipe"),
                          ({"recipe": 3}, "bad_payload"), ({}, "bad_payload")]:
        refused = save.send("make", payload)
        assert (refused.status_code, refused.json()) == (422, {"error": code})
    assert save.state()["commands"] == 0


def test_a_trade_says_whether_it_can_be_taken(make_client: Maker):
    save = Save(make_client)
    save.promise_first()
    save.send("end_slot")
    trade = save.send("end_slot").json()["state"]["counter"]["trade"]
    assert trade["takeable"] is True
    after = save.send("trade", {"visit": "wilf_eels"}).json()["state"]
    assert [s["id"] for s in after["stock"]] == ["bottled_stock", "cold_eel", "valerian"]


def test_salting_the_kept_eel_says_the_shops_line_and_leaves_the_eel(make_client: Maker):
    save = Save(make_client)
    save.promise_first()
    for kind, payload in [("end_slot", {}), ("end_slot", {}), ("trade", {"visit": "wilf_eels"}),
                          ("end_slot", {}), ("trade", {"visit": "josiah_cart"}), ("end_slot", {})]:
        assert save.send(kind, payload).status_code == 200
    assert [(r["id"], r["refused"]) for r in save.state()["recipes"]] == [("sleep_tea", None), ("salt_eel", None), ("chestnut_bottle", "not_in_stock")]
    salted = save.send("make", {"recipe": "salt_eel"}).json()
    assert [ln["id"] for ln in salted["said"]] == ["eel_salt_unchanged"]
    assert salted["said"][0]["speaker"] == {"kind": "shop", "id": None, "name": None} and salted["meets"] is None
    assert [(s["id"], s["count"]) for s in salted["state"]["stock"]] == [("cold_eel", 1), ("valerian", 1)]


def test_the_make_sheet_asks_who_a_remedy_is_for_and_chooses_only_when_one_promise_wants_it() -> None:
    world = shipped().world()
    noon = replace(engine.new_game(1, world), slot=engine.Slot.AFTERNOON, stock=(("valerian", 1),))
    tea = engine.Open("bryony_gran_tired", 9, "sleep_tea", "bryony_sleep_tea")
    boy = engine.Open("lettice_son_walks", 9, "sleep_tea", "boy_sleep_tea")

    def sheet(*ledger: engine.Open) -> tuple[list[str], str | None]:
        [recipe] = [r for r in recipes_view(replace(noon, ledger=ledger), world) if r.id == "sleep_tea"]
        return [o.visit for o in recipe.owed_to], recipe.preselected

    assert sheet() == ([], None)
    assert sheet(tea) == (["bryony_gran_tired"], "bryony_gran_tired")
    assert sheet(tea, boy) == (["bryony_gran_tired", "lettice_son_walks"], None), "two promises: the player picks"
    assert sheet(replace(tea, set_aside=True), boy) == (["lettice_son_walks"], "lettice_son_walks")
