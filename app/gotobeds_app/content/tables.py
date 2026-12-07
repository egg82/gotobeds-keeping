"""A diagnosis case's table as the page may see it: the features, the conditions' grimoire marks and the remedies with
what they treat. The case's truth (which marks are real, so which condition) and each remedy's `outcome` id (winning
remedies differ in it, so it can name the answer) are never copied here."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..minigames.diagnosis import Case


@dataclass(frozen=True)
class TableFeature:
    id: str
    name: str
    ring: str | None = None
    """The ring that is the feature's evidence, which the case view shows beside it."""
    family: str | None = None
    """The case family whose last grimoire record is the feature's evidence, which the case view shows under it."""


@dataclass(frozen=True)
class TableCondition:
    id: str
    name: str
    ends: str
    """The grimoire's line for the condition."""
    has: Mapping[str, str]
    """Feature id to what the grimoire says the condition shows: "yes", "no" or "either"."""


@dataclass(frozen=True)
class TableRemedy:
    id: str
    name: str
    treats: tuple[str, ...]
    """Condition ids the grimoire lists this remedy for."""
    did: str | None = None
    """What the shopkeeper writes they did, for a case record; None when the case has no record."""


@dataclass(frozen=True)
class CaseTable:
    id: str
    features: tuple[TableFeature, ...]
    conditions: tuple[TableCondition, ...]
    remedies: tuple[TableRemedy, ...]
    dilemma: bool = False
    """Two conditions stand, both true: the page says no mark chooses between them."""


def table_of(case: Case) -> CaseTable:
    """The public table of `case`."""
    return CaseTable(
        id=case.id,
        features=tuple(TableFeature(f.id, f.name, f.ring, f.family) for f in case.features),
        conditions=tuple(TableCondition(c.id, c.name, c.ends, MappingProxyType(dict(c.has))) for c in case.conditions),
        remedies=tuple(TableRemedy(r.id, r.name, tuple(c for c in case.treats if r.id in case.treats[c]), r.did)
                       for r in case.remedies),
        dilemma=case.dilemma)


def tables_of(cases: Mapping[str, Case]) -> Mapping[str, CaseTable]:
    return MappingProxyType({id: table_of(case) for id, case in cases.items()})
