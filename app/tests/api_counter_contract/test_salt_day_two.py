"""Day two's salt (#397): Josiah's cart brings it in the morning, and the eels can be salted then. The want holds the
morning while its recipe can be made; its note follows the salt; ending the morning with it open walks past it for good,
so it never holds a slot again, and its note stays on the wall."""
from typing import Any

from .play import Maker, Play
from .test_counter_day_one import night


def morning_after_the_cart(make_client: Maker) -> Play:
    """Day two's morning with Wilf's eel in, the want up, Josiah's salt just traded for, and the customers after him let
    go."""
    play = night(make_client)
    for kind, payload in (("trade", {"visit": "wilf_eels"}), ("next", {}), ("end_slot", {}), ("trade", {"visit": "josiah_cart"})):
        assert play.send(kind, payload).status_code == 200
    play.let_customers_go()  # the morning's two ordinary customers, after the cart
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
    assert "salt_eel" not in [r["id"] for r in tuesday["recipes"]], "no salt yet: nothing to salt the eels with"


def test_after_the_cart_the_mortar_is_lit_with_the_eels_and_the_morning_is_held(make_client: Maker):
    state = morning_after_the_cart(make_client).state().json()
    assert note(state) == ("The salt has come.", True, "You can salt the eels now.", None), "it never names the carter again"
    assert "salt_eel" in [r["id"] for r in state["recipes"]]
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
