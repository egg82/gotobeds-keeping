"""Kit's ring over HTTP: tight until Michaelmas with no renewal offered, slack from it with its last day and a renewal
priced on the wall, renewed at night by the `renew` command, and listed as giving way by ending the night that would pass
its last day."""
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_kit_renewal"
MICHAELMAS = shipped().calendar.next_start(1, "michaelmas") or 0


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
    """Wat told his boy's keeping isn't due, then the story's played days let go and Mother Sedge's rings let give way up
    to Michaelmas: with nothing open, no slot holds before it, and the slack ring's renewal holds its first night."""
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == VISIT else engine.EndSlot())
    assert save.send("serve", {"visit": VISIT, "condition": "keeping_holds", "remedy": "not_due"}).status_code == 200
    [ring] = save.state()["wall"]
    assert (ring["is_due"], ring["renewal"]) == (False, None)
    seed(save, lambda s: None if s.day > MICHAELMAS or (s.day == MICHAELMAS and s.slot is engine.Slot.NIGHT) else engine.EndSlot())
    assert (save.state()["day"], save.state()["slot"]) == (MICHAELMAS, "night")
    return save


def test_a_slack_ring_shows_its_last_day_and_a_renewal_workable_at_night(make_client: Maker) -> None:
    """No day slot holds while the ring is slack (the night's renewal is the only work), so the refusal by day is the
    engine's to pin (`rings_contract/test_renewal.py`)."""
    save = at_michaelmas(make_client)
    ring = kit(save.state()["wall"])
    assert ring["is_due"] is True and ring["due"]["day"] == save.state()["day"]
    assert ring["holds_through"]["day"] == ring["due"]["day"] + engine.SLACK_DAYS - 1
    assert ring["renewal"].pop("mark_on")["weekday"] == "saturday"
    assert ring["gives_way"] == "If it gives way, Kit starts growing again."
    assert ring["renewal"] == {"hours": 6, "years": 3, "workable": True,
                              "refused": None, "sticks_mark": True, "flips_mark": False, "night_work": True,
                              "line": "You'll tie the same knots again, in the same places."}


def test_renewing_kits_ring_at_night_pays_and_hangs_it_tight_a_year_on(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    end_slots_until(save, lambda s: s["slot"] == "night")
    ring = kit(save.state()["wall"])
    assert ring["renewal"]["workable"] is True
    charms = save.send("renew", {"ring": "kit", "charms": ["tooth", "bit", "feather"]})
    assert (charms.status_code, charms.json()) == (422, {"error": "bad_payload"}), "a renewal plays no threading"
    tied = save.send("renew", {"ring": "kit"}).json()
    after = kit(tied["state"]["wall"])
    assert (after["is_due"], after["renewal"], after["due"]["day"]) == (False, None, ring["due"]["day"] + 365)
    assert tied["state"]["costs"]["years_spent"] == 3 and tied["meets"] is None
    assert [line["id"] for line in tied["said"]] == ["years_mark_first"]


def test_ending_the_last_night_previews_the_ring_giving_way_and_it_does(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    last = kit(save.state()["wall"])["holds_through"]["day"]
    end_slots_until(save, lambda s: s["day"] == last and s["slot"] == "night")
    preview = save.client.get(f"/api/saves/{save.id}/end-slot-preview").json()
    assert [r["ring"] for r in preview["gives_way"]] == ["kit"] and preview["lapses"] == []
    assert [r["gives_way"] for r in preview["gives_way"]] == ["If it gives way, Kit starts growing again."]
    assert "kit" not in [r["ring"] for r in save.send("end_slot").json()["state"]["wall"]]


def case_ring(save: Save) -> dict[str, Any]:
    """Kit's ring as Wat's case shows it beside "The knot's tight"; the other feature carries none."""
    case = save.client.get(f"/api/saves/{save.id}/cases/wat_kit_keeping").json()
    knot, wants = case["features"]
    assert (knot["id"], wants["ring"]) == ("knot_tight", None)
    return knot["ring"]


def test_the_case_shows_kits_ring_before_it_hangs_tight_with_no_renewal(make_client: Maker) -> None:
    save = Save(make_client)
    assert save.state()["wall"] == []
    ring = case_ring(save)
    assert (ring["ring"], ring["is_due"], ring["renewal"]) == ("kit", False, None)
    assert ring["due"]["day"] > save.state()["day"]


def test_the_case_shows_a_slack_ring_as_the_wall_does_but_offers_no_renewal(make_client: Maker) -> None:
    save = at_michaelmas(make_client)
    on_wall = kit(save.state()["wall"])
    assert on_wall["renewal"] is not None
    assert case_ring(save) == {**on_wall, "renewal": None}
