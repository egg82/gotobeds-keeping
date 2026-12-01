"""The forgetting's guided First: a script of steps over the real rules, each allowing exactly one action and saying why
(docs/decisions.md, "Minigames teach by trying, not by text"). The ring threading's guide in shape
(`..ring.guide`), with lighting, wetting and cutting in place of threading.

The format, the optional `guide` of a case:
```
{"steps": [{"act":    {"kind": "light" | "wet", "herb": herb id} | {"kind": "cut", "tie": tie id} | {"kind": "commit"},
            "lights": [{"kind": "herb" | "tie", "id": str}, ...],
            "do": str, "why": str}, ...],
 "walk":  [str, ...]}
```
At least one step and one walk line. Whether the script is sound for its case (every step allowed by the rules, the
last step the only commit, and the commit forgetting) is `check_guide`, run by the solver's `check_case`."""
from typing import Any

from ..ring.fields import CaseFormatError, choice, obj, rows, text
from .model import Case, Commit, Cut, Guide, Light, Piece, Plan, Step, Wet
from .rules import Refused, commit, cut, light, start, wet

PIECE_KINDS = ("herb", "tie")
ACT_KINDS = ("light", "wet", "cut", "commit")

GUIDE_REFUSED = "guide_refused"
GUIDE_COMMIT_NOT_LAST = "guide_commit_not_last"
GUIDE_UNFORGOTTEN = "guide_unforgotten"

type Act = Light | Wet | Cut | Commit


def _known(ident: str, w: str, known: list[str]) -> str:
    if ident not in known:
        raise CaseFormatError(w, "unknown_id")
    return ident


def _act(data: Any, w: str, herbs: list[str], ties: list[str]) -> Act:
    kind = choice(obj(data, w, ("kind",), ("herb", "tie")).get("kind"), w + ".kind", ACT_KINDS)
    if kind == "commit":
        obj(data, w, ("kind",))
        return Commit()
    if kind == "cut":
        return Cut(_known(text(obj(data, w, ("kind", "tie"))["tie"], w + ".tie"), w + ".tie", ties))
    herb = _known(text(obj(data, w, ("kind", "herb"))["herb"], w + ".herb"), w + ".herb", herbs)
    return Light(herb) if kind == "light" else Wet(herb)


def _piece(data: Any, w: str, herbs: list[str], ties: list[str]) -> Piece:
    r = obj(data, w, ("kind", "id"))
    kind = choice(r["kind"], w + ".kind", PIECE_KINDS)
    ident = _known(text(r["id"], w + ".id"), w + ".id", herbs if kind == "herb" else ties)
    return Piece("herb" if kind == "herb" else "tie", ident)


def _step(data: Any, w: str, herbs: list[str], ties: list[str]) -> Step:
    r = obj(data, w, ("act", "lights", "do", "why"))
    lights = tuple(_piece(p, f"{w}.lights[{i}]", herbs, ties) for i, p in enumerate(rows(r["lights"], w + ".lights")))
    return Step(_act(r["act"], w + ".act", herbs, ties), lights, text(r["do"], w + ".do"), text(r["why"], w + ".why"))


def guide_from_data(data: Any, herbs: list[str], ties: list[str]) -> Guide:
    """The `Guide` that `data` describes (paths under `guide`), or `CaseFormatError`."""
    r = obj(data, "guide", ("steps", "walk"))
    steps = rows(r["steps"], "guide.steps")
    walk = rows(r["walk"], "guide.walk")
    if not steps:
        raise CaseFormatError("guide.steps", "too_few")
    if not walk:
        raise CaseFormatError("guide.walk", "too_few")
    return Guide(tuple(_step(s, f"guide.steps[{i}]", herbs, ties) for i, s in enumerate(steps)),
                 tuple(text(x, f"guide.walk[{i}]") for i, x in enumerate(walk)))


def _shown(act: Act, plan: Plan) -> bool:
    match act:
        case Light(herb=h):
            return plan.light == h
        case Wet(herb=h):
            return plan.wet == h
        case Cut(tie=t):
            return plan.cut == t
        case Commit():
            return False


def current_step(guide: Guide, plan: Plan) -> Step | None:
    """The step `plan` is on: the first whose action it does not yet show (a commit is never shown). None when every
    step is shown, which a sound guide never reaches before its commit."""
    return next((s for s in guide.steps if not _shown(s.act, plan)), None)


def allowed(guide: Guide, plan: Plan, act: Act) -> bool:
    """True when `act` is the current step's action: while a guide runs, nothing else acts."""
    step = current_step(guide, plan)
    return step is not None and step.act == act


def apply(case: Case, plan: Plan, act: Light | Wet | Cut) -> Plan:
    """`plan` after one pencilled action, by the rules (refused with their codes)."""
    match act:
        case Light(herb=h):
            return light(case, plan, h)
        case Wet(herb=h):
            return wet(case, plan, h)
        case Cut(tie=t):
            return cut(case, plan, t)


def guided_plan(case: Case, guide: Guide) -> Plan:
    """The plan the guide's steps pencil, by the rules (refused with their codes)."""
    plan = start(case)
    for s in guide.steps:
        if not isinstance(s.act, Commit):
            plan = apply(case, plan, s.act)
    return plan


def check_guide(case: Case, guide: Guide) -> tuple[str, ...]:
    """Play `guide` through the rules from nothing pencilled. Failures, at most one, in this order:
    `guide_commit_not_last`, `guide_refused` (the rules refuse a step), `guide_unforgotten` (the commit does not do the
    job). Empty when sound."""
    acts = [s.act for s in guide.steps]
    if any(isinstance(a, Commit) for a in acts[:-1]) or not isinstance(acts[-1], Commit):
        return (GUIDE_COMMIT_NOT_LAST,)
    try:
        plan = guided_plan(case, guide)
    except Refused:
        return (GUIDE_REFUSED,)
    return () if commit(case, plan).kind == "forgotten" else (GUIDE_UNFORGOTTEN,)
