"""The afternoon's sourcing over HTTP, against the shipped day one: the state lists it, `source` moves the stock it
showed, and a refused one answers 422 with the engine's code."""
from tests.api.test_make_http import Maker, Save


def test_day_ones_afternoon_lists_the_herb_bed_and_tending_it_brings_its_plants(make_client: Maker):
    save = Save(make_client)
    save.promise_first()
    afternoon = save.send("end_slot").json()["state"]
    assert afternoon["slot"] == "afternoon"
    bed = next(s for s in afternoon["sourcing"] if s["id"] == "herb_bed")
    assert (bed["hours"], bed["takeable"], bed["comes_with"], bed["wants"]) == (2, True, None, [])
    shown = {h["id"]: h["held_after"] for h in bed["holdings"]}
    sent = save.send("source", {"sourcing": "herb_bed"})
    assert sent.status_code == 200
    after = sent.json()["state"]
    assert after["hours_left"] == afternoon["hours_left"] - 2
    assert {s["id"]: s["count"] for s in after["stock"] if s["id"] in shown} == shown


def test_the_cart_is_not_offered_on_a_monday(make_client: Maker):
    save = Save(make_client)
    save.promise_first()
    save.send("end_slot")
    refused = save.send("source", {"sourcing": "carter_order"})
    assert refused.status_code == 422 and refused.json()["error"] == "not_today"
