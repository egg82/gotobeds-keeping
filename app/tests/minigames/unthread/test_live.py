"""Charms in play: on a ring released a visit at a time, only the charms of the subjects this releasing frees are live.
Another visit's charms are inert (they stay on the cord and keep their neighbours apart, but can't come off and do
nothing), and a subject an earlier releasing freed takes its charms off the cord with it."""
from dataclasses import replace

import pytest

from gotobeds_app.content.ring_tables import unthread_table_of
from gotobeds_app.minigames.ring.unthread import (CaseFormatError, Plan, Refused, case_from_data, check_case, plans,
                                                  reading, start, take, winners)
from tests.minigames.unthread.sample import two_visits_data


def test_only_the_freed_subjects_charms_are_live() -> None:
    case = case_from_data(two_visits_data())
    assert case.live == ("a_name", "a_hold", "a_free", "brass")
    assert {c: case.standing(c) for c in ("b_name", "b_hold", "b_free")} == dict.fromkeys(("b_name", "b_hold", "b_free"), "inert")
    with pytest.raises(Refused) as e:
        take(case, start(case), "b_hold")
    assert e.value.reason == "charm_inert"


def test_an_inert_charm_keeps_its_neighbours_apart_and_its_subject_stays_held() -> None:
    case = case_from_data(two_visits_data())
    r = reading(case, start(case))
    assert r.subjects["a"].state == "held" and r.subjects["b"].state == "held" and r.fates == {}
    assert all(a.by != 5 for a in r.acts)  # b's free is inert, and keeps the brass from b's name
    off = reading(case, Plan(("a_hold",)))
    assert (off.fates, off.status) == ({"a": "freed"}, "released")


def test_the_solver_plays_only_live_charms() -> None:
    case = case_from_data(two_visits_data())
    assert sorted(plans(case)) == [("a_free",), ("a_hold",), ("a_name",), ("brass",)]
    assert winners(case) == (("a_hold",),)
    assert check_case(case).ok


def test_without_of_every_charm_belongs_to_the_whole_ring() -> None:
    data = two_visits_data()
    for row in data["charms"]:
        row.pop("of", None)
    case = case_from_data(data)
    assert case.live == tuple(c.id for c in case.charms)
    assert reading(case, start(case)).fates == {"b": "freed"}  # a's free sits beside b's name and frees it at once


def test_a_settled_subject_takes_its_charms_off_the_cord() -> None:
    case = replace(case_from_data(two_visits_data(frees=["a", "b"], settled=["a"])), gone=("b_free",))
    assert [c for c, s in case.standings.items() if s == "gone"] == ["a_name", "a_hold", "a_free", "b_free"]
    assert reading(case, start(case)).left == (3, 4, 6)
    with pytest.raises(Refused) as e:
        take(case, start(case), "a_hold")
    assert e.value.reason == "charm_gone"
    table = unthread_table_of(case)
    assert (table.gone, table.inert) == (("a_name", "a_hold", "a_free", "b_free"), ())
    assert [c.id for c in table.charms] == ["a_name", "a_hold", "a_free", "b_name", "b_hold", "b_free", "brass"]


def test_an_unknown_of_is_refused_where_it_is() -> None:
    data = two_visits_data()
    data["charms"][1]["of"] = "nobody"
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    assert (e.value.where, e.value.reason) == ("charms[1].of", "unknown_id")
