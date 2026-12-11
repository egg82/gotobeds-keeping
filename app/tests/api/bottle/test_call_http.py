"""A calling back over HTTP, against the back-room calling fixture (`tests/back_room_contract/test_call.py`): the
night's listing is the seal's preview (its years from the same price the command pays), the case's public table carries
no answer, and the `call_back` command calls, says the patron's reply and hangs the ring with no due date."""
from dataclasses import replace

from fastapi import FastAPI

from gotobeds_app.content.callings import BottleCalling, bottle_tables_of
from tests.api.test_make_http import Maker, Save
from tests.back_room_contract.test_call import world
from tests.minigames.bottle.sample import first, lettice


def _fixture(make_client: Maker) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    callings = {"first": BottleCalling("band", first()), "lettice": BottleCalling("jory", lettice())}
    app.state.services = replace(app.state.services, world=world(), bottles=bottle_tables_of(callings))
    return save


def _owed_at_night(save: Save, remedy: str = "renew") -> None:
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": remedy}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200


def test_the_listing_is_the_seal_preview_with_its_years(make_client: Maker) -> None:
    save = _fixture(make_client)
    _owed_at_night(save)
    state = save.state()
    [work] = state["call_work"]
    assert (work["visit"], work["calling"], work["ring"], work["hours"], work["years"], work["workable"]) == (
        "v_pat", "first", "band", 6, 3, True)
    assert work["years"] == state["costs"]["next_keeping_years"]
    assert work["first"] is True  # no calling back is done yet: this is the one whose guided First plays
    assert [e["calls"] for e in state["ledger"]] == ["first"]


def test_the_case_table_carries_no_answer(make_client: Maker) -> None:
    save = _fixture(make_client)
    table = save.client.get("/api/callings/lettice").json()
    assert set(table) == {"id", "items", "subjects", "comes", "gentle", "layers", "laid", "guide", "done", "everyday"}
    assert table["everyday"] is False and table["laid"] == []
    assert [i["id"] for i in table["items"]] == ["water", "braid", "mirror", "honey", "salt", "sundew"]
    assert table["items"][5]["ingredient"] == "sundew" and table["subjects"][1]["fen"] is True
    assert (table["comes"], table["gentle"], table["layers"]) == (["jory"], True, 5)
    assert [s["act"] for s in table["guide"]] == ["add"] * 5 + ["seal"] and table["guide"][0]["item"] == "sundew"  # a derived walk
    assert "jory_comes" not in str(table)
    assert save.client.get("/api/callings/nope").status_code == 404


def test_call_back_calls_says_the_reply_and_hangs_the_ring(make_client: Maker) -> None:
    save = _fixture(make_client)
    _owed_at_night(save)
    wrong = save.send("call_back", {"visit": "v_pat", "layers": ["honey", "water"]})
    assert (wrong.status_code, wrong.json()) == (422, {"error": "uncalled"})
    done = save.send("call_back", {"visit": "v_pat", "layers": ["water", "honey"]}).json()
    assert done["meets"] == "request" and [ln["id"] for ln in done["said"]] == ["l"]
    [ring] = done["state"]["wall"]
    assert (ring["ring"], ring["due"], ring["renewal"]) == ("band", None, None)
    assert done["state"]["costs"]["years_spent"] == 3 and done["state"]["call_work"] == []


def test_sealing_without_the_sundew_is_refused(make_client: Maker) -> None:
    save = _fixture(make_client)
    _owed_at_night(save, "real")
    refused = save.send("call_back", {"visit": "v_pat", "layers": ["sundew", "water", "braid", "mirror", "honey"]})
    assert (refused.status_code, refused.json()) == (422, {"error": "not_in_stock"})
