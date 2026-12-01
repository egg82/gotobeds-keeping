"""Kit's ring over HTTP: tight until Michaelmas with no renewal offered, slack from it with its last day and a renewal
priced on the wall, renewed at night by the `renew` command, and listed as giving way by a wait that would pass its
last day."""
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.content import load_content
from tests.api.seeded import seed
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_kit_renewal"
WORLD = load_content().world()
MICHAELMAS = WORLD.calendar.next_start(1, "michaelmas") or 0
LAST_PLAYED = max(d.day for d in WORLD.content.days.played if d.day < MICHAELMAS)
"""The last played day before Michaelmas: a wait never passes one."""


def kit(wall: list[dict[str, Any]]) -> dict[str, Any]:
    [ring] = [r for r in wall if r["ring"] == "kit"]
    return ring


def end_slots_until(save: Save, done: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
    """End slots until `done` holds of the state the last command returned (read once to start)."""
    state = save.state()
    while not done(state):
        sent = save.send("end_slot")
        assert sent.status_code == 200
        state = sent.json()["state"]
    return state


def at_michaelmas(make_client: Maker) -> Save:
    """Wat told his boy's keeping isn't due, the story's played days let go and Mother Sedge's rings let give way, then
    a wait to Michaelmas."""
    save = Save(make_client)
    seed(save, lambda s: None if engine.counter(s, WORLD) == VISIT else engine.EndSlot())
    assert save.send("serve", {"visit": VISIT, "condition": "keeping_holds", "remedy": "not_due"}).status_code == 200
    [ring] = save.state()["wall"]
    assert (ring["is_due"], ring["renewal"]) == (False, None)
    seed(save, lambda s: None if s.day > LAST_PLAYED else engine.EndSlot())  # past the last played day before Michaelmas
    assert save.send("wait_for", {"target": "michaelmas"}).status_code == 200
    return save


def test_a_slack_ring_shows_its_last_day_and_a_renewal_workable_only_at_night(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    ring = kit(save.state()["wall"])
    assert ring["is_due"] is True and ring["due"]["day"] == save.state()["day"]
    assert ring["holds_through"]["day"] == ring["due"]["day"] + engine.SLACK_DAYS - 1
    assert ring["renewal"] == {"threading": "kit_keeping", "hours": 6, "years": 3, "workable": False,
                              "sticks_mark": True}
    refused = save.send("renew", {"ring": "kit", "charms": ["tooth", "bit", "grass"]})
    assert (refused.status_code, refused.json()) == (422, {"error": "not_night"})


def test_renewing_kits_ring_at_night_pays_and_hangs_it_tight_a_year_on(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    end_slots_until(save, lambda s: s["slot"] == "night")
    ring = kit(save.state()["wall"])
    assert ring["renewal"]["workable"] is True
    slack = save.send("renew", {"ring": "kit", "charms": ["tooth", "bit", "feather"]})
    assert (slack.status_code, slack.json()) == (422, {"error": "slack"})
    tied = save.send("renew", {"ring": "kit", "charms": ["tooth", "bit", "grass"]}).json()
    after = kit(tied["state"]["wall"])
    assert (after["is_due"], after["renewal"], after["due"]["day"]) == (False, None, ring["due"]["day"] + 365)
    assert tied["state"]["costs"]["years_spent"] == 3 and tied["said"] == [] and tied["meets"] is None


def test_ending_the_last_night_previews_the_ring_giving_way_and_it_does(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    last = kit(save.state()["wall"])["holds_through"]["day"]
    end_slots_until(save, lambda s: s["day"] == last and s["slot"] == "night")
    preview = save.client.get(f"/api/saves/{save.id}/end-slot-preview").json()
    assert [r["ring"] for r in preview["gives_way"]] == ["kit"] and preview["lapses"] == []
    assert "kit" not in [r["ring"] for r in save.send("end_slot").json()["state"]["wall"]]
