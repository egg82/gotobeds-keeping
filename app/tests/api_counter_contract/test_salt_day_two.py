"""Day two's salt (#397): Josiah's cart brings it in the morning, and the eels can be salted then. The want holds the
morning while its recipe can be made; its note follows the salt; ending the morning with it open walks past it for good,
so it never holds a slot again, and its note stays on the wall."""
from typing import Any

from .play import SERVE, Maker, Play, start


def night(make_client: Maker) -> Play:
    """A save at day one's night: Bryony served a tonic (nothing owed) and the label read. The morning then ends, and the
    afternoon passes on its own: nothing open is owed anything it could make."""
    play = start(make_client)
    play.send("serve", SERVE)
    play.send("next")
    play.send("end_slot")
    return play


def morning_after_the_cart(make_client: Maker) -> Play:
    """Day two's morning with Wilf's eel in, the want up, Josiah's salt just traded for, and the customer after him let
    go."""
    play = night(make_client)
    for kind, payload in (("trade", {"visit": "wilf_eels"}), ("next", {}), ("end_slot", {}), ("trade", {"visit": "josiah_cart"})):
        assert play.send(kind, payload).status_code == 200
    play.let_customers_go()  # the morning's ordinary customer, after the cart
    return play


def note(state: Any) -> tuple[str, bool, str | None, Any]:
    [want] = state["wants"]
    now: str | None = None if want["under"] is None else want["under"]["spans"][0]["text"]
    return want["line"]["spans"][0]["text"], want["come"], now, want["arrives"]


def test_before_the_cart_the_note_says_the_carter_comes_today(make_client: Maker):
    play = night(make_client)
    play.send("trade", {"visit": "wilf_eels"})
    play.send("next")
    tuesday = play.send("end_slot").json()["state"]
    text, come, now, arrives = note(tuesday)
    assert (tuesday["day"], text, come, now, arrives["day"]) == (2, "You need salt for the eels.", False, None, 2)
    [eels] = [r for r in tuesday["recipes"] if r["id"] == "salt_eel"]
    assert (eels["refused"], [m["ingredient"]["id"] for m in eels["missing"]]) == ("not_in_stock", ["salt"]), \
        "no salt yet: the eels' make is stood down, saying it needs salt"


def test_after_the_cart_the_mortar_is_lit_with_the_eels_and_the_morning_is_held(make_client: Maker):
    state = morning_after_the_cart(make_client).state().json()
    assert note(state) == ("The salt has come.", True, "You can salt the eels now.", None), "it never names the carter again"
    assert [(r["id"], r["refused"]) for r in state["recipes"] if r["id"] == "salt_eel"] == [("salt_eel", None)]
    assert (state["counter"], state["slot"], state["slot_done"]) == (None, "morning", False)


def test_turning_it_down_frees_the_morning(make_client: Maker):
    play = morning_after_the_cart(make_client)
    gone = play.send("decline", {"visit": "salt_jar_empty"}).json()["state"]
    assert (gone["wants"], gone["slot_done"]) == ([], True)


def test_salting_the_eels_clears_it(make_client: Maker):
    play = morning_after_the_cart(make_client)
    salted = play.send("make", {"recipe": "salt_eel"}).json()["state"]
    assert (salted["wants"], salted["slot_done"]) == ([], True)


def test_ending_the_morning_walks_past_it_and_it_never_holds_again_though_its_note_stays(make_client: Maker):
    play = morning_after_the_cart(make_client)
    preview = play.client.get(f"/api/saves/{play.save_id}/end-slot-preview").json()
    assert [line["spans"][0]["text"] for line in preview["wants"]] == ["The eels go unsalted today."]
    assert (preview["lets_go"], preview["next_slot"], preview["arrives"]["day"]) == (True, "night", 2), \
        "the afternoon passes on its own"
    night_two = play.send("end_slot").json()["state"]
    assert (night_two["day"], night_two["slot"]) == (2, "night")
    assert note(night_two) == ("The salt has come.", True, "You can salt them in the morning.", None), "night refuses Make"
    play.send("next")
    thursday = play.send("end_slot").json()["state"]
    assert (thursday["day"], thursday["slot"]) == (4, "morning")
    assert note(thursday)[2] == "You can salt the eels now.", "the note stays, and the eels can still be salted"
    later = play.client.get(f"/api/saves/{play.save_id}/end-slot-preview").json()
    assert later["wants"] == [], "walked past: no End sheet lists it again"


def test_with_the_hours_short_the_eels_say_why_in_the_code_make_gives(make_client: Maker):
    play = morning_after_the_cart(make_client)
    before = play.state().json()
    assert [(r["id"], r["refused"]) for r in before["recipes"]] == [("sleep_tea", None), ("salt_eel", None), ("chestnut_bottle", "not_in_stock")]
    assert (before["wants"][0]["make_hours"], before["wants"][0]["make_refused"], before["wants"][0]["under"]["id"]) == (2, None, "want_salt_now")
    assert play.send("wait", {"hours": before["hours_left"] - 1}).status_code == 200
    short = play.state().json()
    [want] = short["wants"]
    assert (want["make_hours"], want["make_refused"], want["under"]["id"], short["hours_left"]) == (2, "not_enough_hours", "want_salt_short", 1), \
        "the note keeps naming the eels, with the line for too little time"
    for recipe in short["recipes"]:
        refused = play.send("make", {"recipe": recipe["id"]})
        assert (refused.status_code, refused.json()["error"]) == (422, recipe["refused"]), recipe["id"]
    assert [r["id"] for r in short["recipes"]] == ["sleep_tea", "salt_eel", "chestnut_bottle"], "a make the hours refuse is still listed"


def test_a_make_the_stock_also_refuses_gives_the_hours_code_and_still_says_what_it_needs(make_client: Maker):
    play = night(make_client)
    for kind, payload in (("trade", {"visit": "wilf_eels"}), ("next", {}), ("end_slot", {})):
        assert play.send(kind, payload).status_code == 200
    tuesday = play.state().json()
    assert play.send("wait", {"hours": tuesday["hours_left"]}).status_code == 200
    spent = play.state().json()
    [eels] = [r for r in spent["recipes"] if r["id"] == "salt_eel"]
    assert (eels["refused"], [m["ingredient"]["id"] for m in eels["missing"]]) == ("not_enough_hours", ["salt"]), \
        "make checks the hours first, and the card still names the salt more hours would not bring"
    assert "salt" not in [item["id"] for item in spent["stock"]]
    assert spent["wants"][0]["under"] is None, "no salt: the note says nothing of the time"
    assert (spent["wants"][0]["make_refused"], play.send("make", {"recipe": "salt_eel"}).json()["error"]) == (None, "not_enough_hours"), \
        "make checks the hours before the stock, but more hours would not make it"
