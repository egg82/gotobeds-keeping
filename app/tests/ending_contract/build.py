"""A small world for the ending rule: four patrons `a`, `b`, `c`, `d` (and a regular `r`), each with a way's page whose
finishing piece `<p>_end` is written once beat `<p>_offer` is seen, and the endings: one per patron, the mixes `a`+`b`
`a`+`b` (both ways finished) and `a`+`c` (`c`'s finished, `a`'s not), The shop, Spread thin and Everyone else is all right, decided on day 10. A state is built directly by
`on`: the engine derives every ending fact from it."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import (NO_CONTENT, Released, Reply, Scene, Slot, State, Visit, World, calendar_from_data,
                                 endings_from_data, grimoire_from_data, villager_from_data)
from gotobeds_app.engine.standing.known import write
from tests.visits_contract.build import FakeCase

PATRONS = ("a", "b", "c", "d")
DAY = 10
_BARE: list[dict[str, Any]] = [
    *({"id": f"{p}_own", "kind": "patron", "patrons": [p], "figures": [], "source": "draft"} for p in PATRONS),
    {"id": "ab_mix", "kind": "mix", "patrons": ["a", "b"], "finished": ["a", "b"], "figures": [], "source": "draft"},
    {"id": "ac_mix", "kind": "mix", "patrons": ["c", "a"], "finished": ["c"], "unfinished": ["a"], "figures": [], "source": "draft"},
    {"id": "shop", "kind": "shop", "patrons": [], "figures": [], "source": "draft"},
    {"id": "thin", "kind": "spread_thin", "patrons": [], "figures": [], "source": "draft"},
    {"id": "all_right", "kind": "everyone_else", "patrons": [], "figures": [], "source": "draft",
     "fates": [{"patron": "a", "not_by": ["a_list_asked"]}, {"patron": "b"}]},
]
ENDINGS: dict[str, Any] = {"day": DAY, "source": "draft", "endings": [{**e, "card": "card"} for e in _BARE]}
"""Every ending carries the card `card`, which the world's content has as a scene; `BARE` is the same without it."""
BARE: dict[str, Any] = {**ENDINGS, "endings": _BARE}


def _entry(p: str, piece: str, finishes: bool = False) -> dict[str, object]:
    out: dict[str, object] = {"id": f"{p}_{piece}", "about": {"way": p}, "hand": "mine", "kind": "fact", "text": "t",
                              "learned": {"beat": f"{p}_{piece}_beat", "is": ["seen"]}, "source": "draft"}
    return {**out, "finishes": True} if finishes else out


def _name(id: str, patron: str, beat: str, result: str) -> dict[str, object]:
    return {"id": id, "about": {"list": patron}, "hand": "mine", "kind": "fact", "text": patron,
            "learned": {"beat": beat, "is": [result]}, "source": "draft"}


NAMES = [_name("a_list_cured", "a", "a_ill", "cured"), _name("a_list_freed", "a", "a_ill", "let_out"),
         _name("a_list_asked", "a", "a_ill", "asked"), _name("b_list", "b", "r_gran", "gran_free")]
"""The names on Ebba's list: `a`'s by `a_ill` cured or released, or asked (which the fate leaves out), `b`'s by the
regular's visit credited to `b`."""
GRIMOIRE = {"tags": [], "entries": [*(e for p in PATRONS for e in (_entry(p, "start"), _entry(p, "end", True))), *NAMES]}


def _reply(meets: str, releases: str | None = None, credits: str | None = None) -> Reply:
    return Reply(meets, "l", releases=releases, credits=credits)


def _visit(id: str, villager: str, **replies: Reply) -> Visit:
    return Visit(id, villager, "diagnosis", (), "case", ("q",), replies, False, 3, (), (), "draft")


VISITS = (
    _visit("a_ill", "a", cured=_reply("real_problem"), asked=_reply("request"), freed=_reply("real_problem", releases="rel")),
    _visit("r_gran", "r", undone=_reply("real_problem", credits="b", releases="gran_rel")),
    _visit("r_cold", "r", cured=_reply("real_problem")),
)


CURED, ASKED = ("c1", "r1"), ("c1", "r2")
"""The (condition, remedy) a serve gives for a visit's `cured` and `asked` replies."""
CASE = FakeCase({CURED: "cured", ASKED: "asked"})


class Rel:
    """A releasing whose every unthreading records `outcome`."""

    def __init__(self, outcome: str) -> None:
        self.outcome = outcome
        self.ring = "ring"
        self.card = None

    def one_tap(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> bool:
        return False

    def takes_off(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> tuple[str, ...]:
        return ()

    def unthread(self, charms: tuple[str, ...], off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> Released:
        return Released(self.outcome, False)


def calendar_data() -> dict[str, object]:
    return {"first_day": "2026-02-02", "feasts": [], "events": [], "moon": {"source": "test almanac", "phases": []}}


def world(endings: dict[str, Any] | None = ENDINGS) -> World:
    villagers = tuple(villager_from_data({"id": p, "name": p, "role": "patron", "source": "draft"}) for p in PATRONS)
    content = replace(NO_CONTENT, villagers=(*villagers, villager_from_data({"id": "r", "name": "r", "role": "regular",
                                                                            "source": "draft"})),
                      visits=VISITS, scenes=(Scene("card", (), (), "draft"),), grimoire=grimoire_from_data(GRIMOIRE),
                      endings=None if endings is None else endings_from_data(endings))
    return World(calendar_from_data(calendar_data()), content, releases={"rel": Rel("let_out"), "gran_rel": Rel("gran_free")},
                 cases={"case": CASE})


def on(day: int = DAY, trust: dict[str, int] | None = None, finished: dict[str, int] | None = None,
       started: tuple[str, ...] = (), workings: tuple[str, ...] = ("keeping",), slept: int = 0,
       results: tuple[tuple[str, str], ...] = ()) -> State:
    """A state on `day`: `trust` per patron, each way in `finished` finished on that day, each in `started` with its
    first piece written, one working of each kind in `workings` (night 1), `slept` mornings slept through."""
    learned = (*((f"{p}_start", 1) for p in started), *((f"{p}_end", d) for p, d in (finished or {}).items()))
    return written(State(seed=0, day=day, slot=Slot.MORNING, hours_left=4, turn=0,
                         trust=tuple(sorted((trust or {}).items())), learned=learned,
                         workings=tuple((1, k) for k in workings), slept=tuple(range(2, 2 + slept)), results=results))


def written(state: State) -> State:
    """`state` with each entry its results make true written, as the engine writes them after a command."""
    return write(state, world())
