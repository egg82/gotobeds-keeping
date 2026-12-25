"""The jar shelf over HTTP, on the back-room releasing fixture with jars of its own: a jar not yet earned shows its title
and nothing else (a spoiler, not even that), a command that earns one keeps it on the account, unseen until the shelf
marks it, the save that earned it can go and the jar stays, and another browser's shelf is its own."""
from dataclasses import replace

import pytest
from fastapi import FastAPI

from gotobeds_app.content import Unthreading
from gotobeds_app.engine import Achievement
from tests.api.test_make_http import W, Maker, Save
from tests.back_room_contract.test_release import world
from tests.minigames.unthread.sample import first, maud

JARS = (Achievement("released", "Letting out a hem", "Undone, once", "working", "releasing", "draft"),
        Achievement("real", "Not what they asked for", "The real trouble", "met", "real_problem", "draft"),
        Achievement("hidden", "The drowned ending", "Under the water", "met", "real_problem", "draft", spoiler=True))


def jarred(make_client: Maker) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    w = world()
    w = replace(w, content=replace(w.content, achievements=JARS))
    unthreads = {"first": Unthreading("r", first()), "maud": Unthreading("r", maud())}
    app.state.services = replace(app.state.services, world=w, unthreads=unthreads)
    return save


def shelf_of(save: Save) -> list[dict[str, object]]:
    answer = save.client.get("/api/achievements")
    assert answer.status_code == 200
    return answer.json()["jars"]


def test_a_jar_not_yet_earned_shows_its_title_and_never_its_condition_and_a_spoiler_shows_nothing(make_client: Maker) -> None:
    jars = shelf_of(jarred(make_client))
    locked = {"earned": False, "label": None, "unseen": False}
    assert jars == [{"id": "released", "title": "Letting out a hem", **locked},
                    {"id": "real", "title": "Not what they asked for", **locked},
                    {"id": "hidden", "title": None, **locked}]
    assert "releasing" not in str(jars) and "real_problem" not in str(jars) and "drowned" not in str(jars)


def test_the_command_that_earns_a_jar_keeps_it_on_the_account_past_its_save(make_client: Maker) -> None:
    save = jarred(make_client)
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "renew"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200
    assert [j["earned"] for j in shelf_of(save)] == [False, False, False]
    assert save.send("unthread", {"visit": "v_pat", "charms": ["lead"]}).json()["meets"] == "request"
    assert [(j["id"], j["earned"], j["label"], j["unseen"]) for j in shelf_of(save)][:2] == [
        ("released", True, "Undone, once", True), ("real", False, None, False)]
    assert save.client.delete(f"/api/saves/{save.id}", headers=W).status_code == 204
    assert [j["earned"] for j in shelf_of(save)] == [True, False, False]
    stranger = jarred(make_client)
    assert [j["earned"] for j in shelf_of(stranger)] == [False, False, False]


def test_opening_the_shelf_marks_only_the_jars_it_showed(make_client: Maker) -> None:
    save = jarred(make_client)
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "renew"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200
    assert save.send("unthread", {"visit": "v_pat", "charms": ["lead"]}).status_code == 200
    assert save.client.post("/api/achievements/seen", headers=W, json={"ids": ["real"]}).status_code == 204
    assert shelf_of(save)[0]["unseen"] is True
    assert save.client.post("/api/achievements/seen", headers=W, json={"ids": ["released"]}).status_code == 204
    assert [j["unseen"] for j in shelf_of(save)] == [False, False, False]


@pytest.mark.xfail(strict=True, reason="ids reach the database unchecked, so one with a NUL answers a plain 500")
def test_a_jar_id_no_jar_has_is_ignored(make_client: Maker) -> None:
    save = jarred(make_client)
    sent = save.client.post("/api/achievements/seen", headers=W, json={"ids": ["nope", "\x00"]})
    assert sent.status_code == 204
