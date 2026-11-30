"""A diagnosis case's table, read-only: what the grimoire shows, never what is true of the customer."""

from fastapi import APIRouter
from pydantic import BaseModel

from ..saves.interface import NotFound
from .errors import ErrorBody
from .session import Account, Svc

router = APIRouter(prefix="/api", tags=["play"])


class FeatureView(BaseModel):
    id: str
    name: str


class ConditionView(BaseModel):
    id: str
    name: str
    ends: str
    """The grimoire's line for the condition."""
    has: dict[str, str]
    """Feature id to what the grimoire says this condition shows for it: "yes", "no" or "either" ("either" agrees with
    any mark). Names every feature of the case."""


class RemedyView(BaseModel):
    id: str
    name: str
    treats: list[str]
    """Condition ids the grimoire lists this remedy for. A remedy outside the pairing fizzles when served."""


class CaseView(BaseModel):
    """One customer's table as the grimoire gives it. It carries nothing of the customer's truth (their real marks, so
    which condition is real) and no remedy's story `outcome` id: the player works the answer out from the reading."""

    id: str
    features: list[FeatureView]
    conditions: list[ConditionView]
    remedies: list[RemedyView]


@router.get("/cases/{case_id}", response_model=CaseView, responses={404: {"model": ErrorBody}})
def get_case(case_id: str, account: Account, svc: Svc) -> CaseView:
    table = svc.tables.get(case_id)
    if account is None or table is None:
        raise NotFound()
    return CaseView(id=table.id, features=[FeatureView(id=f.id, name=f.name) for f in table.features],
                    conditions=[ConditionView(id=c.id, name=c.name, ends=c.ends, has=dict(c.has)) for c in table.conditions],
                    remedies=[RemedyView(id=r.id, name=r.name, treats=list(r.treats)) for r in table.remedies])
