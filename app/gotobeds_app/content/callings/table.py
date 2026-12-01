"""A calling case as the page may see it: its items with their rules, its subjects, its goal, its layers and its guide.
The `outcome` id is never copied here (an outcome id can name the answer); the page reads the bottle live from the
items' rules, as it is shown them."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ...minigames import bottle
from .cases import BottleCalling


@dataclass(frozen=True)
class BottleItem:
    id: str
    name: str
    kind: str
    """"call", "narrow", "turn_back", "gentle", "reach" or "block"."""
    calls: tuple[str, ...]
    """For a `call` or `narrow`, the subject ids it reaches; empty otherwise."""
    ingredient: str | None
    """The stock item a sealed bottle uses up for this layer, or None."""
    rule: str


@dataclass(frozen=True)
class BottleSubject:
    id: str
    name: str
    living: bool
    fen: bool


@dataclass(frozen=True)
class BottleStep:
    act: str
    """"add" (put `item` in as the top layer) or "seal"."""
    item: str | None
    lights: tuple[tuple[str, str], ...]
    """(kind, id) of the pieces the step is about: kind "item" or "subject"."""
    do: str
    why: str


@dataclass(frozen=True)
class BottleTable:
    id: str
    items: tuple[BottleItem, ...]
    subjects: tuple[BottleSubject, ...]
    comes: tuple[str, ...]
    """The goal: exactly these subjects come."""
    gentle: bool
    """The goal: they come gentle (or angry)."""
    layers: int
    """The most layers the bottle takes."""
    steps: tuple[BottleStep, ...]
    """The guide's steps in order; empty for a case with none. With no "seal" step it is a teach: once its layers are in,
    the player plays alone."""
    walk: tuple[str, ...]


def _step(step: bottle.Step) -> BottleStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    if isinstance(step.act, bottle.Add):
        return BottleStep("add", step.act.item, lights, step.do, step.why)
    return BottleStep("seal", None, lights, step.do, step.why)


def bottle_table_of(case: bottle.Case) -> BottleTable:
    guide = case.guide
    return BottleTable(case.id, tuple(BottleItem(i.id, i.name, i.kind, i.calls, i.ingredient, i.rule) for i in case.items),
                       tuple(BottleSubject(s.id, s.name, s.living, s.fen) for s in case.subjects),
                       case.goal.comes, case.goal.gentle, case.layers,
                       () if guide is None else tuple(_step(s) for s in guide.steps), () if guide is None else guide.walk)


def bottle_tables_of(callings: Mapping[str, BottleCalling]) -> Mapping[str, BottleTable]:
    return MappingProxyType({id: bottle_table_of(c.case) for id, c in callings.items()})
