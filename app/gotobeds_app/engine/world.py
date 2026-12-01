"""What a save is played against: the calendar, the content, its diagnosis cases and its ring threading cases, as one
immutable value passed to `new_game`, `apply`, `replay` and `preview_wait`. The engine holds none of it itself.

The engine imports no minigame: a case reaches it as a `Diagnosis` or a `Keeping`, which the app's content package
builds from the minigame's case and rules."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol

from .calendar import Calendar
from .content import Content, Days

NO_CONTENT = Content((), (), (), (), (), (), Days((), ()), ())
"""Content with nothing in it: no played days, so every slot holds no beats."""


class Diagnosis(Protocol):
    def serve(self, condition: str, remedy: str) -> str:
        """The `outcome` id of `remedy` when the player commits `condition` and `remedy` (cured or worsened alike). Raises
        `Refused` with the minigame's code for a bad step (`unknown_condition`, `unknown_remedy`), or `fizzled` when the
        grimoire does not list that remedy for that condition. Pure: the same arguments always give the same answer."""
        ...


class Keeping(Protocol):
    def tie(self, charms: tuple[str, ...]) -> str:
        """The `outcome` id of the ring threaded with `charms[i]` at place i, tied off. Raises `Refused` with the
        minigame's code for a bad step (`unknown_charm`, `bad_place` for more charms than places, `charm_used`,
        `incomplete_plan` for fewer), or `slack` when the ring does not hold. Pure."""
        ...


@dataclass(frozen=True)
class World:
    calendar: Calendar
    content: Content = NO_CONTENT
    cases: Mapping[str, Diagnosis] = field(default_factory=dict[str, Diagnosis])
    """Diagnosis case id to case; every `Visit.case` in `content` is a key (the content checks guarantee it)."""
    keepings: Mapping[str, Keeping] = field(default_factory=dict[str, Keeping])
    """Ring threading case id to case; every `Ring.threading` in `content` is a key (the content checks guarantee it)."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "cases", MappingProxyType(dict(self.cases)))
        object.__setattr__(self, "keepings", MappingProxyType(dict(self.keepings)))
