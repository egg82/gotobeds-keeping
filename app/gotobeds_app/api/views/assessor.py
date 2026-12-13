"""The Assessor as the play routes show it (`engine/marsh/assessor.py`): where he stands, what his last visit did, what
the next will do, and what that means for the recipe book and the back room, so every consequence is seen coming."""

from pydantic import BaseModel

from ... import engine
from ...engine.marsh.written import item_fills, item_lines, written
from ..day_views import DayView, day_at, unmet_for
from ..line_views import LineView, line_view
from .days.jump import jump_days


class StageView(BaseModel):
    id: str
    """The stage's content id: what the page keys on."""
    name: str
    """What a visit at this stage does, said after "Cobb", naming the item it would take once the weighing wrote one:
    display text only."""
    label: str
    """One or two plain words for the stage, for the day strip's chalk line: display text only."""
    level: int
    """The fewest steps up the ladder it needs."""
    book_away_days: int
    seal_nights: int


class SignView(BaseModel):
    """A sign that the village is turning, shown beside the church door's chalk."""

    id: str
    label: str
    """A few words for beside the chalk: display text only."""
    line: LineView
    """The sign in full."""


class VisitView(BaseModel):
    on: DayView
    stage: str | None
    """The stage he read the door at; None when the visit did nothing."""
    lines: list[LineView]
    """What he said, from his stage's scene; empty when the visit did nothing."""
    news: bool
    """The visit fell on a day nobody played and today is the first played day since: the page shows it on the plaque."""


class NextVisitView(BaseModel):
    on: DayView
    known: bool
    """Every reading before it is chalked, so `stage` is what it will be."""
    stage: str | None
    if_stuck: str | None
    """The stage it brings if the next reading sticks; equal to `stage` once known."""
    if_moving: str | None
    """The stage it brings if the next reading moves; equal to `stage` once known."""


class SealView(BaseModel):
    first: DayView
    """The first sealed night, today's or later."""
    until: DayView
    """The first night after it that is open again."""


class CountView(BaseModel):
    """Cobb's count of the Saltcote children kept in the shallows (`engine/marsh/saltcote.py`), from the day he takes
    it; it does not change after."""

    on: DayView
    """The day he counted."""
    children: int
    always: int
    """What the count has always read: when `children` differs, the page says it as a change."""
    news: bool
    """He counted on a day nobody played and today is the first played day since: the page shows it on the plaque."""


class AssessorView(BaseModel):
    """Cobb, the county's inspector of remedies, who reads the church door each week."""

    unmet_name: str | None
    """What the page calls him in its lines until the shopkeeper has met him (the scene that introduces him is seen); None once it
    has, when it says Cobb."""
    level: int
    """Steps up his ladder as the door stands today: each stuck reading one up, each moving one one down."""
    stage: str | None
    """The stage that level reaches; None below the first."""
    stages: list[StageView]
    """His ladder, lowest first."""
    last_visit: VisitView | None
    next_visit: NextVisitView | None
    book_back: DayView | None
    """The day Ebba's recipe book comes back from the county while it is away; only recipes known by heart are made
    till then."""
    sealed: SealView | None
    """The back room's seal that holds tonight or comes later; None when no sealed night is known."""
    warning: list[LineView]
    """Wat's warning, on the last played day before a visit at the stage he warns of or higher, when he gives it; empty
    otherwise."""
    signs: list[SignView]
    """The village's signs of turning at today's stage, in content order."""
    count: CountView | None
    """The Saltcote count once he has taken it; None before, or when nobody counts."""


def _day(state: engine.State, world: engine.World, day: int) -> DayView:
    return day_at(state, world, day)


def _scene_lines(state: engine.State, world: engine.World, scene_id: str) -> list[LineView]:
    scene = next(s for s in world.content.scenes if s.id == scene_id)
    fills = item_fills(state, world, scene_id, False)
    return [line_view(world.content, ln, state, fills) for ln in item_lines(state, world, scene_id, scene.lines, False)]


def _named(state: engine.State, world: engine.World, stage: engine.Stage) -> str | None:
    """The item a stage that takes would take: while the weighing it cites is at the counter, the one it is writing."""
    law = world.content.assessor
    cited = next((s for s in law.stages if s.id == stage.cites), None) if law is not None else None
    if cited is not None and engine.counter(state, world) == cited.scene:
        return written(state, world, cited, True)
    return written(state, world, stage, False)


def _name(state: engine.State, world: engine.World, stage: engine.Stage) -> str:
    item = _named(state, world, stage) if stage.takes_name is not None else None
    said = next((i.said for i in world.content.ingredients if i.id == item and i.said), None)
    return stage.name if said is None or stage.takes_name is None else stage.takes_name.replace("{item}", said)


def _played(world: engine.World, day: int) -> bool:
    return any(d.day == day for d in world.content.days.played)


def _news(world: engine.World, day: int, today: int) -> bool:
    """Something on unplayed `day` is first seen on played `today`."""
    return (not _played(world, day) and _played(world, today)
            and not any(day < d.day < today for d in world.content.days.played))


def _last(state: engine.State, world: engine.World) -> VisitView | None:
    call = engine.last_call(state, world)
    if call is None:
        return None
    news = call.stage is None and _news(world, call.day, state.day)
    lines = [] if call.stage is None else _scene_lines(state, world, call.stage.scene)
    return VisitView(on=_day(state, world, call.day), stage=None if call.stage is None else call.stage.id, lines=lines,
                     news=news)


def _next(state: engine.State, world: engine.World, nxt: engine.Upcoming | None) -> NextVisitView | None:
    if nxt is None:
        return None

    def sid(stage: engine.Stage | None) -> str | None:
        return None if stage is None else stage.id
    return NextVisitView(on=_day(state, world, nxt.day), known=nxt.known, stage=sid(nxt.stage), if_stuck=sid(nxt.if_stuck),
                         if_moving=sid(nxt.if_moving))


def _seal(state: engine.State, world: engine.World) -> SealView | None:
    first = min((d for d in engine.sealed_nights(state, world) if d >= state.day), default=None)
    until = None if first is None else engine.sealed_until(state, world, first)
    return None if first is None or until is None else SealView(first=_day(state, world, first), until=_day(state, world, until))


def _warning(state: engine.State, world: engine.World, law: engine.Assessor, nxt: engine.Upcoming | None) -> list[LineView]:
    if law.warning is None or nxt is None or not nxt.known or not engine.warns_of(world, nxt.stage) or not engine.eve_of(world, state.day, nxt.day):
        return []
    scene = next(s for s in world.content.scenes if s.id == law.warning)
    return _scene_lines(state, world, scene.id) if engine.holds(state, world, scene.when) else []


def _count(state: engine.State, world: engine.World) -> CountView | None:
    law, children = world.content.saltcote, engine.saltcote_counted(state, world)
    if law is None or children is None:
        return None
    return CountView(on=_day(state, world, law.day), children=children, always=law.always, news=_news(world, law.day, state.day))


def assessor_view(state: engine.State, world: engine.World) -> AssessorView | None:
    law = world.content.assessor
    if law is None or world.calendar.water is None:
        return None
    level, now = engine.level_now(state, world), engine.stage_now(state, world)
    nxt = engine.next_call(state, world)
    nxt = None if nxt is not None and nxt.day in jump_days(state, world) else nxt
    back = engine.book_back(state, world, state.day)
    reached = {s.id for s in law.stages if level >= s.level}
    unmet = unmet_for(state, world)
    return AssessorView(
        unmet_name=None if unmet is None else unmet.name, level=level, stage=None if now is None else now.id,
        stages=[StageView(id=s.id, name=_name(state, world, s), label=s.label, level=s.level, book_away_days=s.book_away_days, seal_nights=s.seal_nights)
                for s in law.stages],
        last_visit=_last(state, world), next_visit=_next(state, world, nxt),
        book_back=None if back is None else _day(state, world, back), sealed=_seal(state, world),
        warning=_warning(state, world, law, nxt),
        signs=[SignView(id=g.id, label=g.label, line=line_view(world.content, g.line, state))
               for g in law.signs if g.start in reached],
        count=_count(state, world))
