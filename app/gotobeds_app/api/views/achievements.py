"""The jar shelf as the API shows it (`GET /api/achievements`), marking jars seen once the shelf showed them
(`POST /api/achievements/seen`), and keeping what a command earned on the account (docs/decisions/account.md,
"Achievements belong to the account, not the save"). A jar's condition is never served: a locked one shows its title
only, or nothing for a spoiler."""

import logging

from fastapi import APIRouter
from pydantic import BaseModel

from ... import engine, logs
from ...accounts.achievements import Held
from ...accounts.interface import AccountsUnavailable
from ...db import failover, unit
from ...services import Services
from ..errors import ErrorBody
from ..routing.replay import ReplayRoute
from ..session import Account, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["account"])
log = logging.getLogger("gotobeds.achievements")


class AchievementView(BaseModel):
    id: str
    title: str | None
    """Shown whether or not it is earned, except a spoiler's while not earned (None: only dust)."""
    earned: bool
    label: str | None
    """Ebba's label on the jar once it is earned; None while it is not."""
    unseen: bool
    """Earned, and the shelf has not been opened on it since it was lit: the back room's shelf glints while any is."""


class AchievementsView(BaseModel):
    jars: list[AchievementView]
    """Every jar, in content order."""


@router.get("/achievements", response_model=AchievementsView, responses={503: {"model": ErrorBody}})
def get_achievements(account: Account, svc: Svc) -> AchievementsView:
    """The account's jar shelf, across all its saves; a browser with no account has earned none."""
    held = {} if account is None else svc.achievements.earned(account)
    return AchievementsView(jars=[_jar(a, held.get(a.id)) for a in svc.world.content.achievements])


def _jar(a: engine.Achievement, held: Held | None) -> AchievementView:
    if held is None:
        return AchievementView(id=a.id, title=None if a.spoiler else a.title, earned=False, label=None, unseen=False)
    return AchievementView(id=a.id, title=a.title, earned=True, label=a.label, unseen=not held.seen)


class SeenBody(BaseModel):
    ids: list[str]
    """The jars the shelf showed; only these are marked, so one lit since stays unseen."""


@router.post("/achievements/seen", status_code=204, responses={503: {"model": ErrorBody}})
def post_seen(body: SeenBody, account: Account, svc: Svc) -> None:
    """Marks the jars the shelf showed as seen. Without an account there is nothing to mark."""
    if account is not None:
        jars = {a.id for a in svc.world.content.achievements}
        svc.achievements.see(account, [i for i in body.ids if i in jars])


def keep_earned(svc: Services, account: int, state: engine.State) -> None:
    """Keeps on the account every jar `state` has earned. The command is already written, so a failure here is logged
    and not raised: the next command records the same jars again."""
    try:
        svc.achievements.record(account, engine.earned(state, svc.world))
    except AccountsUnavailable as ex:
        if failover.classify(ex) is not None:
            unit.discard()
        logs.warning(log, "achievements.not_kept", account=account, reason="unavailable")
