"""A save's place: where its player is reading at the counter (`views.py`). Reading it replays nothing past the
save's snapshot; writing it is never a command, so the log's cap and the daily command limit never count it."""

from fastapi import APIRouter

from ...saves.interface import NotFound, Place
from ..errors import ErrorBody
from .views import PlaceBody, place_view, showing_of, start_of
from .walk import KeptPlaceView, kept_place
from ..routing.replay import ReplayRoute
from ..save_views import current
from ..session import Account, SaveId, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


@router.get("/saves/{save_id}/place", response_model=KeptPlaceView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_place(save_id: SaveId, account: Account, svc: Svc) -> KeptPlaceView:
    """Where the save's player is reading, with what an open walk-through is drawn from; the start of the current beat
    when nothing still applies."""
    if account is None:
        raise NotFound()
    stored, state = current(svc, account, save_id)
    return kept_place(svc, account, save_id, place_view(save_id, stored.place, state, svc.world))


@router.post("/saves/{save_id}/place", status_code=204,
             responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def post_place(save_id: SaveId, body: PlaceBody, account: Account, svc: Svc) -> None:
    """Moves the reading on: the line the slip stands at, whether the days-passed pages are open, and the screens open
    over the counter. The last write wins. A place written at another log length than `after` is left as it is, and so is a save whose log has moved
    past `after`: the page's next read takes the newer place."""
    if account is None:
        raise NotFound()
    fields: dict[str, object] = {"index": body.index, "pages": body.pages, **body.model_dump(mode="json", include={"screens"})}
    if svc.places.mark(account, save_id, body.after, fields):
        return
    state = current(svc, account, save_id)[1]
    if state.turn != body.after:
        return
    start = start_of(state).model_dump(mode="json", exclude={"after"})
    svc.places.put(account, save_id, Place(state.turn, showing_of(state, svc.world), {**start, **fields}))
