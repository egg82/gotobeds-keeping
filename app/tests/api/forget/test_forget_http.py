"""A forgetting over HTTP, against the back-room forgetting fixture (`tests/back_room_contract/test_forgetting.py`): the
night's listing is the burn's commit preview (the fewest memories and the labels they blank), the case's public table
carries no answer, and the `burn` command forgets, spending the memory the listing named."""
from dataclasses import replace

from fastapi import FastAPI

from gotobeds_app.api.views.forgetting import forget_work_view
from gotobeds_app.content import forget_tables_of
from tests.api.test_make_http import Maker, Save
from tests.back_room_contract.test_forgetting import owed, world
from tests.minigames.forget.sample import bundle, first


def _fixture(make_client: Maker) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    app.state.services = replace(app.state.services, world=world(),
                                 forgettings=forget_tables_of({"first": first(), "bundle": bundle()}))
    return save


def _owed_at_night(save: Save) -> None:
    assert save.send("make", {"recipe": "tea"}).status_code == 200
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "renew"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200


def test_the_listing_names_the_memory_it_costs(make_client: Maker) -> None:
    save = _fixture(make_client)
    _owed_at_night(save)
    state = save.state()
    [work] = state["forget_work"]
    assert (work["visit"], work["forgetting"], work["hours"], work["fewest"], work["blanks"]) == ("v_pat", "first", 6, 1, ["Tea"])
    assert (work["workable"], work["short_of_memories"]) == (True, False)
    assert [e["forgets"] for e in state["ledger"]] == ["first"]


def test_a_shopkeeper_with_too_few_memories_sees_the_bundle_greyed_before_opening_it() -> None:
    w = world()
    [work] = forget_work_view(owed(w, "real", made=(("tea", 1),)), w)
    assert (work.workable, work.short_of_memories, work.fewest, work.blanks) == (False, True, 3, ["Tea"])


def test_the_case_table_carries_no_answer(make_client: Maker) -> None:
    save = _fixture(make_client)
    table = save.client.get("/api/forgettings/first").json()
    assert set(table) == {"id", "everyday", "herbs", "height", "ties", "burn", "spare", "wish", "guide", "done"}
    assert [h["id"] for h in table["herbs"]] == ["wed", "door", "son"]
    assert table["herbs"][2]["catches_from"] == "door"
    assert (table["burn"], table["spare"], table["wish"]) == (["door"], ["son"], None)
    assert table["everyday"] is False
    assert [s["act"] for s in table["guide"]] == ["light", "cut", "commit"]
    assert "door_forgotten" not in str(table)
    assert save.client.get("/api/forgettings/nope").status_code == 404


def test_burn_forgets_and_spends_the_memory_named(make_client: Maker) -> None:
    save = _fixture(make_client)
    _owed_at_night(save)
    spoiled = save.send("burn", {"visit": "v_pat", "light": "door", "wet": None, "cut": None})
    assert (spoiled.status_code, spoiled.json()) == (422, {"error": "unforgotten"})
    done = save.send("burn", {"visit": "v_pat", "light": "door", "wet": None, "cut": "door_son"}).json()
    assert done["meets"] == "request"
    assert done["state"]["costs"]["memories_spent"] == 1 and done["state"]["forget_work"] == []
    assert done["state"]["costs"]["next_memory"] is None  # the tea was the only recipe made, and its label is blank
