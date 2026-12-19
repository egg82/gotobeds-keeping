"""The forgetting case, its guide and the player's pencilled plan, as frozen values. Everything the rules act on is an id
or a `kind`; `short`, `memory`, `rule` and the guide's lines are display words and nothing matches on them
(docs/decisions/principles.md, "Behaviour keys on fields, never on words")."""
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from . import layout

Kind = Literal["reed", "myrtle", "moss"]
KINDS: tuple[str, ...] = ("reed", "myrtle", "moss")
BURNABLE: tuple[str, ...] = ("reed", "myrtle")
"""The kinds fire can catch: moss never burns."""

Verdict = Literal["done", "wish_kept", "wish_lost"]
VERDICTS: tuple[str, ...] = ("done", "wish_kept", "wish_lost")
HerbsFrom = Literal["shop", "asker"]
HERBS_FROM: tuple[str, ...] = ("shop", "asker")


@dataclass(frozen=True)
class Herb:
    """One herb in the bundle, holding one memory or, in a smoke, one effect. `kind`: `reed` burns and passes fire along every tie; `myrtle` burns
    one way, catching only from `catches_from` (None: from nothing, so only by hand) and passing only to `passes_to` (None: to nothing); `moss` never burns.
    `short` is its label on the bundle ("Door"); `memory` what it holds, as it reads inside a sentence ("barring the
    door"), set on every herb that can burn in a forgetting, since each one burnt costs the worker a memory of their own;
    `effect` what its smoke does, as it reads after "smoke" ("sweetens the air"), set instead of `memory` on every herb that
    can burn in a smoke (`Case.smoke`); `icon` the id of the icon sheet's picture it is drawn with, None for its kind's; `rule` is its one shown line; `at` where its card sits on the hearth (`layout.py`: `x` a percentage of the bundle's width, `y`
    in em from its top); `ingredient` the herb-bed ingredient binding it into the bundle spends (None: a herb nothing in stock
    pays for, such as reed or rue)."""
    id: str
    short: str
    memory: str | None
    effect: str | None
    icon: str | None
    kind: Kind
    catches_from: str | None
    passes_to: str | None
    rule: str
    at: tuple[float, float]
    ingredient: str | None


@dataclass(frozen=True)
class Tie:
    """A black thread binding two herbs: fire crosses it unless it is cut."""
    id: str
    herbs: tuple[str, str]


@dataclass(frozen=True)
class Light:
    """A guide action: light `herb`."""
    herb: str


@dataclass(frozen=True)
class Wet:
    """A guide action: wet `herb`, so it will not catch."""
    herb: str


@dataclass(frozen=True)
class Cut:
    """A guide action: cut `tie`, so fire cannot cross it."""
    tie: str


@dataclass(frozen=True)
class Commit:
    """A guide action: light the bundle for real."""


@dataclass(frozen=True)
class Piece:
    """A piece a guide step is about: `kind` is `herb` or `tie`."""
    kind: Literal["herb", "tie"]
    id: str


@dataclass(frozen=True)
class Step:
    """One guided step: `act` is the only action allowed while it is current; `lights` the pieces it is about; `do`
    says what to do and `why` names the rule that makes it necessary."""
    act: Light | Wet | Cut | Commit
    lights: tuple[Piece, ...]
    do: str
    why: str


@dataclass(frozen=True)
class Guide:
    """A guided First: its steps in order, the last of them the only `Commit`, and the one line it ends on."""
    steps: tuple[Step, ...]
    done: str


@dataclass(frozen=True)
class Case:
    """One bundle to burn. `burn` are the herbs whose memories the forgetting is for; `spare` those that must not burn;
    `wish`, when set, a herb the asker would rather keep, which the forgetting may take or leave. `outcomes[verdict]`
    is the authored `outcome` id of a forgetting done: `done` without a wish, `wish_kept` and `wish_lost` with one.
    `herbs_from` is who supplies the herbs: `shop` (binding spends the herb bed) or `asker` (they bring the bundle).
    What it costs the worker is the engine's (Costs): a memory for each herb burnt. Build with `case_from_data`."""
    id: str
    herbs: tuple[Herb, ...]
    ties: tuple[Tie, ...]
    burn: tuple[str, ...]
    spare: tuple[str, ...]
    wish: str | None
    outcomes: Mapping[str, str]
    guide: Guide | None
    herbs_from: HerbsFrom = "shop"
    named: str | None = None
    """What a promise to forget it says after "forgetting" ("her brother"); None for a case no reply owes."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcomes", MappingProxyType(dict(self.outcomes)))

    def herb(self, herb_id: str) -> Herb:
        return next(h for h in self.herbs if h.id == herb_id)

    @property
    def smoke(self) -> bool:
        """The bundle is a smoke: its herbs hold effects, no memories (`parse.py`), so burning costs the worker nothing."""
        return any(h.effect is not None for h in self.herbs)

    @property
    def binds(self) -> tuple[str, ...]:
        """The `ingredient` of each herb that names one, in herb order: what binding the bundle spends. None when the
        asker brings the herbs."""
        if self.herbs_from == "asker":
            return ()
        return tuple(h.ingredient for h in self.herbs if h.ingredient is not None)

    @property
    def height(self) -> float:
        """The bundle's height in em on the hearth: down to the lowest card's bottom."""
        return layout.height([h.at for h in self.herbs])


@dataclass(frozen=True)
class Plan:
    """What is pencilled: the herb to light, the one herb wetted and the one tie cut, each None while unset. Free to
    change until committed. Start one with `start(case)`."""
    light: str | None
    wet: str | None
    cut: str | None
