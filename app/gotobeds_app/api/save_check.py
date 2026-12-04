"""`python -m gotobeds_app.api.save_check`: the check that runs before a new build takes traffic (docs/engineering.md,
"The save check"). It does what a read does with each live save, the load and the replay in `save_views`, then builds the
summary and the state view, and writes nothing: the database session is read-only and `current`, which leaves a snapshot,
is never called. It lives beside `save_views` because the saves package may not import the api.

A save a newer release last wrote is counted apart, not judged: this build never reads it. Exits 1 when any other save
fails. One logfmt line per save and a closing one: ids, positions, counts and reason codes, never a payload."""

import logging
import os
import sys
import time
from dataclasses import dataclass

from .. import engine, logs
from ..clock import system
from ..db import saves as rows
from ..db.engine import read_only
from ..saves.interface import NotFound, Unavailable
from ..saves.service import PgSaves
from ..services import Services
from .play_views import state_view
from .save_views import LogRefused, loaded, summary_of

log = logging.getLogger("gotobeds.saves")


@dataclass(frozen=True)
class Verdict:
    outcome: str
    """"ok", "refused" (the rules refuse a command), "unreadable" (a stored command no longer decodes), "error", or
    "newer" (a newer release wrote it: not judged)."""
    position: int | None
    reason: str | None


def judge(svc: Services, listed: rows.Listed) -> Verdict | None:
    """What a read of the save does here; None when it was deleted since it was listed."""
    try:
        stored, state = loaded(svc, listed.account_id, listed.save_id, svc.saves.load(listed.account_id, listed.save_id))
        summary_of(state, svc.world)
        state_view(listed.save_id, state, svc.world, later_save=stored.info.number > 1)
    except NotFound:
        return None
    except Unavailable as unavailable:
        if unavailable.reason == "newer_build":
            return Verdict("newer", None, None)
        return Verdict("error", None, type(unavailable).__name__)
    except LogRefused as refused:
        return Verdict("refused", refused.position, refused.reason)
    except engine.Refused as refused:
        return Verdict("unreadable", None, refused.reason)
    except Exception as ex:
        return Verdict("error", None, type(ex).__name__)
    return Verdict("ok", stored.info.commands, None)


def check(svc: Services, saves: list[rows.Listed], release: int) -> bool:
    """Judges every save a build of `release` may read, logging each; whether all passed."""
    started = time.perf_counter()
    ok = failed = newer = 0
    for listed in saves:
        verdict = Verdict("newer", None, None) if listed.release > release else judge(svc, listed)
        if verdict is None:
            continue
        if verdict.outcome == "newer":
            newer += 1
            continue
        if verdict.outcome == "ok":
            ok += 1
        else:
            failed += 1
        (logs.info if verdict.outcome == "ok" else logs.error)(
            log, "saves.check", save=listed.save_id, position=verdict.position, commands=listed.commands,
            outcome=verdict.outcome, reason=verdict.reason)
    logs.info(log, "saves.check.done", total=ok + failed + newer, ok=ok, failed=failed, newer=newer,
              seconds=time.perf_counter() - started)
    return failed == 0


def main() -> int:
    logs.setup()
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        print("DATABASE_URL is not set", file=sys.stderr)
        return 2
    release = int(os.environ.get("BUILD_RELEASE", "0"))
    if release < 1:
        print("BUILD_RELEASE is not set: every save would count as newer and none would be judged", file=sys.stderr)
        return 2
    db = read_only(url)
    try:
        with db.connect() as conn:
            saves = rows.every(conn)
        return 0 if check(Services(saves=PgSaves(db, system, release)), saves, release) else 1
    finally:
        db.dispose()


if __name__ == "__main__":
    sys.exit(main())
