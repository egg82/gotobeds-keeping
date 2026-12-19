"""The stored form's FORMAT and its upgrade chain: a checkpoint written at an older FORMAT is carried forward one step at
a time, on its JSON, before `state_from_wire` reads it (docs/decisions/days.md, "The game is deterministic; chance
decides flavour only").

When a change moves the state's stored form (a field added, removed, renamed or retyped on `State` or anything it
holds), FORMAT goes up by one and UPGRADES gains the step from the old number. A change that removes a content id a
state can hold (`tests/checkpoint_contract/held.py`) does the same, and its step names the ids it retires in
`removes`. A step is pure and small: it takes the state at its format and gives the state at the next, and raises
ValueError for data that is not at its format. The checkpoint gates (`tests/checkpoint_contract/`) fail on a moved
form with no step, a gap in the chain, a golden checkpoint that no longer loads, or a removed id no step names."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TypeGuard

from ..state import State, Wire, state_from_wire

FORMAT = 14
"""The stored form this build writes. 1 is the form `state_to_wire` gave when checkpoints began; 2 adds `said`; 3 adds `warm`;
4 is 3's form with Abner's leave-the-ring result renamed (`_keeps_ring`); 5 adds `first_cases`; 6 adds `let_go`; 7 is 6's form with the Gran-tired echo scene retired (#817); 8 adds `bought`; 9 adds a wall ring's `let_lapse` (`_let_lapse`).; 10 adds `made_for`; 11 adds `let_down` and `pool_echoes`, and from 11 an ordinary customer turned away records `"left"` and one whose promise is let go `"let_go"`; 12 is 11's form with Spread thin's Maud line for a water ask never made retired (#1089); 13 is 12's form with two marsh epilogues retired (#1150); 14 adds `stays_away`."""
OLDEST_FORMAT = 1
"""The oldest format a checkpoint can hold: every format from here below FORMAT has a step."""


@dataclass(frozen=True)
class Step:
    run: Callable[[Wire], Wire]
    """The state at the step's format, as stored, to the state at the next."""
    removes: Mapping[str, frozenset[str]] = field(default_factory=dict[str, frozenset[str]])
    """The content ids this step retires, by the kind `tests/checkpoint_contract/held.py` names them under: ids a state
    could hold that the content no longer has, each handled by `run`."""


def _is_list(data: object) -> TypeGuard[list[object]]:
    return isinstance(data, list)


def _is_object(data: object) -> TypeGuard[dict[str, object]]:
    return isinstance(data, dict)


def _keeps_ring(data: Wire) -> Wire:
    """Abner's last visit's leave-the-ring answer, `abner_leave_ring`, is `abner_keeps_ring` once his case is a dilemma
    (#762): the same remedy, now a right answer, so a result already recorded reads as the new one."""
    results = data["results"]
    if not _is_list(results):
        raise ValueError("results is not a list")
    old, new = ["abner_maud_changing", "abner_leave_ring"], ["abner_maud_changing", "abner_keeps_ring"]
    return {**data, "results": [new if r == old else r for r in results]}


def _without_scenes(*gone: str) -> Callable[[Wire], Wire]:
    """A step that retires the scenes `gone`: a checkpoint that queued one, passed it over or recorded it seen no longer
    names it."""
    def run(data: Wire) -> Wire:
        results = data["results"]
        if not _is_list(results):
            raise ValueError("results is not a list")
        lists = {k: [b for b in v if b not in gone] for k in ("next_up", "passed", "wants", "wants_passed")
                 if _is_list(v := data[k])}
        if len(lists) != 4:
            raise ValueError("a beat list is not a list")
        return {**data, **lists, "results": [r for r in results if not (_is_list(r) and r[:1] in [[g] for g in gone])]}
    return run


LAPSES_AT_8: dict[tuple[str, str], tuple[str, int]] = {("wat_sedge_rings", "ferry_lapse"): ("sedge_ferry", 42),
                                                     ("wat_sedge_rings", "alms_lapse"): ("sedge_alms", 46),
                                                     ("wat_sedge_rings", "girl_lapse"): ("sedge_girl", 46)}
"""Each (visit, result) whose reply named a ring in `lapses` at format 8, with the ring and the day its visit hung it due."""


def _let_lapse(data: Wire) -> Wire:
    """A ring chosen to give way is marked `let_lapse` from format 9 (#963). A format-8 checkpoint marks each wall ring a
    recorded result chose so, unless it was renewed since: renewing was allowed then, and it moved the ring past the due
    day its visit hung it with."""
    results, wall = data["results"], data["wall"]
    if not _is_list(results) or not _is_list(wall):
        raise ValueError("results or wall is not a list")
    chosen = {LAPSES_AT_8[(r[0], r[1])] for r in results if _is_list(r) and len(r) == 2
              and isinstance(r[0], str) and isinstance(r[1], str) and (r[0], r[1]) in LAPSES_AT_8}
    rings = [h for h in wall if _is_object(h)]
    if len(rings) != len(wall):
        raise ValueError("a wall ring is not an object")
    return {**data, "wall": [{**h, "let_lapse": (h.get("ring"), h.get("due")) in chosen} for h in rings]}


UPGRADES: dict[int, Step] = {1: Step(lambda data: {**data, "said": []}),
                             2: Step(lambda data: {**data, "warm": {"settled": 0, "first": 0, "later": 0, "rest": False}}),
                             3: Step(_keeps_ring, {"outcome": frozenset({"abner_leave_ring"})}),
                             4: Step(lambda data: {**data, "first_cases": []}),
                             5: Step(lambda data: {**data, "let_go": []}),
                             6: Step(_without_scenes("echo_bryony_gran_tired"), {"beat": frozenset({"echo_bryony_gran_tired"})}),
                             7: Step(lambda data: {**data, "bought": []}),
                             8: Step(_let_lapse),
                             9: Step(lambda data: {**data, "made_for": []}),
                             10: Step(lambda data: {**data, "let_down": [], "pool_echoes": []}),
                             11: Step(_without_scenes("spread_maud_same_unmet"), {"beat": frozenset({"spread_maud_same_unmet"})}),
                             12: Step(_without_scenes("epi_josiah_refused_marsh", "epi_maud_whole_marsh"),
                                      {"beat": frozenset({"epi_josiah_refused_marsh", "epi_maud_whole_marsh"})}),
                             13: Step(lambda data: {**data, "stays_away": []})}
"""UPGRADES[f] carries a state stored at format f to format f + 1."""


def missing_upgrades() -> list[int]:
    """Formats from OLDEST_FORMAT below FORMAT with no step: each one strands the checkpoints stored at it."""
    return [f for f in range(OLDEST_FORMAT, FORMAT) if f not in UPGRADES]


class Unreadable(ValueError):
    """A stored state this build cannot read. `cause` names what failed and never quotes the data: "FORMAT 9 is outside
    1..2", "no step for FORMAT 1->2", "UPGRADES[1] failed: KeyError" or "the stored form does not decode at FORMAT 2"."""

    def __init__(self, cause: str) -> None:
        super().__init__(cause)
        self.cause = cause


def upgrade(fmt: int, data: Wire) -> Wire:
    """The state stored at `fmt`, carried to FORMAT; Unreadable for a format outside OLDEST_FORMAT to FORMAT, a missing
    step, or a step that raises. What the last step gives is `state_from_wire`'s to judge."""
    if not OLDEST_FORMAT <= fmt <= FORMAT:
        raise Unreadable(f"FORMAT {fmt} is outside {OLDEST_FORMAT}..{FORMAT}")
    for at in range(fmt, FORMAT):
        if at not in UPGRADES:
            raise Unreadable(f"no step for FORMAT {at}->{at + 1}")
        try:
            data = UPGRADES[at].run(data)
        except Exception as ex:
            raise Unreadable(f"UPGRADES[{at}] failed: {type(ex).__name__}") from ex
    return data


def state_from_stored(fmt: int, data: Wire) -> State:
    """The state a checkpoint stored at `fmt` holds, under this build's form; Unreadable when it cannot be read."""
    found = upgrade(fmt, data)
    try:
        return state_from_wire(found)
    except ValueError as ex:
        raise Unreadable(f"the stored form does not decode at FORMAT {FORMAT}") from ex


def retired() -> dict[str, set[str]]:
    """Every content id some step retires, by kind."""
    found: dict[str, set[str]] = {}
    for step in UPGRADES.values():
        for kind, ids in step.removes.items():
            found.setdefault(kind, set()).update(ids)
    return found
