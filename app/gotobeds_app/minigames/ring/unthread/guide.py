"""The releasing's guided First: a script of steps over the real rules, each allowing exactly one action and saying why
(docs/decisions.md, "Minigames teach by trying, not by text"). The ring threading's guide in shape (`..guide`), with
taking a charm off in place of threading one.

The format, the optional `guide` of a case:
```
{"steps": [{"act":    {"kind": "take", "charm": charm id} | {"kind": "commit"},
            "lights": [{"kind": "charm" | "subject", "id": str}, ...],
            "do": str, "why": str}, ...],
 "walk":  [str, ...]}
```
At least one step and one walk line. Whether the script is sound for its case (every take allowed by the rules, the
last step the only commit, and the commit releasing) is `check_guide`, run by the solver's `check_case`."""
from typing import Any

from ..fields import CaseFormatError, choice, obj, rows, text
from ..guide import piece_from
from ..model import Commit
from ..rules import Refused
from .model import Case, Guide, Plan, Step, Take
from .rules import commit, start, take

ACT_KINDS = ("take", "commit")

GUIDE_REFUSED = "guide_refused"
GUIDE_COMMIT_NOT_LAST = "guide_commit_not_last"
GUIDE_UNRELEASED = "guide_unreleased"


def _act(data: Any, w: str, charms: list[str]) -> Take | Commit:
    kind = choice(obj(data, w, ("kind",), ("charm",)).get("kind"), w + ".kind", ACT_KINDS)
    if kind == "commit":
        obj(data, w, ("kind",))
        return Commit()
    charm = text(obj(data, w, ("kind", "charm"))["charm"], w + ".charm")
    if charm not in charms:
        raise CaseFormatError(w + ".charm", "unknown_id")
    return Take(charm)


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


def current_step(guide: Guide, plan: Plan) -> Step | None:
    """The step `plan` is on: the first take it has not made at that point in its order, else the commit. None only for
    a plan that has made every take and the script has no commit, which a sound guide never is."""
    for i, step in enumerate(guide.steps):
        if not isinstance(step.act, Take) or i >= len(plan.taken) or plan.taken[i] != step.act.charm:
            return step
    return None


def allowed(guide: Guide, plan: Plan, act: Take | Commit) -> bool:
    """True when `act` is the current step's action: while a guide runs, nothing else acts."""
    step = current_step(guide, plan)
    return step is not None and step.act == act


def check_guide(case: Case, guide: Guide) -> tuple[str, ...]:
    """Play `guide` through the rules from the keeping as it hangs. Failures, at most one, in this order:
    `guide_commit_not_last`, `guide_refused` (the rules refuse a take), `guide_unreleased` (the commit does not release).
    Empty when sound."""
    acts = [s.act for s in guide.steps]
    if any(isinstance(a, Commit) for a in acts[:-1]) or not isinstance(acts[-1], Commit):
        return (GUIDE_COMMIT_NOT_LAST,)
    plan = start(case)
    for act in acts[:-1]:
        assert isinstance(act, Take)
        try:
            plan = take(case, plan, act.charm)
        except Refused:
            return (GUIDE_REFUSED,)
    return () if commit(case, plan).kind == "released" else (GUIDE_UNRELEASED,)
