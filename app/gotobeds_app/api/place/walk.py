"""The walk-through a place keeps open after a played commit (`screens.Worked.walked`). The place stores no text: only
which surface it is and the visit it worked, at the log length after the commit. Reading it, the server checks the
log's last command is that commit and serves the save as it stood before it, from which the page draws the surface's
header and its locked plan as the walk-through drew them. A walk-through the log does not bear out, or whose log
today's rules refuse, is dropped, so the place falls back to where its Back leads."""

from pydantic import BaseModel

from ... import engine
from ...saves.interface import Stored
from ...services import Services
from ..case_routes import UnthreadingView, unthreading_view
from ..play_views import StateView, state_view
from .screens import Worked
from .views import PlaceView

COMMITS = {"diagnosis": ("serve",), "threading": ("thread", "daylight"), "unthreading": ("unthread",), "bottle": ("call_back", "daylight"),
           "forgetting": ("burn", "daylight")}
"""The commands each surface commits with: a bottle's, a knot's or a smoke's is `daylight` over the counter, `call_back`,
`thread` or `burn` over the back room."""


class WalkView(BaseModel):
    """What a walk-through open on top of the place is drawn from."""

    state: StateView
    """The save before the commit: its visit at the counter for a diagnosis, its night's work for a working."""
    unthreading: UnthreadingView | None
    """A releasing's case as its keeping hung before the commit; None for any other surface."""


class KeptPlaceView(PlaceView):
    walk: WalkView | None
    """Present when the top screen is a walk-through the log bears out."""


def walked(view: PlaceView) -> Worked | None:
    top = view.screens[-1] if view.screens else None
    return top if isinstance(top, Worked) and top.walked else None


def kept_place(svc: Services, account: int, save_id: int, view: PlaceView) -> KeptPlaceView:
    """`view` with its walk-through drawn from the log, or without that screen when the log does not bear it out. Only
    then is the whole log loaded, to replay the save to before the commit."""
    top = walked(view)
    walk = None if top is None else _walk(svc, svc.saves.load(account, save_id, whole=True), view, top)
    screens = view.screens if top is None or walk is not None else view.screens[:-1]
    return KeptPlaceView.model_validate({**view.model_dump(), "screens": [s.model_dump() for s in screens], "walk": walk})


def _walk(svc: Services, stored: Stored, view: PlaceView, top: Worked) -> WalkView | None:
    last = stored.tail[-1] if stored.tail else None
    if (last is None or stored.info.commands != view.after or last.kind not in COMMITS[str(top.model_dump()["screen"])]
            or last.payload.get("visit") != top.visit):
        return None
    try:
        before = engine.replay(stored.seed, [engine.from_wire(c.kind, dict(c.payload)) for c in stored.tail[:-1]], svc.world)
    except engine.Refused:
        return None
    state = state_view(stored.info.save_id, before, svc.world, later_save=stored.info.number > 1)
    release = next((w.release for w in state.release_work if w.visit == top.visit), None)
    table = unthreading_view(svc, release, before) if last.kind == "unthread" and release is not None else None
    return WalkView(state=state, unthreading=table)
