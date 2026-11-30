"""`GET /api/cases/{case_id}`: the grimoire's table, and no truth in it."""
import json

import pytest

from .play import CASE, VISIT_REAL, Maker, another_save, keys_anywhere, outcome_ids, start

READINGS = {"yes", "no", "either"}
TRUTH_WORDS = {"truth", "real", "true", "answer", "correct", "cause", "outcome", "outcomes"}


def table(make_client: Maker):
    return start(make_client).client.get(f"/api/cases/{CASE}").json()


def test_the_table_has_the_features_conditions_and_remedies_of_the_case(make_client: Maker):
    got = table(make_client)
    assert set(got) == {"id", "features", "conditions", "remedies"} and got["id"] == CASE
    assert got["features"] == [{"id": "gran_opinions", "name": "Gran still has opinions"},
                               {"id": "bryony_yawning", "name": "Bryony is yawning"}]
    assert [c["id"] for c in got["conditions"]] == ["gran_tired", "gran_low", "bryony_sleepless"]
    assert [(r["id"], r["name"], r["treats"]) for r in got["remedies"]] == [
        ("tonic", "Tonic", ["gran_tired"]), ("cordial", "Cordial", ["gran_low"]), ("sleep_tea", "Sleep tea", ["bryony_sleepless"])]


def test_a_condition_reads_as_a_name_an_ending_and_what_it_shows_of_each_feature(make_client: Maker):
    by_id = {c["id"]: c for c in table(make_client)["conditions"]}
    assert set(by_id["gran_tired"]) == {"id", "name", "ends", "has"}
    assert by_id["gran_tired"]["name"] == "Gran's worn out"
    assert [c["ends"] for c in by_id.values()] == ["Tonic, a spoon at breakfast. She will want two.",
                                                   "Cordial, and someone to argue with.",
                                                   "Sleep tea. Ask what keeps her up."]
    assert by_id["gran_tired"]["has"] == {"gran_opinions": "either", "bryony_yawning": "no"}
    assert by_id["gran_low"]["has"] == {"gran_opinions": "no", "bryony_yawning": "either"}
    assert by_id["bryony_sleepless"]["has"] == {"gran_opinions": "either", "bryony_yawning": "yes"}
    assert all(set(c["has"]) == {"gran_opinions", "bryony_yawning"} and set(c["has"].values()) <= READINGS
               for c in by_id.values())


def test_each_part_of_the_table_has_exactly_the_fields_the_grimoire_shows(make_client: Maker):
    got = table(make_client)
    assert {frozenset(f) for f in got["features"]} == {frozenset({"id", "name"})}
    assert {frozenset(c) for c in got["conditions"]} == {frozenset({"id", "name", "ends", "has"})}
    assert {frozenset(r) for r in got["remedies"]} == {frozenset({"id", "name", "treats"})}


def test_the_table_carries_no_field_naming_what_is_true_of_the_customer(make_client: Maker):
    got = start(make_client).client.get(f"/api/cases/{CASE}").json()
    named = keys_anywhere(got) - {"gran_opinions", "bryony_yawning"}
    assert named == {"id", "features", "conditions", "remedies", "name", "ends", "has", "treats"}
    assert not named & TRUTH_WORDS


def test_no_remedy_outcome_id_appears_anywhere_in_the_raw_body(make_client: Maker):
    ids = outcome_ids()
    assert ids >= {"bryony_sleep_tea", "gran_tonic", "gran_cordial"}, "the shipped visits name the outcomes asserted below"
    raw = start(make_client).client.get(f"/api/cases/{CASE}").text
    assert [i for i in ids if i in raw] == []
    assert not {"real_problem", "request", "neither"} & {part for part in raw.replace('"', " ").split()}


def test_the_table_is_the_same_whoever_asks_and_whatever_has_been_served(make_client: Maker):
    play = start(make_client)
    path = f"/api/cases/{CASE}"
    first = play.client.get(path).content
    assert start(make_client).client.get(path).content == first
    other = another_save(play)
    play.send("serve", VISIT_REAL)
    other.send("next")
    assert play.client.get(path).content == first == other.client.get(path).content


def test_the_pages_state_and_command_bodies_carry_no_outcome_id(make_client: Maker):
    play = start(make_client)
    bodies = [play.state().text, play.send("next").text, play.state().text, play.send("trade", {"visit": "wilf_eels"}).text,
              play.send("wait", {"hours": 1}).text, play.state().text]
    for body in bodies:
        assert [i for i in outcome_ids() if i in body] == []


@pytest.mark.parametrize("case_id", ["nobody", "wilf_eels", "BRYONY_GRAN_TIRED", "bryony_gran_tired_", "1", "gran_tired"])
def test_a_case_that_does_not_exist_is_404(make_client: Maker, case_id: str):
    answer = start(make_client).client.get(f"/api/cases/{case_id}")
    assert answer.status_code == 404
    assert set(answer.json()) == {"error"}
    assert outcome_ids().isdisjoint(answer.text)


def test_the_case_route_takes_no_other_verb_and_no_bare_path(make_client: Maker):
    client = start(make_client).client
    assert client.get("/api/cases/").status_code == 404
    assert client.post(f"/api/cases/{CASE}", headers={"Origin": "https://testserver"}).status_code in (404, 405)
    assert json.loads(client.get(f"/api/cases/{CASE}").text)["id"] == CASE
