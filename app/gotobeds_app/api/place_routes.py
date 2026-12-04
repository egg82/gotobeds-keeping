"""A save's place: where its player is reading at the counter (`place_views.py`). Reading it replays nothing past the
save's snapshot; writing it is never a command, so the log's cap and the daily command limit never count it."""

from fastapi import APIRouter

from ..saves.interface import NotFound, Unavailable
from ..saves.places import Place
from .errors import ErrorBody
from .place_views import PlaceBody, PlaceView, place_view, showing_of, start_of
from .routing.replay import ReplayRoute
from .save_views import current
from .session import Account, SaveId, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


@router.get("/saves/{save_id}/place", response_model=PlaceView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_place(save_id: SaveId, account: Account, svc: Svc) -> PlaceView:
    """Where the save's player is reading; the start of the current beat when nothing still applies."""
    if account is None:
        raise NotFound()
    state = current(svc, account, save_id)[1]
    return place_view(svc.places.get(account, save_id), state, svc.world)


@router.post("/saves/{save_id}/place", status_code=204,
             responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def post_place(save_id: SaveId, body: PlaceBody, account: Account, svc: Svc) -> None:
    """Moves the reading on: the line the slip stands at, and whether the days-passed pages are open. The last write
    wins. A place written at another log length than `after` is left as it is, and so is a save whose log has moved
    past `after`: the page's next read takes the newer place."""
    if account is None:
        raise NotFound()
    fields: dict[str, object] = {"index": body.index, "pages": body.pages}
    if svc.places.mark(account, save_id, body.after, fields):
        return
    state = current(svc, account, save_id)[1]
    if state.turn != body.after:
        return
    start = start_of(state).model_dump(mode="json", exclude={"after"})
    svc.places.put(account, save_id, Place(state.turn, showing_of(state, svc.world), {**start, **fields}))


def kept_place(svc: Svc, account: int, save_id: int) -> Place | None:
    """The save's place for a command to carry on from; None when the database cannot say, which starts a new reading."""
    try:
        return svc.places.get(account, save_id)
    except Unavailable:
        return None
