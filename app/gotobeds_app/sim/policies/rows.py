"""What an ending row needs beyond trust, laid over a policy's trust aims (`aims.py`): each way it needs finished has its
finishing piece's beat served, each beat its `when` names is held in the states it allows (a ring it names is left to the policy's renewals), and each way it needs left
unfinished is closed by its patron asking for a keeping. Every overlay is read from the row and the content, so a content
change moves the aims with it."""

from gotobeds_app.engine import EndingType, Visit, When, World, finishing_piece, read_when

from ..branches.placed import LET_GO
from ..branches.trust import best


class UnsteerableRow(ValueError):
    """An ending row needs something no aim of a counter visit can bring."""


def _with_second(world: World, beat: str) -> tuple[Visit, ...]:
    """Visit `beat` and the visit that offers it again, those that are visits."""
    ids = (beat, world.content.second_chance.get(beat))
    return tuple(v for i in ids if i is not None and (v := world.content.visit_by_id.get(i)) is not None)


def _finished(world: World, row: EndingType, aims: dict[str, str]) -> None:
    """Each way `row` needs finished whose finishing piece a visit's outcome writes: that visit, and its second chance,
    served so where its trust aim lets it go, since no trust is earned there either way."""
    for patron in row.finished or (row.patrons if row.kind == "patron" else ()):
        piece = finishing_piece(world, patron)
        learned = None if piece is None else piece.learned
        if not isinstance(learned, When) or learned.beat is None:
            continue
        for visit in _with_second(world, learned.beat):
            outcome = next((s for s in learned.states if s in visit.on_outcome), None)
            if outcome is not None and aims.get(visit.id) == LET_GO[visit.kind]:
                aims[visit.id] = outcome


def _held(world: World, row: EndingType, aims: dict[str, str]) -> None:
    """Each beat `row`'s `when` names, and its second chance, aimed inside the states the `when` allows: the outcome
    among them earning the most trust, else the let-go aim."""
    for condition in () if row.when is None else row.when.conditions:
        if condition.ring is not None:
            continue
        if condition.beat is None:
            raise UnsteerableRow(f"{row.id}: its `when` reads something other than a beat")
        allowed = frozenset(condition.states)
        for visit in _with_second(world, condition.beat):
            if aims.get(visit.id) in allowed:
                continue
            aim = best(visit, allowed)
            if aim not in allowed:
                raise UnsteerableRow(f"{row.id}: no aim keeps {visit.id} in {sorted(allowed)}")
            aims[visit.id] = aim


def _asker(world: World, patron: str, aims: dict[str, str]) -> tuple[str, str] | None:
    """The first of `patron`'s aimed visits with an outcome whose reply records `patron` as asking for a keeping."""
    return next(((v.id, o) for v in world.content.visits if v.villager == patron and v.id in aims
                 for o, r in v.on_outcome.items() if r.asker == patron), None)


def _unfinished(world: World, row: EndingType, aims: dict[str, str]) -> None:
    """Each way `row` needs left unfinished, closed by its patron asking for a keeping where its finishing piece waits
    on their never having asked: the only way to close it that leaves their trust where the mix needs it."""
    for patron in row.unfinished:
        piece = finishing_piece(world, patron)
        learned = None if piece is None else piece.learned
        scene = None if not isinstance(learned, When) or learned.beat is None else world.content.scene_by_id.get(learned.beat)
        when = None if scene is None else read_when(world.content, scene)
        conditions = () if when is None else when.conditions
        asks = _asker(world, patron, aims)
        if asks is None or not any(c.asked == patron and c.states == ("never",) for c in conditions):
            raise UnsteerableRow(f"{row.id}: nothing a policy aims at keeps {patron}'s way unfinished")
        aims[asks[0]] = asks[1]


def row_aims(world: World, row: EndingType, aims: dict[str, str]) -> dict[str, str]:
    """`aims`, the trust aims for `row`'s patrons, with what `row` needs beyond trust laid over them."""
    out = dict(aims)
    _finished(world, row, out)
    _held(world, row, out)
    _unfinished(world, row, out)
    return out
