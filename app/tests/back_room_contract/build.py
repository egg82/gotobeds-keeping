"""A small world for the back room, costs and trust: a patron (`pat`) and a regular (`reg`), each with a diagnosis visit
on day 1's morning, and a ring `r` the patron's visit hangs. Day 1 is Monday 2 February 2026 (`visits_contract`'s
calendar); ring `r` falls due on 5 February each year, day 4. The cases and the keeping are fakes following the
documented protocols, so no minigame is needed.

The patron's case answers `c1` with `renew` (owes a threading of `r`, meets request), `real` (concludes, meets
real_problem), `odd` (concludes, meets neither) and `tea` (owes the counter remedy `tea`, meets request). The keeping
holds only for charms `("a", "b", "c")`; their other orders tie slack; any other charm is unknown."""
from typing import Any

from gotobeds_app.engine import Misread, Refused, World, content_from_data
from tests.visits_contract.build import calendar

RING_DUE_DAY = 4


def _line(ident: str) -> dict[str, Any]:
    return {"id": ident, "speaker": "shop", "mood": "neutral", "text": ident, "source": "draft"}


def _visit(ident: str, villager: str, hangs: bool) -> dict[str, Any]:
    visit: dict[str, Any] = {
        "id": ident, "villager": villager, "kind": "diagnosis", "source": "draft", "case": "case", "due_in_days": 2,
        "request": ["l"],
        "on_outcome": {
            "o_renew": {"meets": "request", "line": "l", "works": "r", "promised": ["l"]},
            "o_real": {"meets": "real_problem", "line": "l"},
            "o_odd": {"meets": "neither", "line": "l"},
            "o_tea": {"meets": "request", "line": "l", "hands_over": "tea"},
        },
    }
    if hangs:
        visit["hangs"] = ["r"]
    return visit


def content_data() -> dict[str, Any]:
    return {
        "villagers": [{"id": "pat", "name": "Pat", "role": "patron", "source": "draft"},
                      {"id": "reg", "name": "Reg", "role": "regular", "source": "draft"}],
        "ingredients": [],
        "remedies": [{"id": "tea", "name": "Tea", "on_hand": 9, "source": "draft"}],
        "recipes": [],
        "lines": [_line("l")],
        "visits": [_visit("v_pat", "pat", True), _visit("v_reg", "reg", False)],
        "scenes": [],
        "days": {"played": [{"day": 1, "morning": ["v_pat", "v_reg"], "afternoon": [], "night": [], "source": "draft"}],
                 "unplaced": []},
        "rings": [{"id": "r", "name": "R", "subject": "R", "strip": "R", "villager": "pat", "kept": None, "threading": "k", "due": "02-05", "holders": ["pat"], "source": "draft"}],
    }


class Case:
    TABLE = {"renew": "o_renew", "real": "o_real", "odd": "o_odd", "tea": "o_tea"}
    ailment: str | None = None

    def serve(self, condition: str, remedy: str) -> str:
        if condition != "c1":
            raise Refused("unknown_condition")
        if remedy not in self.TABLE:
            raise Refused("unknown_remedy")
        return self.TABLE[remedy]

    def outcomes(self) -> dict[str, str]:
        return dict(self.TABLE)

    def name(self, remedy: str) -> str | None:
        return remedy.capitalize() if remedy in self.TABLE else None

    def said(self, remedy: str) -> str | None:
        return remedy if remedy in self.TABLE else None

    def has_dose(self, remedy: str) -> bool:
        return True

    def treats_one(self, outcome: str) -> bool:
        return True

    def misread(self, condition: str) -> tuple[Misread, ...]:
        return ()


class Keeping:
    costs_more: frozenset[str] = frozenset()

    def tie(self, charms: tuple[str, ...]) -> str:
        if not set(charms) <= {"a", "b", "c"}:
            raise Refused("unknown_charm")
        if len(charms) < 3:
            raise Refused("incomplete_plan")
        if charms != ("a", "b", "c"):
            raise Refused("slack")
        return "o_kept"


def world() -> World:
    return World(calendar(), content_from_data(content_data()), {"case": Case()}, {"k": Keeping()})
