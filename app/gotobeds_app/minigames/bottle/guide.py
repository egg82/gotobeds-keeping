"""The witch bottle's guided First: a script of steps over the real rules, each allowing exactly one action and saying
why (docs/decisions.md, "Minigames teach by trying, not by text"). The releasing's guide in shape
(`..ring.unthread.guide`), with putting a layer in in place of taking a charm off.

The format, the optional `guide` of a case:
```
{"steps": [{"act":    {"kind": "add", "item": item id} | {"kind": "seal"},
            "lights": [{"kind": "item" | "subject", "id": str}, ...],
            "do": str, "why": str}, ...],
 "walk":  [str, ...]}
```
At least one step and one walk line. A script that ends in a seal is a guided First; one with no seal is a teach: its
layers are guided, then the guide steps back and the player plays alone (the sundew's first fen calling, design ruling
on #99). Whether the script is sound for its case (every layer allowed by the rules, a seal only as the last step, and
that seal calling) is `check_guide`; whether a teach's layers start some winning bottle is the solver's, and both run in
its `check_case`."""
from typing import Any

from ..ring.fields import CaseFormatError, choice, obj, rows, text
from ..ring.rules import Refused
from .model import Add, Case, Guide, Piece, Plan, Seal, Step
from .rules import add, seal, start

ACT_KINDS = ("add", "seal")
PIECE_KINDS = ("item", "subject")

GUIDE_REFUSED = "guide_refused"
GUIDE_SEAL_NOT_LAST = "guide_seal_not_last"
GUIDE_UNCALLED = "guide_uncalled"


def _act(data: Any, w: str, items: list[str]) -> Add | Seal:
    kind = choice(obj(data, w, ("kind",), ("item",)).get("kind"), w + ".kind", ACT_KINDS)
    if kind == "seal":
        obj(data, w, ("kind",))
        return Seal()
    item = text(obj(data, w, ("kind", "item"))["item"], w + ".item")
    if item not in items:
        raise CaseFormatError(w + ".item", "unknown_id")
    return Add(item)


def _piece(data: Any, w: str, items: list[str], subjects: list[str]) -> Piece:
    r = obj(data, w, ("kind", "id"))
    kind = choice(r["kind"], w + ".kind", PIECE_KINDS)
    ident = text(r["id"], w + ".id")
    if ident not in (items if kind == "item" else subjects):
        raise CaseFormatError(w + ".id", "unknown_id")
    return Piece("item" if kind == "item" else "subject", ident)


def _step(data: Any, w: str, items: list[str], subjects: list[str]) -> Step:
    r = obj(data, w, ("act", "lights", "do", "why"))
    lights = tuple(_piece(p, f"{w}.lights[{i}]", items, subjects) for i, p in enumerate(rows(r["lights"], w + ".lights")))
    return Step(_act(r["act"], w + ".act", items), lights, text(r["do"], w + ".do"), text(r["why"], w + ".why"))


def guide_from_data(data: Any, items: list[str], subjects: list[str]) -> Guide:
    """The `Guide` that `data` describes (paths under `guide`), or `CaseFormatError`."""
    r = obj(data, "guide", ("steps", "walk"))
    steps = rows(r["steps"], "guide.steps")
    walk = rows(r["walk"], "guide.walk")
    if not steps:
        raise CaseFormatError("guide.steps", "too_few")
    if not walk:
        raise CaseFormatError("guide.walk", "too_few")
    return Guide(tuple(_step(s, f"guide.steps[{i}]", items, subjects) for i, s in enumerate(steps)),
                 tuple(text(x, f"guide.walk[{i}]") for i, x in enumerate(walk)))


def is_teach(guide: Guide) -> bool:
    """The guide has no seal: once its layers are in, the player plays alone."""
    return not isinstance(guide.steps[-1].act, Seal)


def current_step(guide: Guide, plan: Plan) -> Step | None:
    """The step `plan` is on: the first layer it does not have at that height, else the seal. None once a teach's
    layers are all in: the guide has stepped back."""
    for i, step in enumerate(guide.steps):
        if not isinstance(step.act, Add) or i >= len(plan.layers) or plan.layers[i] != step.act.item:
            return step
    return None


def allowed(guide: Guide, plan: Plan, act: Add | Seal) -> bool:
    """True when `act` is the current step's action: while a guide runs, nothing else acts. Anything is, once it has
    stepped back."""
    step = current_step(guide, plan)
    return step is None or step.act == act


def check_guide(case: Case, guide: Guide) -> tuple[str, ...]:
    """Play `guide` through the rules from an empty bottle. Failures, at most one, in this order:
    `guide_seal_not_last` (a seal before the last step), `guide_refused` (the rules refuse a layer), `guide_uncalled`
    (the seal does not call). Empty when sound."""
    acts = [s.act for s in guide.steps]
    if any(isinstance(a, Seal) for a in acts[:-1]):
        return (GUIDE_SEAL_NOT_LAST,)
    plan = start(case)
    for act in acts if is_teach(guide) else acts[:-1]:
        assert isinstance(act, Add)
        try:
            plan = add(case, plan, act.item)
        except Refused:
            return (GUIDE_REFUSED,)
    if is_teach(guide):
        return ()
    return () if seal(case, plan).kind == "called" else (GUIDE_UNCALLED,)
