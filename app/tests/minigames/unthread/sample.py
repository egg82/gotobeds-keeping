"""Releasing cases for the tests, ported from the minigame mock-up's rings. `first_data()` is its guided First (one hour,
the lead silencing the feather); `practice_data()` its two-hour practice ring; `maud()` its nine-charm Maud's keeping,
built directly, and `let_out()` that keeping as an earlier releasing left it; `two_visits_data()` a ring whose charms
belong to one visit each, and `second_visit()` its second releasing."""
import copy
from dataclasses import replace
from typing import Any

from gotobeds_app.minigames.ring.model import Kind
from gotobeds_app.minigames.ring.unthread import Case, Charm, Subject, case_from_data

RULE = "r"


def charm(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "name": ident.title(), "kind": kind, "rule": RULE, **extra}


SHARED = {"grass": charm("grass", "root"), "feather": charm("feather", "free"), "lead": charm("lead", "lead")}

FIRST: dict[str, Any] = {
    "id": "first",
    "charms": [charm("thread", "name", names="supper"), charm("brass", "hold"), SHARED["grass"], SHARED["lead"],
               SHARED["feather"]],
    "subjects": [{"id": "supper", "name": "the harvest supper"}],
    "frees": ["supper"],
    "hours": 1,
    "outcome": "supper_freed",
    "guide": {
        "steps": [
            {"act": {"kind": "take", "charm": "lead"}, "lights": [{"kind": "charm", "id": "lead"}, {"kind": "charm", "id": "feather"}],
             "do": "Pencil the lead token off.", "why": "The feather frees what is named beside it, but the lead is silencing it."},
            {"act": {"kind": "commit"}, "lights": [{"kind": "subject", "id": "supper"}],
             "do": "Unthread it.", "why": "The cord closed up and the feather sits beside the thread now. Unthreading does it for real."},
        ],
        "done": "The supper is freed.",
    },
}

PRACTICE: dict[str, Any] = {
    "id": "practice",
    "charms": [charm("thread", "name", names="day"), charm("brass", "hold"), SHARED["feather"], SHARED["lead"],
               SHARED["grass"]],
    "subjects": [{"id": "day", "name": "the practice day"}],
    "frees": ["day"],
    "hours": 2,
    "outcome": "day_freed",
}


def first_data() -> dict[str, Any]:
    return copy.deepcopy(FIRST)


def practice_data() -> dict[str, Any]:
    return copy.deepcopy(PRACTICE)


def first() -> Case:
    return case_from_data(first_data())


def practice() -> Case:
    return case_from_data(practice_data())


def _c(ident: str, kind: Kind, names: str | None = None) -> Charm:
    return Charm(ident, ident, kind, names, False, RULE)


MAUD_CORD = ("ribbon", "abner", "button", "lead", "feather", "grass", "nail", "mother", "stone")


def maud() -> Case:
    """The mock-up's Maud's keeping as Ebba tied it: free the wedding morning, keep the drowning and the flood."""
    pool = {c.id: c for c in (_c("ribbon", "name", "wed"), _c("abner", "hold"), _c("button", "name", "drown"),
                              _c("lead", "lead"), _c("feather", "free"), _c("grass", "root"), _c("nail", "name", "drown"),
                              _c("mother", "hold"), _c("stone", "name", "flood"))}
    return Case("maud", tuple(pool[i] for i in MAUD_CORD), (Subject("wed", "wed"), Subject("drown", "drown"),
                Subject("flood", "flood")), ("wed",), 3, "wed_freed", None)


def two_visits_data(**extra: Any) -> dict[str, Any]:
    """A ring released a visit at a time: two subjects, each with a name, a hold and a free of its own (`of`), laid
    free-hold-name so the hold must come off, and a brass hold of the whole ring. This releasing frees `a`, so `b`'s
    charms are inert."""
    return {
        "id": "two",
        "charms": [charm("a_name", "name", names="a", of="a"), charm("a_hold", "hold", of="a"), charm("a_free", "free", of="a"),
                   charm("b_name", "name", names="b", of="b"), charm("b_hold", "hold", of="b"), charm("b_free", "free", of="b"),
                   charm("brass", "hold")],
        "subjects": [{"id": "a", "name": "a"}, {"id": "b", "name": "b"}],
        "frees": ["a"], "hours": 1, "outcome": "o", **extra,
    }


def second_visit() -> Case:
    """`two_visits` on its second visit: `a` freed before (its charms gone with it), `b` to free now."""
    return replace(case_from_data(two_visits_data(id="two_second", frees=["a", "b"], settled=["a"], hours=2)), hours=1)


def let_out() -> Case:
    """Maud's keeping after a releasing freed the wedding morning with its lead off: the next one frees the flood too."""
    case = maud()
    return replace(case, id="maud_let_out", charms=tuple(c for c in case.charms if c.id != "lead"), frees=("wed", "flood"),
                   settled=("wed",))


def two_sets() -> Case:
    """Either hold off lets the feather free the thread's subject: two winning charm sets, one charm each."""
    return case_from_data({"id": "two_sets", "charms": [charm("thread", "name", names="d"), charm("brass", "hold"),
                                                        charm("feather", "free"), charm("bit", "hold")],
                           "subjects": [{"id": "d", "name": "D"}], "frees": ["d"], "hours": 1, "outcome": "o"})


def one_set_two_orders() -> Case:
    """Two roots beside the name: both must come off, in either order, so two winning plans take off one charm set."""
    return case_from_data({"id": "orders", "charms": [charm("thread", "name", names="d"), charm("brass", "hold"),
                                                      charm("feather", "free"), charm("grass", "root"),
                                                      charm("sedge", "root")],
                           "subjects": [{"id": "d", "name": "D"}], "frees": ["d"], "hours": 2, "outcome": "o"})
