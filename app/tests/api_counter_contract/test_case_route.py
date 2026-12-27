"""`GET /api/saves/{save_id}/cases/{case_id}`: the grimoire's table, and no truth in it."""

import pytest

from .play import CASE, SERVE, Maker, another_save, keys_anywhere, outcome_ids, start

TRUTH_WORDS = {"truth", "real", "true", "answer", "correct", "cause", "outcome", "outcomes"}


def table(make_client: Maker):
    return start(make_client).case(CASE).json()


def test_each_part_of_the_table_has_exactly_the_fields_the_grimoire_shows(make_client: Maker):
    got = table(make_client)
    assert {frozenset(f) for f in got["features"]} == {frozenset({"id", "name", "ring", "record"})}
    assert {frozenset(c) for c in got["conditions"]} == {frozenset({"id", "name", "ends", "has"})}
    assert {frozenset(r) for r in got["remedies"]} == {frozenset({"id", "name", "treats"})}


def test_the_table_carries_no_field_naming_what_is_true_of_the_customer(make_client: Maker):
    got = start(make_client).case(CASE).json()
    named = keys_anywhere(got) - {"gran_opinions", "bryony_yawning"}
    assert named == {"id", "features", "conditions", "remedies", "dilemma", "name", "ring", "record", "ends", "has", "treats"}
    assert not named & TRUTH_WORDS


def test_no_remedy_outcome_id_appears_anywhere_in_the_raw_body(make_client: Maker):
    ids = outcome_ids()
    assert ids >= {"bryony_sleep_tea", "gran_tonic", "gran_cordial"}, "the shipped visits name the outcomes asserted below"
    raw = start(make_client).case(CASE).text
    assert [i for i in ids if i in raw] == []
    assert not {"real_problem", "request", "neither"} & {part for part in raw.replace('"', " ").split()}


def test_the_table_is_the_same_whoever_asks_and_whatever_has_been_served(make_client: Maker):
    play = start(make_client)
    first = play.case(CASE).content
    assert start(make_client).case(CASE).content == first
    other = another_save(play)
    play.send("serve", SERVE)
    assert other.past_first().status_code == 200
    assert play.case(CASE).content == first == other.case(CASE).content


def test_the_pages_state_and_command_bodies_carry_no_outcome_id(make_client: Maker):
    play = start(make_client)
    sent = [play.past_first(), play.send("next"), play.send("trade", {"visit": "wilf_eels"}), play.send("wait", {"hours": 1})]
    assert [sent[i].status_code for i in (0, 1, 3)] == [200, 200, 200]
    for body in [play.state().text, *(r.text for r in sent), play.state().text]:
        assert [i for i in outcome_ids() if i in body] == []


@pytest.mark.parametrize("case_id", ["nobody", "wilf_eels", "BRYONY_GRAN_TIRED", "bryony_gran_tired_", "1", "gran_tired"])
def test_a_case_that_does_not_exist_is_404(make_client: Maker, case_id: str):
    answer = start(make_client).case(case_id)
    assert answer.status_code == 404
    assert set(answer.json()) == {"error"}
    assert outcome_ids().isdisjoint(answer.text)
