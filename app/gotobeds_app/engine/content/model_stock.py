"""The stock kinds as frozen values: what a supply brings, an ingredient, a counter remedy, a recipe and a sourcing
(Type Object, as in `model.py`)."""

from dataclasses import dataclass

from ..day import Slot


@dataclass(frozen=True)
class Supply:
    """One way an ingredient reaches the shop. `kind` is `"herb_bed"`, `"event"` (`ref` is a calendar event id),
    `"trade"` or `"forage"` (`ref` is a villager id)."""
    kind: str
    ref: str | None


@dataclass(frozen=True)
class Ingredient:
    """`kept`: under a keeping, so it cannot come inside and front-counter work does nothing to it. `on_hand`: how many
    the shop holds on day one. `icon`: a cut icon's sprite id or None."""
    id: str
    name: str
    supplies: tuple[Supply, ...]
    kept: bool
    """Under a keeping: it cannot come inside, and front-counter work does nothing to it."""
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str


@dataclass(frozen=True)
class CounterRemedy:
    """Something the front counter makes and hands over, as a trade's price or a diagnosis remedy's hand-over."""
    id: str
    name: str
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str
    label: str | None = None
    """Ebba's label for it: what it treats and for whom, shown wherever the remedy is offered; None when she left none."""


@dataclass(frozen=True)
class Recipe:
    """A known remedy the front counter makes: `inputs` (ingredient id, count) pairs in data order, taken from stock,
    for `hours` of the slot, giving one `makes` counter remedy. `unchanged` is the shop's line when an input is kept
    (and nothing is made), or None. Makeable from `known_day`'s `known_slot` onward."""
    id: str
    inputs: tuple[tuple[str, int], ...]
    hours: int
    makes: str
    unchanged: str | None
    known_day: int
    known_slot: Slot
    source: str


@dataclass(frozen=True)
class Sourcing:
    """An afternoon's way of bringing stock in without leaving the shop: on a day its `supply` comes (the herb bed any
    day, a calendar event on the days it holds) it takes `hours`, one of the first `wants` counter remedy the shop holds
    (nothing when `wants` is empty), and puts each `brings` (ingredient id, count) in stock. `name` is display text."""
    id: str
    name: str
    supply: Supply
    hours: int
    brings: tuple[tuple[str, int], ...]
    wants: tuple[str, ...]
    source: str
