"""Every id the page needs to act on resolves against the case table, and the engine accepts what the table offers."""
from .play import CASE, Maker, another_save, start


def test_every_piece_a_span_points_at_is_a_condition_or_feature_of_the_counters_case(make_client: Maker):
    play = start(make_client)
    counter = play.state().json()["counter"]
    case = play.case(counter["case"]).json()
    known = {"condition": {c["id"] for c in case["conditions"]}, "feature": {f["id"] for f in case["features"]}}
    seen = [piece for line in counter["lines"] for span in line["spans"] for piece in span["points_at"]]
    assert seen, "the counter points at something, or this checks nothing"
    assert {piece["kind"] for piece in seen} == {"condition", "feature"}
    assert [piece for piece in seen if piece["id"] not in known[piece["kind"]]] == []


def test_the_conditions_each_remedy_treats_and_each_condition_shows_resolve_in_the_table(make_client: Maker):
    case = start(make_client).case(CASE).json()
    features = {f["id"] for f in case["features"]}
    conditions = {c["id"] for c in case["conditions"]}
    assert all(set(c["has"]) == features for c in case["conditions"])
    assert [r["id"] for r in case["remedies"] if not r["treats"] or not set(r["treats"]) <= conditions] == []
    assert conditions == {c for r in case["remedies"] for c in r["treats"]}, "every condition has a remedy"


def test_the_case_the_counter_names_is_in_the_case_route(make_client: Maker):
    play = start(make_client)
    case = play.state().json()["counter"]["case"]
    assert play.case(case).json()["id"] == case


def test_a_ledger_entrys_visit_is_a_case_the_page_can_open(make_client: Maker):
    play = start(make_client)
    entry = play.send("serve", {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}).json()["state"]["ledger"][0]
    assert play.case(entry["visit"]).status_code == 200
    assert entry["villager"]["id"] == "bryony"


def test_the_speaker_and_cast_of_every_line_are_people_the_counter_names(make_client: Maker):
    play = start(make_client)
    seen = 0
    for kind in ("serve", "end_slot", "end_slot", "trade"):
        counter = play.state().json()["counter"]
        if counter is not None:
            cast = {person["id"]: person["name"] for person in counter["who"]}
            villagers = [line["speaker"] for line in counter["lines"] if line["speaker"]["kind"] == "villager"]
            assert all(cast[speaker["id"]] == speaker["name"] for speaker in villagers)
            seen += len(villagers)
        sent = play.send("serve", {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}) if kind == "serve" else play.send(kind, {"visit": "wilf_eels"} if kind == "trade" else {})
        assert sent.status_code == 200, kind
    assert seen >= 5  # Bryony's two lines and Wilf's three


def test_no_pairing_the_table_does_not_list_is_accepted_and_each_listed_pairing_is(make_client: Maker):
    play = start(make_client)
    case = play.case(CASE).json()
    for condition in case["conditions"]:
        for remedy in case["remedies"]:
            if condition["id"] not in remedy["treats"]:
                refused = play.send("serve", {"visit": CASE, "condition": condition["id"], "remedy": remedy["id"]})
                assert (refused.status_code, refused.json()) == (422, {"error": "fizzled"})
    assert play.log == 0
    for remedy in case["remedies"]:
        for condition_id in remedy["treats"]:
            trial = another_save(play)
            accepted = trial.send("serve", {"visit": CASE, "condition": condition_id, "remedy": remedy["id"]})
            assert accepted.status_code == 200 and trial.log == 1
