"""Forgetting (`back_room/forgetting.py`), end to end through the real forgetting rules: a visit owed a forgetting is
burnt at night, a memory of the shopkeeper's spent for each herb burnt, by the rule the preview names, and recorded
once as a working. The cases are the prototype's guided First and its seven-herb bundle
(`tests/minigames/forget/sample.py`), played as the content package's `HearthForgetting`."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_grimoire
from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, Burn, Hung, Refused, Serve, State, World, apply, content_from_data, forget_work, from_wire, list_names,
    memories_at_stake, memories_spent, new_game, to_wire, trust,
)
from tests.back_room_contract.build import Case
from tests.minigames.forget.sample import bundle, first
from tests.visits_contract.build import calendar, refusal, to_slot

GUIDED = ("door", None, "door_son")
KEEPS_THE_ICE = ("door", "skate", "door_son")
LOSES_THE_ICE = ("door", "son", "door_dyke")
MADE = (("broth", 1), ("linctus", 4), ("salve", 2), ("tea", 2))
LAST = ("tea", "linctus", "salve", "broth")
"""Most made first, ties to the latest: linctus (4), salve (2, made after the tea), tea (2), broth (1)."""


def _content() -> dict[str, Any]:
    on = {"o_renew": {"meets": "request", "line": "l", "forgets": "first"},
          "o_real": {"meets": "real_problem", "line": "l", "forgets": "bundle"},
          "o_odd": {"meets": "neither", "line": "l"}}
    visit = {"id": "v_pat", "villager": "pat", "kind": "diagnosis", "source": "draft", "case": "case", "due_in_days": 2,
             "request": ["l"], "on_outcome": on}
    return {
        "villagers": [{"id": "pat", "name": "Pat", "role": "patron", "source": "draft"}],
        "ingredients": [{"id": "leaf", "name": "Leaf", "on_hand": 9, "from": [{"kind": "herb_bed"}], "source": "draft"}],
        "remedies": [{"id": "tea", "name": "Tea", "on_hand": 0, "source": "draft"}],
        "recipes": [{"id": "tea", "inputs": {"leaf": 1}, "hours": [1], "makes": "tea",
                     "known_from": {"day": 1, "slot": "morning"}, "source": "draft"}],
        "scenes": [], "visits": [visit],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "text": "l", "source": "draft"}],
        "days": {"played": [{"day": 1, "morning": ["v_pat"], "afternoon": [], "night": [], "source": "draft"}],
                 "unplaced": []},
        "rings": [],
        "grimoire": {"tags": [], "entries": [
            {"id": "list_pat", "about": {"list": "pat"}, "hand": "mine", "kind": "fact", "text": "Pat",
             "learned": {"beat": "v_pat", "is": ["o_odd"]}, "source": "draft"}]},
    }


def world() -> World:
    return World(calendar(), content_from_data(_content()), {"case": Case()},
                 forgettings={"first": HearthForgetting(first()), "bundle": HearthForgetting(bundle())})


def owed(w: World, remedy: str = "renew", made: tuple[tuple[str, int], ...] = MADE) -> State:
    """The night after serving `remedy`, reached with every memory in `MADE` (a night with nothing to do would pass on
    its own), then holding the recipes `made`."""
    served = apply(new_game(1, w), Serve("v_pat", "c1", remedy), w)
    night = to_slot(replace(served, made=MADE, last_made=LAST), w, 1, "night")
    return replace(night, made=made, last_made=tuple(r for r in LAST if r in dict(made)))


def test_a_serve_whose_reply_forgets_leaves_the_visit_owed_that_forgetting() -> None:
    w = world()
    [entry] = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w).ledger
    assert (entry.forgets, entry.outcome, entry.works, entry.releases, entry.owes) == ("first", "o_renew", None, None, None)


def test_the_listing_names_the_fewest_and_the_labels_in_the_order_spent() -> None:
    w = world()
    [work] = forget_work(owed(w, "real"), w)
    assert (work.visit, work.forgetting, work.due, work.hours, work.fewest, work.refused) == (
        "v_pat", "bundle", 3, NIGHT_WORK_HOURS, 3, None)
    assert work.blanks == ("linctus", "salve", "tea", "broth")
    [before] = forget_work(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w)
    assert before.refused == "not_night"


def test_the_listing_greys_a_forgetting_the_shopkeeper_has_too_few_memories_for() -> None:
    w = world()
    [work] = forget_work(owed(w, "real", made=(("tea", 1), ("salve", 1))), w)
    assert work.refused == "too_few_memories" and work.blanks == ("salve", "tea")
    assert refusal(owed(w, "real", made=(("tea", 1),)), Burn("v_pat", *LOSES_THE_ICE), w) == "too_few_memories"


def test_burning_spends_a_memory_per_herb_by_the_rule_the_preview_names() -> None:
    w = world()
    night = owed(w, "real")
    [work] = forget_work(night, w)
    after = apply(night, Burn("v_pat", *KEEPS_THE_ICE), w)
    assert after.forgotten == work.blanks[:4] and memories_spent(after) == 4
    assert dict(after.made) == {} and after.last_made == ()
    assert after.hours_left == night.hours_left - NIGHT_WORK_HOURS
    assert after.ledger == () and after.results[-1] == ("v_pat", "kept_the_ice")
    assert trust(after, "pat") > trust(night, "pat")


def test_one_forgetting_is_one_working_however_many_memories_it_burns() -> None:
    w = world()
    night = owed(w, "real")
    after = apply(night, Burn("v_pat", *LOSES_THE_ICE), w)
    assert after.forgotten == ("linctus", "salve", "tea")
    assert after.workings == (*night.workings, (night.day, "forgetting"))


def test_the_guided_first_pays_one_memory() -> None:
    w = world()
    after = apply(owed(w), Burn("v_pat", *GUIDED), w)
    assert after.forgotten == ("linctus",) and after.results[-1] == ("v_pat", "door_forgotten")


def test_a_plan_burning_more_than_the_memories_made_is_refused_and_costs_nothing() -> None:
    w = world()
    three = owed(w, "real", made=MADE[1:])
    assert memories_at_stake(three, 9) == ("linctus", "salve", "tea")
    assert refusal(three, Burn("v_pat", *KEEPS_THE_ICE), w) == "too_few_memories"
    assert apply(three, Burn("v_pat", *LOSES_THE_ICE), w).forgotten == ("linctus", "salve", "tea")


@pytest.mark.parametrize(("plan", "code"), [
    (("door", None, None), "unforgotten"),
    (("wed", None, None), "unforgotten"),
    (("jory", None, None), "unknown_herb"),
    (("door", "wed", None), "never_burns"),
    (("door", None, "nowhere"), "unknown_tie"),
])
def test_a_plan_that_does_not_forget_is_refused_and_nothing_is_paid(plan: tuple[str, str | None, str | None], code: str) -> None:
    w = world()
    assert refusal(owed(w), Burn("v_pat", *plan), w) == code


def test_burning_needs_an_owed_forgetting_and_the_night() -> None:
    w = world()
    assert refusal(owed(w), Burn("v_reg", *GUIDED), w) == "no_forgetting"
    day = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)
    assert refusal(day, Burn("v_pat", *GUIDED), w) == "not_night"


def test_a_forgetting_whose_reply_lets_go_ends_the_keeping_its_asker_alone_holds() -> None:
    data = _content()
    data["rings"] = [{"id": "r", "name": "R", "subject": "R", "strip": "R", "villager": "pat", "kept": None, "calling_back": True, "holders": ["pat"], "source": "draft"}]
    data["visits"][0]["on_outcome"]["o_renew"]["lets_go"] = "r"
    w = World(calendar(), content_from_data(data), {"case": Case()},
              forgettings={"first": HearthForgetting(first()), "bundle": HearthForgetting(bundle())})
    night = replace(owed(w), wall=(Hung("r", None, ("pat",)),))
    after = apply(night, Burn("v_pat", *GUIDED), w)
    assert after.wall == () and after.released == (("r", "let_go"),)
    assert after.results[-1] == ("v_pat", "door_forgotten")


def test_a_forgetting_writes_no_name_on_ebbas_list() -> None:
    w = world()
    after = apply(owed(w, "real"), Burn("v_pat", *LOSES_THE_ICE), w)
    assert list_names(after, w) == ()


def test_the_content_checks_refuse_a_list_name_written_by_a_forgetting() -> None:
    data = _content()
    data["grimoire"]["entries"][0]["learned"] = {"beat": "v_pat", "is": ["o_odd", "door_forgotten", "lost_the_ice"]}
    cases = {"first": first(), "bundle": bundle()}
    assert [(p.where, p.reason) for p in check_grimoire(content_from_data(data), {}, {}, forgettings=cases)] == [
        ("grimoire.entries[0].learned.is[1]", "forgetting_lets_go"), ("grimoire.entries[0].learned.is[2]", "forgetting_lets_go")]
    assert check_grimoire(content_from_data(_content()), {}, {}, forgettings=cases) == ()


def test_the_burn_command_round_trips_on_the_wire() -> None:
    command = Burn("v_pat", "door", None, "door_son")
    assert to_wire(command) == ("burn", {"visit": "v_pat", "light": "door", "wet": None, "cut": "door_son"})
    assert from_wire(*to_wire(command)) == command
    with pytest.raises(Refused, match="bad_payload"):
        from_wire("burn", {"visit": "v_pat", "light": "door", "wet": 3, "cut": None})
    with pytest.raises(Refused, match="bad_payload"):
        from_wire("burn", {"visit": "v_pat", "light": "door"})
