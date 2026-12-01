"""Day one's counter: Bryony's guided diagnosis, then Wilf's trade, then nothing."""
from gotobeds_app import engine

from .play import CASE, SERVE, Maker, start

BRYONY = {"id": "bryony", "name": "Bryony Teale", "portrait": "bryony"}
WILF = {"id": "wilf", "name": "Wilf Saberton", "portrait": "wilf"}


def test_a_new_save_opens_on_bryonys_guided_diagnosis(make_client: Maker):
    counter = start(make_client).state().json()["counter"]
    assert (counter["beat"], counter["kind"], counter["case"], counter["guided"], counter["trade"]) == (
        CASE, "diagnosis", CASE, True, None)
    assert counter["who"] == [BRYONY]


def test_her_lines_come_in_order_with_the_yawn_in_the_shops_voice(make_client: Maker):
    lines = start(make_client).state().json()["counter"]["lines"]
    assert [line["id"] for line in lines] == ["bryony_asks_for_gran", "bryony_yawns", "bryony_asks_again", "bryony_gran_sharp"]
    assert [line["speaker"]["kind"] for line in lines] == ["villager", "shop", "villager", "villager"]
    assert [line["mood"] for line in lines] == ["sheepish", "neutral", "sheepish", "neutral"]


def test_the_spans_of_a_line_rebuild_its_text_and_say_what_each_points_at(make_client: Maker):
    first, yawn, again, second = start(make_client).state().json()["counter"]["lines"]
    assert [("".join(span["text"] for span in line["spans"])) for line in (first, yawn, again)] == [
        "Something for Gran. She's getting...", "Bryony yawns behind her hand, halfway through the word.", "Sorry. She's getting tired."]
    pointing = {span["text"]: (span["points_at"], span["cue"]) for span in [*first["spans"], *yawn["spans"], *again["spans"]]}
    assert pointing["for Gran"] == ([{"kind": "condition", "id": "gran_tired"}, {"kind": "condition", "id": "gran_low"}], None)
    assert pointing["yawns behind her hand"] == ([{"kind": "feature", "id": "bryony_yawning"}], "yawn")
    assert pointing["getting tired"] == ([{"kind": "condition", "id": "gran_tired"}], None)
    assert pointing["Something "] == ([], None)
    assert [(span["text"], span["points_at"]) for span in second["spans"] if span["points_at"]] == [
        ("still got an opinion on everything", [{"kind": "feature", "id": "gran_opinions"}])]


def test_next_brings_wilfs_trade_with_what_he_offers_wants_and_costs(make_client: Maker):
    play = start(make_client)
    counter = play.send("next").json()["state"]["counter"]
    assert (counter["beat"], counter["kind"], counter["case"], counter["guided"]) == ("wilf_eels", "trade", None, None)
    assert counter["who"] == [WILF]
    assert [line["id"] for line in counter["lines"]] == ["wilf_eels_on_step", "wilf_eels_cold", "wilf_wants_salve"]
    assert {line["speaker"]["id"] for line in counter["lines"]} == {"wilf"}
    assert counter["lines"][0]["spans"] == [{"text": "Got you eels. Pail's on the step.", "points_at": [], "cue": None}]
    assert counter["trade"] == {"offers": [{"id": "cold_eel", "name": "Eel", "icon": "fish"}],
                                "wants": [{"id": "reed_salve", "name": "Salve for reed cuts"}],
                                "hours": engine.TRADE_HOURS, "takeable": True}


def test_serving_bryony_brings_wilf_and_trading_empties_the_counter(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SERVE).json()["state"]["counter"]["beat"] == "wilf_eels"
    traded = play.send("trade", {"visit": "wilf_eels"}).json()["state"]
    assert traded["counter"] is None
    assert play.state().json()["counter"] is None


def test_the_counter_in_a_command_result_is_the_one_the_state_route_gives(make_client: Maker):
    play = start(make_client)
    for kind, payload in [("next", {}), ("trade", {"visit": "wilf_eels"})]:
        assert play.send(kind, payload).json()["state"] == play.state().json()


def test_ending_the_slot_lets_both_beats_go_and_the_afternoon_counter_is_empty(make_client: Maker):
    play = start(make_client)
    play.send("end_slot")
    state = play.state().json()
    assert (state["slot"], state["counter"]) == ("afternoon", None)
