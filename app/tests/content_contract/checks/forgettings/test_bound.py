"""`forgettings/bound.py`: each burning's herb-bed plants are checked at load to be sourceable with one sourcing a day by
the time it is burnt, a forgetting through its due day and a smoke on the day it is asked. A reply short of them is refused
unless held in `bound_held.json`; a held line must come off the moment its reply is sourced, and a guided First is never
held. A bundle its asker brings (`herbs_from`) binds nothing of the shop's, so it is never short."""
from dataclasses import replace
from typing import Any

from gotobeds_app.content import load_content
from gotobeds_app.content.forgettings import bound, check_bound
from gotobeds_app.content.load import Library
from gotobeds_app.engine import World, lots_on

LIB = load_content()
IVY = ("ivy_smoke", "ivy_sickroom_bound")
IVY_WHERE = next(f"visits[{i}].on_outcome.{IVY[1]}.daylight" for i, v in enumerate(LIB.content.visits) if v.id == IVY[0])
NONE_HELD: dict[str, Any] = {"held": []}


def check(lib: Library = LIB, data: dict[str, Any] | None = None) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_bound(lib.content, lib.calendar, lib.forgettings, data)]


def _binding(case_id: str, plant: str | None = None) -> Library:
    """`LIB` with `case_id`'s herbs from the shop, every one binding `plant` when given."""
    case = LIB.forgettings[case_id]
    herbs = case.herbs if plant is None else tuple(replace(h, ingredient=plant) for h in case.herbs)
    return replace(LIB, forgettings={**LIB.forgettings, case_id: replace(case, herbs=herbs, herbs_from="shop")})


def test_the_shipped_burnings_are_sourced_but_for_the_held_ones() -> None:
    scanned = [r for v in LIB.content.visits for r in v.on_outcome.values()
               if r.forgets or (r.daylight is not None and r.daylight.kind == "smoke")]
    assert len(scanned) >= 9, "the check scans the shipped forgettings and smokes"
    assert check() == []


def test_every_held_line_names_a_shipped_reply_and_its_finding() -> None:
    visits = LIB.content.visit_by_id
    assert all(h["outcome"] in visits[h["visit"]].on_outcome and h["finding"] for h in bound.shipped_held()["held"])


def test_ivy_brings_her_sickroom_bundle_and_from_the_shop_it_would_be_short_on_its_day() -> None:
    ivy = LIB.forgettings["ivy_sickroom"]
    assert ivy.herbs_from == "asker" and check(LIB, NONE_HELD) == []
    salted = replace(ivy, herbs=tuple(replace(h, ingredient="salt") for h in ivy.herbs))
    assert check(replace(LIB, forgettings={**LIB.forgettings, "ivy_sickroom": salted}), NONE_HELD) == []
    shop = replace(LIB, forgettings={**LIB.forgettings, "ivy_sickroom": replace(salted, herbs_from="shop")})
    assert check(shop, NONE_HELD) == [(IVY_WHERE, "not_sourced_in_time", ("salt",))], "no carter on her day"


def test_a_smoke_binding_one_plant_on_its_day_and_a_forgetting_with_days_to_source_are_sourced() -> None:
    shop = _binding("wilf_sickroom")
    assert shop.forgettings["wilf_sickroom"].binds == ("sage",) and check(shop, NONE_HELD) == []
    assert len(_binding("lettice_brother", "bog_myrtle").forgettings["lettice_brother"].binds) > 1
    assert check(_binding("lettice_brother", "bog_myrtle"), NONE_HELD) == [], "a bog myrtle a day for the week she gives"


def test_the_floor_reads_from_acceptance_plants_in_hand_keep_it_and_none_with_no_route_is_refused() -> None:
    """The floor at acceptance (#1149), on Wilf's smoke, asked and burnt on one day: the week's bed is in hand from that
    day, tended or not, so binding three sage passes; camphor comes only by a cart lot that day lacks, so binding it is
    refused, as before."""
    wilf = next(f"visits[{i}].on_outcome.wilf_sickroom_bound.daylight" for i, v in enumerate(LIB.content.visits) if v.id == "wilf_smoke")
    day = next(d.day for d in LIB.content.days.played for beats in d.beats.values() if "wilf_smoke" in beats)
    assert "cart_camphor" not in {s.id for s in lots_on(World(LIB.calendar, LIB.content), day)}
    assert _binding("wilf_sickroom", "sage").forgettings["wilf_sickroom"].binds == ("sage",) * 3
    assert check(_binding("wilf_sickroom", "sage"), NONE_HELD) == []
    assert check(_binding("wilf_sickroom", "camphor"), NONE_HELD) == [(wilf, "not_sourced_in_time", ("camphor",))]


def test_a_held_reply_now_sourced_fails_until_its_line_goes() -> None:
    lettice = {"held": [{"visit": "lettice_forget", "outcome": "lettice_forget_owed", "finding": "planted"}]}
    where = next(f"visits[{i}].on_outcome.lettice_forget_owed.forgets" for i, v in enumerate(LIB.content.visits) if v.id == "lettice_forget")
    assert check(LIB, lettice) == [(where, "guided_held", ("lettice_brother",))]
    wilf = {"held": [{"visit": "wilf_forget", "outcome": "wilf_forget_owed", "finding": "planted"}]}
    at = next(f"visits[{i}].on_outcome.wilf_forget_owed.forgets" for i, v in enumerate(LIB.content.visits) if v.id == "wilf_forget")
    assert check(LIB, wilf) == [(at, "held_sourced", ("wilf_agnes",))]


def test_a_bundle_binding_more_of_a_plant_than_the_shelf_holds_is_never_sourced() -> None:
    tom = next(f"visits[{i}].on_outcome.{k}.forgets" for i, v in enumerate(LIB.content.visits)
               for k, r in v.on_outcome.items() if r.forgets == "tom_bryony")
    five = _binding("tom_bryony", "bog_myrtle")
    assert five.forgettings["tom_bryony"].binds.count("bog_myrtle") == 5 > 3
    assert check(LIB, NONE_HELD) == [], "control: the shipped three bog myrtle are sourced in Tom's window"
    assert check(five, NONE_HELD) == [(tom, "not_sourced_in_time", ("bog_myrtle",))]
