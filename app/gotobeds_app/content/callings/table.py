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
    """The guide's steps in order, ending in the seal; empty for a case with none."""
    done: str
    everyday: bool = False
    """An everyday bottle, made up at the counter in a crock; False for a calling back."""
    laid: tuple[str, ...] = ()
    """The item ids already in the bottle when it opens, bottom first; the player cannot take them out. They are part of
    `layers`, and the guide's steps are for the layers on top of them."""


def _step(step: bottle.Step) -> BottleStep:
    lights = tuple((p.kind, p.id) for p in step.lights)
    if isinstance(step.act, bottle.Add):
        return BottleStep("add", step.act.item, lights, step.do, step.why)
    return BottleStep("seal", None, lights, step.do, step.why)


def bottle_table_of(case: bottle.Case, everyday: bool = False) -> BottleTable:
    guide = case.guide if case.guide is not None else bottle.walk(case, everyday)
    return BottleTable(case.id, tuple(BottleItem(i.id, i.name, i.kind, i.calls, i.ingredient, i.rule) for i in case.items),
                       tuple(BottleSubject(s.id, s.name, s.living, s.fen) for s in case.subjects),
                       case.goal.comes, case.goal.gentle, case.layers,
                       () if guide is None else tuple(_step(s) for s in guide.steps), "" if guide is None else guide.done,
                       everyday, case.laid)


def bottle_tables_of(callings: Mapping[str, BottleCalling]) -> Mapping[str, BottleTable]:
    return MappingProxyType({id: bottle_table_of(c.case, c.everyday) for id, c in callings.items()})
