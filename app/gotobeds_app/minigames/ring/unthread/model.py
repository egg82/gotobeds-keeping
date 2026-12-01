"""The releasing case, its guide and the player's pencilled plan, as frozen values. The charms and subjects are the ring
threading's own (`..model`), so the same charm always does the same thing; everything the rules act on is an id or a
`kind`, and `name`, `rule` and the guide's lines are display words only."""
from dataclasses import dataclass

from ..model import Charm, Commit, Piece, Subject


@dataclass(frozen=True)
class Take:
    """A guide action: pencil `charm` off the cord."""
    charm: str


@dataclass(frozen=True)
class Step:
    """One guided step: `act` is the only action allowed while it is current; `lights` the pieces it is about; `do`
    says what to do and `why` names the rule that makes it necessary."""
    act: Take | Commit
    lights: tuple[Piece, ...]
    do: str
    why: str


@dataclass(frozen=True)
class Guide:
    """A guided First: its steps in order, the last of them the only `Commit`, and the closing walk-through."""
    steps: tuple[Step, ...]
    walk: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    """One keeping to release from, as it hangs. `charms` are round the cord in order, clockwise from the top, every
    place filled. Each subject's `name` reads as it would inside a sentence ("her nights", "Maud"). `frees` are the
    subjects the releasing is for; every other subject must stay held. `settled` are those of `frees` an earlier
    releasing on the same keeping already freed: freed for good from the start, so they count as met. `hours` is the
    most charms that can come off: each costs an hour of the night's sleep. `outcome` is the authored id of the
    releasing done (the field a commission reads). Build with `case_from_data`."""
    id: str
    charms: tuple[Charm, ...]
    subjects: tuple[Subject, ...]
    frees: tuple[str, ...]
    hours: int
    outcome: str
    guide: Guide | None
    settled: tuple[str, ...] = ()

    def charm(self, charm_id: str) -> Charm:
        return next(c for c in self.charms if c.id == charm_id)

    @property
    def partial(self) -> bool:
        """Some subject stays held once the releasing is done, so the keeping still stands: "like letting out a hem"."""
        return any(s.id not in self.frees for s in self.subjects)


@dataclass(frozen=True)
class Plan:
    """What is pencilled off, in the order taken: the cord closes up behind each one. Free to change until committed.
    Start one with `start(case)`."""
    taken: tuple[str, ...]
