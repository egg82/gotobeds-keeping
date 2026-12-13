"""Every way a visit can end shows the visitor go (docs/decisions/counter.md, "Every visit ends with the visitor
going"). The server says the visit's own exit for that ending or else the shared one (`api/views/exits.py`), so the
check is on the data that choice reads:

- `unknown_id` at `visits[i].leaves.<kind>` or `scenes[i].leaves`: no such line.
- `missing_shared_exit` at `exits.<kind>`, `unknown_id` at `exits.<kind>[j]`: a content set with shared exits names
  at least one for every ending but `traded`, so a visit with none of its own still shows its visitor go.
- `unreachable_exit` at `visits[i].leaves.<kind>`: the visit can never end that way (`traded` on no trade visit,
  `declined` on no offer, `owed` with no reply owing a counter remedy, `promised` with none owing night work, `served`
  on a visit that neither concludes a diagnosis, makes up an everyday bottle, nor has an ask pick that concludes it
  without its own line showing the visitor go). A reply marked `goes` is an exit too, so its line is held to the door.
  A settling visit ends `left` when the shop holds none of its `wants`, so it can unless one of them is a counter remedy
  the shop starts with (`on_hand`; Josiah's cart, whose bottles nothing takes first).
- `no_exit` at `visits[i].leaves.traded`: a trade visit with no exit of its own for the trade and no scene that
  follows the trade (its `when` the visit `"traded"`) carrying the villager's exit.
- `missing_own_exit` at `visits[i].leaves.<kind>`: a visit by a named villager (role `patron` or `regular`) with no
  exit of its own for an ending it can reach, but a trade (`no_exit` holds those). `missed` is reachable only where the
  visit authors it, and no shared exit stands in for it. Named villagers each go in their own
  manner; the shared exits are for whoever else comes to the counter.
- `exit_without_door` at the line: an exit line with no span cued `"door"` (the shop door) or `"back_door"` (the back step), the sound
  the page plays as they go.

A content set without `exits` (the small worlds tests build) is held only to the references; the shipped content has
them (`tests/content/test_exits.py`)."""

from collections.abc import Iterator

from ...engine import Content, Visit
from ...engine.content.model import LEAVE_KINDS, OWN_ONLY_KINDS
from ..problem import Problem

NAMED_ROLES = ("patron", "regular")
"""Villager roles whose visits each carry their own exit for every ending they can reach."""


def stocked(content: Content) -> frozenset[str]:
    """The counter remedies the shop starts the game holding."""
    return frozenset(r.id for r in content.remedies if r.on_hand > 0)


def reachable(v: Visit, held: frozenset[str]) -> set[str]:
    """The ways `v` can end; `held` is `stocked(content)`."""
    replies = v.on_outcome.values()
    out = {"left"}
    if v.kind == "trade":
        out.add("traded")
    if v.settles and any(w in held for w in v.wants):
        out.discard("left")
    if v.is_offer:
        out.add("declined")
    if any(r.hands_over is not None for r in replies):
        out |= {"owed", "served"}
    if any(r.owes_work and r.hands_over is None for r in replies):
        out.add("promised")
    if (v.kind == "diagnosis" and any(not r.owes_work for r in replies)) or any(r.daylight is not None for r in replies):
        out.add("served")
    if v.kind == "ask" and any(r.concludes and not r.goes for r in replies):
        out.add("served")
    if "missed" in v.leaves and any(r.meets != "real_problem" for r in replies):
        out.add("missed")
    return out


def _followed(content: Content, v: Visit) -> bool:
    """A scene that comes once `v` is traded carries the exit."""
    return any(s.leaves is not None and s.when is not None and s.when.beat == v.id and "traded" in s.when.states
               for s in content.scenes)


def check_exits(content: Content) -> Iterator[Problem]:
    by_id = {x.id: (i, x) for i, x in enumerate(content.lines)}
    used: list[str] = []
    held = stocked(content)
    for i, v in enumerate(content.visits):
        reach = reachable(v, held)
        for k, x in v.leaves.items():
            if x not in by_id:
                yield Problem(f"visits[{i}].leaves.{k}", "unknown_id")
            elif k not in reach:
                yield Problem(f"visits[{i}].leaves.{k}", "unreachable_exit")
            used.append(x)
        used.extend(r.line for r in v.on_outcome.values() if r.goes)
    for i, s in enumerate(content.scenes):
        if s.leaves is not None and s.leaves not in by_id:
            yield Problem(f"scenes[{i}].leaves", "unknown_id")
        elif s.leaves is not None:
            used.append(s.leaves)
    if content.exits is None:
        return
    yield from (Problem(f"visits[{i}].leaves.traded", "no_exit") for i, v in enumerate(content.visits)
                if v.kind == "trade" and "traded" not in v.leaves and not _followed(content, v))
    named = {x.id for x in content.villagers if x.role in NAMED_ROLES}
    yield from (Problem(f"visits[{i}].leaves.{k}", "missing_own_exit") for i, v in enumerate(content.visits)
                if v.villager in named for k in sorted(reachable(v, held) - {"traded"} - set(v.leaves)))
    for kind in (k for k in LEAVE_KINDS if k not in OWN_ONLY_KINDS):
        if kind not in content.exits:
            yield Problem(f"exits.{kind}", "missing_shared_exit")
        for j, x in enumerate(content.exits.get(kind, ())):
            if x not in by_id:
                yield Problem(f"exits.{kind}[{j}]", "unknown_id")
            used.append(x)
    for x in dict.fromkeys(used):
        if x in by_id and not any(s.cue in ("door", "back_door") for s in by_id[x][1].spans):
            yield Problem(f"lines[{by_id[x][0]}]", "exit_without_door")
