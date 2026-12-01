"""The guided First: a script of steps over the real rules, each allowing exactly one action and saying why
(docs/decisions.md, "Minigames teach by trying, not by text").

The format, the optional `guide` of a case:
```
{"steps": [{"act":    {"kind": "place", "charm": charm id, "at": place} | {"kind": "commit"},
            "lights": [{"kind": "charm" | "subject", "id": str}, ...],
            "do": str, "why": str}, ...],
 "walk":  [str, ...]}
```
At least one step and one walk line. Whether the script is sound for its case (every step allowed by the rules, the
last step the only commit, and the commit holding) is `check_guide`, run by the solver's `check_case`."""
from typing import Any

from .fields import CaseFormatError, choice, count, obj, rows, text
from .model import Case, Commit, Guide, Piece, Place, Plan, Step
from .rules import Refused, commit, place, start

PIECE_KINDS = ("charm", "subject")
ACT_KINDS = ("place", "commit")

GUIDE_REFUSED = "guide_refused"
GUIDE_COMMIT_NOT_LAST = "guide_commit_not_last"
GUIDE_INCOMPLETE = "guide_incomplete"
GUIDE_SLACK = "guide_slack"


def _act(data: Any, w: str, charms: list[str]) -> Place | Commit:
    kind = choice(obj(data, w, ("kind",), ("charm", "at")).get("kind"), w + ".kind", ACT_KINDS)
    if kind == "commit":
        obj(data, w, ("kind",))
        return Commit()
    r = obj(data, w, ("kind", "charm", "at"))
    charm = text(r["charm"], w + ".charm")
    if charm not in charms:
        raise CaseFormatError(w + ".charm", "unknown_id")
    return Place(charm, count(r["at"], w + ".at", 0, 99))


def piece_from(data: Any, w: str, charms: list[str], subjects: list[str]) -> Piece:
    r = obj(data, w, ("kind", "id"))
    kind = choice(r["kind"], w + ".kind", PIECE_KINDS)
    ident = text(r["id"], w + ".id")
    if ident not in (charms if kind == "charm" else subjects):
        raise CaseFormatError(w + ".id", "unknown_id")
    return Piece("charm" if kind == "charm" else "subject", ident)


def _step(data: Any, w: str, charms: list[str], subjects: list[str]) -> Step:
    r = obj(data, w, ("act", "lights", "do", "why"))
    lights = tuple(piece_from(p, f"{w}.lights[{i}]", charms, subjects) for i, p in enumerate(rows(r["lights"], w + ".lights")))
    return Step(_act(r["act"], w + ".act", charms), lights, text(r["do"], w + ".do"), text(r["why"], w + ".why"))


def guide_from_data(data: Any, charms: list[str], subjects: list[str]) -> Guide:
    """The `Guide` that `data` describes (paths under `guide`), or `CaseFormatError`."""
    r = obj(data, "guide", ("steps", "walk"))
    steps = rows(r["steps"], "guide.steps")
    walk = rows(r["walk"], "guide.walk")
    if not steps:
        raise CaseFormatError("guide.steps", "too_few")
    if not walk:
        raise CaseFormatError("guide.walk", "too_few")
    return Guide(tuple(_step(s, f"guide.steps[{i}]", charms, subjects) for i, s in enumerate(steps)),
                 tuple(text(x, f"guide.walk[{i}]") for i, x in enumerate(walk)))


def _shown(act: Place | Commit, plan: Plan) -> bool:
    return isinstance(act, Place) and 0 <= act.at < len(plan.ring) and plan.ring[act.at] == act.charm


def current_step(guide: Guide, plan: Plan) -> Step | None:
    """The step `plan` is on: the first whose action it does not yet show (a commit is never shown). None when every
    step is shown, which a sound guide never reaches before its commit."""
    return next((s for s in guide.steps if not _shown(s.act, plan)), None)


def allowed(guide: Guide, plan: Plan, act: Place | Commit) -> bool:
    """True when `act` is the current step's action: while a guide runs, nothing else acts."""
    step = current_step(guide, plan)
    return step is not None and step.act == act


def check_guide(case: Case, guide: Guide) -> tuple[str, ...]:
    """Play `guide` through the rules from an empty ring. Failures, at most one, in this order: `guide_commit_not_last`
    (a commit before the last step, or a last step that is not one), `guide_refused` (the rules refuse a step),
    `guide_incomplete` (the commit is refused because a place is still empty), `guide_slack` (the ring does not
    hold). Empty when sound."""
    acts = [s.act for s in guide.steps]
    if any(isinstance(a, Commit) for a in acts[:-1]) or not isinstance(acts[-1], Commit):
        return (GUIDE_COMMIT_NOT_LAST,)
    plan = start(case)
    for act in acts[:-1]:
        assert isinstance(act, Place)
        try:
            plan = place(case, plan, act.charm, act.at)
        except Refused:
            return (GUIDE_REFUSED,)
    try:
        outcome = commit(case, plan)
    except Refused:
        return (GUIDE_INCOMPLETE,)
    return () if outcome.kind == "held" else (GUIDE_SLACK,)
