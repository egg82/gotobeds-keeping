"""The witch bottle case, its guide and the player's pencilled bottle, as frozen values. Everything the rules act on is an
id or a `kind`; `name`, `rule` and the guide's lines are display words and nothing matches on them
(docs/decisions/principles.md, "Behaviour keys on fields, never on words")."""
from dataclasses import dataclass
from typing import Literal

Kind = Literal["call", "narrow", "turn_back", "gentle", "reach", "block"]
KINDS: tuple[str, ...] = ("call", "narrow", "turn_back", "gentle", "reach", "block")
NAMING: tuple[str, ...] = ("call", "narrow")
"""The kinds that name who they reach (`Item.calls`)."""
SUBJECT_KINDS: tuple[str, ...] = ("harm", "villager", "animal", "thing")
"""What a subject is. A daylight form's goal is only ever a harm (docs/decisions/workings.md, "Every working has an
everyday form at the counter")."""


@dataclass(frozen=True)
class Subject:
    """Someone or something a call can reach. `living`: a mirror turns them back. `fen`: taken past the third post, so a
    call reaches them only through a `reach` layer (the sundew)."""
    id: str
    name: str
    living: bool
    fen: bool
    kind: str = "thing"
    """One of `SUBJECT_KINDS`; "thing" when the case does not say."""


@dataclass(frozen=True)
class Item:
    """One thing that can go in the bottle as a layer, acting on the layer beneath it. `kind`: `call` calls `calls`,
    angry, in place of any call beneath; `narrow` makes the call beneath reach only `calls`; `turn_back` turns back the
    living in the call beneath; `gentle` makes the call beneath come gentle; `reach` lets a call above it reach the fen;
    `block` blocks the layer directly beneath, so it reads as the one under that. `calls` is set only for `call` and
    `narrow`. `ingredient` is the stock item a sealed bottle uses up for this layer, or None; the engine holds stock, the
    rules never read it. `rule` is the item's one shown line."""
    id: str
    name: str
    kind: Kind
    calls: tuple[str, ...]
    ingredient: str | None
    rule: str


@dataclass(frozen=True)
class Goal:
    """What the calling is for: exactly the subjects `comes`, gentle or not as `gentle` says."""
    comes: tuple[str, ...]
    gentle: bool


@dataclass(frozen=True)
class Add:
    """A guide action: put `item` in as the top layer."""
    item: str


@dataclass(frozen=True)
class Seal:
    """A guide action: seal the bottle."""


@dataclass(frozen=True)
class Piece:
    """A piece a guide step is about: `kind` is `item` or `subject`."""
    kind: Literal["item", "subject"]
    id: str


@dataclass(frozen=True)
class Step:
    """One guided step: `act` is the only action allowed while it is current; `lights` the pieces it is about; `do`
    says what to do and `why` names the rule that makes it necessary."""
    act: Add | Seal
    lights: tuple[Piece, ...]
    do: str
    why: str


@dataclass(frozen=True)
class Guide:
    """A guided First: its steps in order, the last of them the only `Seal`, and the one line it ends on."""
    steps: tuple[Step, ...]
    done: str


@dataclass(frozen=True)
class Side:
    """A worse bottle the everyday case accepts: one that catches the goal and `subject` too, in the goal's mood, sealed with
    `outcome` (docs/decisions/workings.md, "A working may win with a side effect")."""
    subject: str
    outcome: str


@dataclass(frozen=True)
class Case:
    """One calling back. `items` are offered, each usable once; `layers` is the most the bottle takes, which the solver
    holds to the fewest a calling needs, so a wasted layer leaves the bottle short. `outcome` is the authored id of the
    calling done (the field a commission reads). What sealing it costs the worker is the engine's (Costs). Build with
    `case_from_data`."""
    id: str
    items: tuple[Item, ...]
    subjects: tuple[Subject, ...]
    goal: Goal
    layers: int
    outcome: str
    guide: Guide | None
    laid: tuple[str, ...] = ()
    """Item ids already in the bottle when it opens, bottom first: someone's attempt the player repairs and cannot take
    out. They count toward `layers`, and the solver's bottles and winners begin with them; `guide` steps and the
    solver's `fewest_layers` count only the layers added on top."""
    side: Side | None = None
    """The side the case may be sealed with, or None: then only the goal answers."""

    def item(self, item_id: str) -> Item:
        return next(i for i in self.items if i.id == item_id)

    def subject(self, subject_id: str) -> Subject:
        return next(s for s in self.subjects if s.id == subject_id)


@dataclass(frozen=True)
class Plan:
    """The layers pencilled in, bottom first. Free to change until sealed. Start one with `start(case)`."""
    layers: tuple[str, ...]
