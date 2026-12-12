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

FORMAT = 9
"""The stored form this build writes. 1 is the form `state_to_wire` gave when checkpoints began; 2 adds `said`; 3 adds `warm`;
4 is 3's form with Abner's leave-the-ring result renamed (`_keeps_ring`); 5 adds `first_cases`; 6 adds `let_go`; 7 is 6's form with the Gran-tired echo scene retired (#817); 8 adds `bought`; 9 is 8's form with the cut cough visits retired (#828)."""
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


def _keeps_ring(data: Wire) -> Wire:
    """Abner's last visit's leave-the-ring answer, `abner_leave_ring`, is `abner_keeps_ring` once his case is a dilemma
    (#762): the same remedy, now a right answer, so a result already recorded reads as the new one."""
    results = data["results"]
    if not _is_list(results):
        raise ValueError("results is not a list")
    old, new = ["abner_maud_changing", "abner_leave_ring"], ["abner_maud_changing", "abner_keeps_ring"]
    return {**data, "results": [new if r == old else r for r in results]}


def _without_gran_echo(data: Wire) -> Wire:
    """`echo_bryony_gran_tired` is gone (#817: a guided First is never declined, so its echo never plays): a checkpoint
    that queued it, passed it over or recorded it seen no longer names it."""
    gone = "echo_bryony_gran_tired"
    results = data["results"]
    if not _is_list(results):
        raise ValueError("results is not a list")
    lists = {k: [b for b in v if b != gone] for k in ("next_up", "passed", "wants", "wants_passed")
             if _is_list(v := data[k])}
    if len(lists) != 4:
        raise ValueError("a beat list is not a list")
    return {**data, **lists, "results": [r for r in results if not (_is_list(r) and r[:1] == [gone])]}


CUT_COUGHS = frozenset({"hob_cough_dry", "ivy_cough_dry", "wilf_cough_dry", "hob_cough_dry_harvest", "ivy_cough_dry_harvest",
                        "wilf_cough_dry_harvest", "wilf_cough_nights_harvest"})
"""The cough visits #828 cut: each owed a remedy made from a route plant that no route brings in its season."""


def _without_cut_coughs(data: Wire) -> Wire:
    """The visits in CUT_COUGHS and their grimoire case facts (`case_<visit>`) are gone: a checkpoint that queued,
    concluded, diagnosed, owed or learned one no longer names it."""
    facts = {f"case_{v}" for v in CUT_COUGHS}
    beats = {k: v for k in ("next_up", "passed", "wants", "wants_passed", "let_go") if _is_list(v := data[k])}
    keyed = {k: v for k in ("results", "terms", "diagnosed", "first_cases", "learned", "ledger") if _is_list(v := data[k])}
    if len(beats) != 5 or len(keyed) != 6:
        raise ValueError("a held list is not a list")

    def holds(row: object, at: int | str, gone: set[str] | frozenset[str]) -> bool:
        if isinstance(row, list) and isinstance(at, int):
            return row[at] in gone
        if isinstance(row, dict) and isinstance(at, str):
            return row[at] in gone
        raise ValueError("a held row is not of its shape")

    at: dict[str, tuple[int | str, set[str] | frozenset[str]]] = {
        "results": (0, CUT_COUGHS), "terms": (0, CUT_COUGHS), "diagnosed": (0, CUT_COUGHS),
        "first_cases": (2, CUT_COUGHS), "learned": (0, facts), "ledger": ("visit", CUT_COUGHS)}
    return {**data, **{k: [b for b in v if b not in CUT_COUGHS] for k, v in beats.items()},
            **{k: [r for r in v if not holds(r, *at[k])] for k, v in keyed.items()}}


UPGRADES: dict[int, Step] = {1: Step(lambda data: {**data, "said": []}),
                             2: Step(lambda data: {**data, "warm": {"settled": 0, "first": 0, "later": 0, "rest": False}}),
                             3: Step(_keeps_ring, {"outcome": frozenset({"abner_leave_ring"})}),
                             4: Step(lambda data: {**data, "first_cases": []}),
                             5: Step(lambda data: {**data, "let_go": []}),
                             6: Step(_without_gran_echo, {"beat": frozenset({"echo_bryony_gran_tired"})}),
                             7: Step(lambda data: {**data, "bought": []}),
                             8: Step(_without_cut_coughs, {"beat": CUT_COUGHS,
                                                           "entry": frozenset(f"case_{v}" for v in CUT_COUGHS)})}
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
