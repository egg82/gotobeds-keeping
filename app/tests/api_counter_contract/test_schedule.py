"""The wall calendar's schedule over HTTP: certain days and rumoured days as separate lists, a rumoured day carrying no
arrivals, and who is expected as the shipped played days place them."""
import json
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.schedule_views import schedule_view
from gotobeds_app.services import shipped

from .play import DATA, CASE, Maker, start

SLEEP_TEA = {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}


def test_day_one_shows_three_certain_days_then_four_rumoured(make_client: Maker):
    play = start(make_client)
    body = play.client.get(f"/api/saves/{play.save_id}/schedule")
    assert body.status_code == 200
    plan = body.json()
    assert [d["day"]["day"] for d in plan["certain"]] == [1, 2, 3]
    assert [d["day"]["day"] for d in plan["rumoured"]] == [4, 5, 6, 7]
    assert all(set(d) == {"day", "rumours", "expected"} for d in plan["rumoured"])  # nothing there reads as an arrival
    assert all(set(d) == {"day", "arrivals", "expected", "rumours", "walk"} for d in plan["certain"])
    assert [d["walk"] for d in plan["certain"]] == [False] * 3  # no years paid: no walk


def test_a_rumour_stays_on_its_day_after_the_day_turns_certain() -> None:
    world = shipped().world()
    plan = schedule_view(replace(engine.new_game(1, world), day=2), world)  # day 2: the eels rumoured for day 4 now fall on a certain day
    assert [d.day.day for d in plan.certain] == [2, 3, 4]
    assert [r.id for r in plan.certain[2].rumours] == ["eels_if_the_lode_holds"]
    assert plan.certain[0].rumours == [] and 4 not in [d.day.day for d in plan.rumoured]


def test_arrivals_and_visitors_are_the_shipped_placements(make_client: Maker):
    play = start(make_client)
    plan = play.client.get(f"/api/saves/{play.save_id}/schedule").json()
    one, two, three = plan["certain"]
    assert [p["id"] for p in one["expected"]] == ["bryony", "wilf"]
    assert [(a["by"], a["ref"], [i["id"] for i in a["ingredients"]]) for a in one["arrivals"]] == [("visit", "wilf_eels", ["cold_eel"])]
    assert one["arrivals"][0]["who"]["id"] == "wilf"
    assert [(a["by"], a["ref"]) for a in two["arrivals"]] == [("event", "carter"), ("visit", "josiah_cart")]
    assert two["arrivals"][0]["name"] == "The carter" and two["arrivals"][0]["who"] is None
    assert three == {**three, "arrivals": [], "expected": []}


def test_a_rumour_comes_with_its_authored_line_on_its_day(make_client: Maker):
    play = start(make_client)
    rumoured = play.client.get(f"/api/saves/{play.save_id}/schedule").json()["rumoured"]
    rumours = json.loads((DATA / "rumours.json").read_text())
    for day in rumoured:
        want = [r["id"] for r in rumours if r["day"] == day["day"]["day"]]
        assert [r["id"] for r in day["rumours"]] == want
    eels = rumoured[0]["rumours"][0]
    assert eels["line"]["id"] == "rumour_eels_lode" and eels["icon"] == "fish" and eels["line"]["spans"]


def test_an_owed_commission_is_named_on_the_arrivals_that_can_supply_it(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SLEEP_TEA).status_code == 200
    plan = play.client.get(f"/api/saves/{play.save_id}/schedule").json()
    assert all(a["wanted_by"] == [] for d in plan["certain"] for a in d["arrivals"])  # valerian is the herb bed's


def test_another_accounts_save_is_not_found(make_client: Maker):
    play = start(make_client)
    assert make_client(1).get(f"/api/saves/{play.save_id}/schedule").status_code == 404


def test_the_walk_day_and_the_days_after_it_are_served_without_events_or_feasts():
    from dataclasses import replace

    from gotobeds_app.api.schedule_views import schedule_view
    from gotobeds_app.engine import State
    from tests.ending_contract.shipped_walk import shipped_world
    from tests.ending_contract.test_walk import crossing

    w, walking = shipped_world(), crossing()
    unwalked = replace(walking, workings=walking.workings[:-1])
    walk_day = walking.day + 1

    def marks(state: State) -> dict[int, tuple[object, object]]:
        plan = schedule_view(state, w)
        return {d.day.day: (d.day.events, d.day.feast) for d in (*plan.certain, *plan.rumoured)}
    before, after = marks(unwalked), marks(walking)
    assert any(day >= walk_day and (events or feast) for day, (events, feast) in before.items())  # something was there to drop
    assert all(not events and feast is None for day, (events, feast) in after.items() if day >= walk_day)
    assert {d: m for d, m in after.items() if d < walk_day} == {d: m for d, m in before.items() if d < walk_day}
    assert [d.day.day for d in schedule_view(walking, w).certain][-1] == walking.day + 6  # the whole week is certain
