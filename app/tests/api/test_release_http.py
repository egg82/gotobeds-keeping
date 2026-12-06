"""A releasing over HTTP, against the back-room releasing fixture (`tests/back_room_contract/test_release.py`): the
night's listing is the unthread's commit preview (the morning it sleeps through and who comes later), the case's
public table carries no answer, and the `unthread` command releases, says the patron's reply and sleeps through the
morning."""
from dataclasses import replace

from fastapi import FastAPI

from gotobeds_app.content import Unthreading
from tests.api.test_make_http import Maker, Save
from tests.back_room_contract.test_release import world
from tests.minigames.unthread.sample import first, maud


def release_save(make_client: Maker) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    w = world()
    unthreads = {"first": Unthreading("r", first()), "maud": Unthreading("r", maud())}
    app.state.services = replace(app.state.services, world=w, unthreads=unthreads)
    return save


def owed_at_night(save: Save) -> None:
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "renew"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200


def test_the_listing_says_the_morning_it_sleeps_through_and_who_comes_later(make_client: Maker) -> None:
    save = release_save(make_client)
    owed_at_night(save)
    state = save.state()
    [work] = state["release_work"]
    assert (work["visit"], work["release"], work["ring"], work["hours"], work["workable"]) == ("v_pat", "first", "r", 6, True)
    assert (work["one_tap"], work["line"]) == (False, None), "a releasing with a choice in it says nothing under the ring"
    assert work["sleeps"]["day"] == state["day"] + 1
    assert [p["id"] for p in work["later"]] == ["reg"]
    assert [e["releases"] for e in state["ledger"]] == ["first"]


def test_the_case_table_carries_no_answer(make_client: Maker) -> None:
    save = release_save(make_client)
    table = save.client.get(f"/api/saves/{save.id}/unthreadings/first").json()
    assert set(table) == {"id", "charms", "gone", "inert", "subjects", "frees", "settled", "hours", "guide", "done", "takes_off"}
    assert [c["id"] for c in table["charms"]] == ["thread", "brass", "grass", "lead", "feather"]
    assert (table["gone"], table["inert"]) == ([], [])
    assert (table["frees"], table["settled"], table["hours"]) == (["supper"], [], 1)
    assert [s["act"] for s in table["guide"]] == ["take", "commit"] and table["guide"][0]["charm"] == "lead"
    assert table["takes_off"] == [], "a guided First is played, so no set is given away"
    assert "supper_freed" not in str(table)
    assert save.client.get(f"/api/saves/{save.id}/unthreadings/nope").status_code == 404


def test_unthread_releases_says_the_reply_and_sleeps_through_the_morning(make_client: Maker) -> None:
    save = release_save(make_client)
    owed_at_night(save)
    spoiled = save.send("unthread", {"visit": "v_pat", "charms": ["thread"]})
    assert (spoiled.status_code, spoiled.json()) == (422, {"error": "unreleased"})
    done = save.send("unthread", {"visit": "v_pat", "charms": ["lead"]}).json()
    assert done["meets"] == "request" and [ln["id"] for ln in done["said"]] == ["l"]
    assert done["state"]["wall"] == [] and done["state"]["costs"]["mornings_slept"] == 1
    morning = save.send("end_slot").json()["state"]
    assert morning["slot"] == "afternoon" and morning["counter"]["beat"] == "v_reg"


def test_a_case_opens_on_its_ring_as_the_save_left_it(make_client: Maker) -> None:
    """The fixture's two cases share ring `r`: once Maud's releasing lets it out (lead, button and Abner's charm off), the
    First's table opens with the lead gone from the whole cord."""
    save = release_save(make_client)
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "real"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200
    assert save.send("unthread", {"visit": "v_pat", "charms": ["lead", "button", "abner"]}).status_code == 200
    table = save.client.get(f"/api/saves/{save.id}/unthreadings/first").json()
    assert [c["id"] for c in table["charms"]] == ["thread", "brass", "grass", "lead", "feather"]
    assert table["gone"] == ["lead"]
    assert table["settled"] == []


def test_a_ring_on_the_wall_is_drawn_from_its_cord_without_a_guide(make_client: Maker) -> None:
    save = release_save(make_client)
    owed_at_night(save)
    cord = save.client.get(f"/api/saves/{save.id}/rings/r/cord").json()
    assert [c["id"] for c in cord["charms"]] == ["thread", "brass", "grass", "lead", "feather"]
    assert (cord["guide"], cord["done"]) == ([], "")
    assert save.client.get(f"/api/saves/{save.id}/rings/nope/cord").status_code == 404


def test_a_one_tap_case_lists_the_charms_the_command_takes_off(make_client: Maker) -> None:
    save = release_save(make_client)
    owed_at_night(save)
    app = save.client.app
    assert isinstance(app, FastAPI)
    release = app.state.services.world.releases["maud"]
    assert release.one_tap()
    table = save.client.get(f"/api/saves/{save.id}/unthreadings/maud").json()
    assert table["takes_off"] and tuple(table["takes_off"]) == release.unthread(()).taken
    cord = save.client.get(f"/api/saves/{save.id}/rings/r/cord").json()
    assert cord["takes_off"] == [], "a ring's cord gives no set away"
