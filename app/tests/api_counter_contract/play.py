"""A client and a save, playing day one over HTTP only."""
import json
from collections.abc import Callable, Mapping
from pathlib import Path

from httpx2 import Response
from fastapi.testclient import TestClient

from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
DATA = Path(__file__).parents[2] / "gotobeds_app" / "content" / "data"
CASE = "bryony_gran_tired"
SERVE = {"visit": CASE, "condition": "gran_tired", "remedy": "tonic"}
"""A serve that hands over nothing made, so it lands at the counter on day one's morning."""


class Play:
    """One save. `log` is the command count the page last saw, so `send` is the page's own next command."""

    def __init__(self, client: TestClient, save_id: int) -> None:
        self.client, self.save_id, self.log = client, save_id, 0

    def send(self, kind: str, payload: Mapping[str, object] | None = None, after: int | None = None) -> Response:
        body = {"after": self.log if after is None else after, "kind": kind, "payload": payload or {}}
        sent = self.client.post(f"/api/saves/{self.save_id}/commands", headers=W, json=body)
        if sent.status_code == 200:
            self.log += 1
        return sent

    def past_first(self) -> Response:
        """Serves the guided First its neutral answer (`tests/guided.py`): the engine holds the day until she is answered."""
        return self.send("serve", {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy})

    def state(self) -> Response:
        return self.client.get(f"/api/saves/{self.save_id}/state")

    def case(self, case_id: str) -> Response:
        return self.client.get(f"/api/saves/{self.save_id}/cases/{case_id}")

    def let_customers_go(self) -> Response:
        """Lets each ordinary customer at the counter go (`next`), however many the seed brought, and answers the state
        after."""
        while (beat := self.state().json()["counter"]) is not None and beat["beat"] in customer_visits():
            assert self.send("next").status_code == 200
        return self.state()


def customer_visits() -> set[str]:
    """The shipped pool of the front room's ordinary customers."""
    pool = json.loads((DATA / "counter" / "customers.json").read_text())["pool"]
    return {c["visit"] for c in pool}


def start(make_client: Maker) -> Play:
    client = make_client(1)
    return Play(client, client.post("/api/saves", headers=W).json()["save_id"])


def another_save(play: Play) -> Play:
    return Play(play.client, play.client.post("/api/saves", headers=W).json()["save_id"])


def outcome_ids() -> set[str]:
    """Every remedy story outcome id the shipped visits key their consequences on."""
    visits = json.loads((DATA / "visits.json").read_text())
    return {key for visit in visits for key in visit.get("on_outcome", {})}


type Json = dict[str, Json] | list[Json] | str | int | float | bool | None


def keys_anywhere(value: Json) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_anywhere(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_anywhere(v)}
    return set()
