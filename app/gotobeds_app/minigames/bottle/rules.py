"""The witch bottle rules: put layers in one at a time, read the bottle live after each, then seal it. Pure functions over
frozen values.

Read from the bottom up, each layer acts on what the layer beneath it makes (its item's `kind`, `model.Item`): a `call`
replaces whatever is beneath with its own call, angry, reaching the fen only when a `reach` lies beneath it; `block`
passes up what the layer two down makes; a `reach` (the sundew) with no call beneath opens the way into the fen for a
call above it, and over a call does nothing (design ruling on #99: "the taken in the fen answer only with sundew
beneath"); every other kind changes the call beneath it, and with no one called beneath it passes up what it was given.
The bottle calls what its top layer makes. Who comes is everyone in that call, except those in the fen when the call
does not reach that far. The calling is

- `answered` when exactly the goal's subjects come, gentle as the goal says;
- `open` otherwise (nothing is settled until the seal, so a layer can always come out again).

An open bottle that catches the goal and the case's `side` subject too, in the goal's mood, is sealed with the side's
outcome (`with_side`): the worse bottle an everyday case accepts.
"""
from dataclasses import dataclass
from typing import Literal

from ..ring.rules import Refused
from .model import Case, Item, Plan

Status = Literal["open", "answered"]


@dataclass(frozen=True)
class Call:
    """What a layer calls: `who`, subject ids in case order; `gentle`, or angry; `far`, reaching the fen."""
    who: tuple[str, ...]
    gentle: bool
    far: bool


@dataclass(frozen=True)
class Reading:
    """The bottle as pencilled. `calls[i]` is what layer i calls, bottom first (None: nothing); `comes` the subject ids
    the top layer brings, in case order; `gentle` whether they come gentle; `status` as the module docstring says."""
    calls: tuple[Call | None, ...]
    comes: tuple[str, ...]
    gentle: bool
    status: Status


@dataclass(frozen=True)
class Outcome:
    """What sealing did. `called`: `outcome` is the case's authored id and `uses` the stock ingredients its layers use
    up, in layer order. `uncalled`: the bottle calls the wrong thing, nothing is done (`outcome` None) and the player
    tries again for nothing."""
    kind: Literal["called", "uncalled"]
    outcome: str | None
    uses: tuple[str, ...]


def start(case: Case) -> Plan:
    """The bottle as it opens: empty, or holding the case's `laid` layers."""
    return Plan(case.laid)


def _layer(case: Case, item: Item, below: Call | None, under: Call | None) -> Call | None:
    if item.kind == "call":
        return Call(item.calls, False, below is not None and below.far)
    if item.kind == "block":
        return under
    if below is None or not below.who:
        return Call((), False, True) if item.kind == "reach" else below
    if item.kind == "narrow":
        return Call(item.calls, below.gentle, below.far)
    if item.kind == "turn_back":
        return Call(tuple(s for s in below.who if not case.subject(s).living), below.gentle, below.far)
    if item.kind == "gentle":
        return Call(below.who, True, below.far)
    return below


def reading(case: Case, plan: Plan) -> Reading:
    """The reading of `plan` (module docstring)."""
    calls: list[Call | None] = []
    for i, item_id in enumerate(plan.layers):
        below = calls[i - 1] if i >= 1 else None
        under = calls[i - 2] if i >= 2 else None
        calls.append(_layer(case, case.item(item_id), below, under))
    top = calls[-1] if calls else None
    reached = () if top is None else {s for s in top.who if top.far or not case.subject(s).fen}
    comes = tuple(s.id for s in case.subjects if s.id in reached)
    gentle = top is not None and top.gentle
    answered = bool(comes) and set(comes) == set(case.goal.comes) and gentle == case.goal.gentle
    return Reading(tuple(calls), comes, gentle, "answered" if answered else "open")


def with_side(case: Case, read: Reading) -> bool:
    """`read` catches exactly the goal and the case's side subject, in the goal's mood."""
    return (case.side is not None and read.gentle == case.goal.gentle
            and set(read.comes) == {*case.goal.comes, case.side.subject})


def add(case: Case, plan: Plan, item: str) -> Plan:
    """`plan` with `item` put in as the top layer. Refused: `unknown_item`, `item_used` (one of each thing),
    `bottle_full` (`case.layers` layers are in)."""
    if item not in {i.id for i in case.items}:
        raise Refused("unknown_item")
    if item in plan.layers:
        raise Refused("item_used")
    if len(plan.layers) >= case.layers:
        raise Refused("bottle_full")
    return Plan((*plan.layers, item))


def take_out(case: Case, plan: Plan) -> Plan:
    """`plan` with its top layer taken out. Refused: `nothing_added`; `laid_layer` (only the case's laid layers are left)."""
    if not plan.layers:
        raise Refused("nothing_added")
    if len(plan.layers) <= len(case.laid):
        raise Refused("laid_layer")
    return Plan(plan.layers[:-1])


def seal(case: Case, plan: Plan) -> Outcome:
    """Seal it for real: `called` when the plan's reading is answered, or with the side's outcome when it catches the side
    too (`with_side`), else `uncalled` (nothing done, nothing paid). A
    plan the rules would not have built (an item twice, or past the layers) is refused with `add`'s code, and one that
    does not begin with the case's laid layers with `laid_layer`. The laid layers use up no stock: they were in the bottle."""
    built = start(case)
    if plan.layers[:len(case.laid)] != case.laid:
        raise Refused("laid_layer")
    for item in plan.layers[len(case.laid):]:
        built = add(case, built, item)
    read = reading(case, built)
    uses = tuple(i.ingredient for i in (case.item(x) for x in built.layers[len(case.laid):]) if i.ingredient is not None)
    if read.status == "answered":
        return Outcome("called", case.outcome, uses)
    if case.side is not None and with_side(case, read):
        return Outcome("called", case.side.outcome, uses)
    return Outcome("uncalled", None, ())
