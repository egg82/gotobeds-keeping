"""The jar shelf as the API shows it (`GET /api/achievements`), and keeping what a command earned on the account
(docs/decisions.md, "Achievements belong to the account, not the save"). A jar's condition is never served: a locked one
shows its title only."""

import logging

from fastapi import APIRouter
from pydantic import BaseModel

from ... import engine, logs
from ...accounts.interface import AccountsUnavailable
from ...db import failover, unit
from ...services import Services
from ..errors import ErrorBody
from ..replay import ReplayRoute
from ..session import Account, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["account"])
log = logging.getLogger("gotobeds.achievements")


class AchievementView(BaseModel):
    id: str
    title: str
    """Shown whether or not it is earned."""
    earned: bool
    label: str | None
    """Ebba's label on the jar once it is earned; None while it is not."""


class AchievementsView(BaseModel):
    jars: list[AchievementView]
    """Every jar, in content order."""


@router.get("/achievements", response_model=AchievementsView, responses={503: {"model": ErrorBody}})
def get_achievements(account: Account, svc: Svc) -> AchievementsView:
    """The account's jar shelf, across all its saves; a browser with no account has earned none."""
    held: set[str] = set() if account is None else set(svc.achievements.earned(account))
    return AchievementsView(jars=[AchievementView(id=a.id, title=a.title, earned=a.id in held, label=a.label if a.id in held else None)
                           for a in svc.world.content.achievements])


def keep_earned(svc: Services, account: int, state: engine.State) -> None:
    """Keeps on the account every jar `state` has earned. The command is already written, so a failure here is logged
    and not raised: the next command records the same jars again."""
    try:
        svc.achievements.record(account, engine.earned(state, svc.world))
    except AccountsUnavailable as ex:
        if failover.classify(ex) is not None:
            unit.discard()
        logs.warning(log, "achievements.not_kept", account=account)
