"""Every promise the content can make is named on its wall note by what content calls it: the remedy's name, or the ring's
(`LedgerView.ring`). A forgetting's case has no name, so those are held by case id and the held set may only shrink."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import LedgerView, ledger_entry
from gotobeds_app.api.views.wall.let_go import let_go_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
KINDS = ("hands_over", "works", "releases", "calls", "forgets")
HELD_UNNAMED = {"forgets": {"hob_moss_gone", "ivy_husband", "lettice_brother", "tom_bryony", "wilf_agnes", "wilf_agnes_dare"}}


def promises(world: engine.World) -> list[tuple[str, str, str, str]]:
    """(visit, outcome, kind, case) for every reply of every visit that owes something."""
    return [(v.id, k, kind, getattr(r, kind)) for v in world.content.visits for k, r in v.on_outcome.items() for kind in KINDS
            if getattr(r, kind) is not None]


def card(world: engine.World, visit: str, outcome: str, kind: str, case: str) -> LedgerView:
    owed = engine.Open(visit, 400, outcome=outcome, **{"owes" if kind == "hands_over" else kind: case})
    reply = next(v for v in world.content.visits if v.id == visit).on_outcome[outcome]
    if kind == "hands_over":
        owed = replace(owed, owes=reply.hands_over)
    state = replace(engine.new_game(1, world), day=390, slot=engine.Slot.MORNING, stock=(), ledger=(owed,))
    return ledger_entry(state, world, visit, owed.due)


def unnamed(world: engine.World) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for visit, outcome, kind, case in promises(world):
        view = card(world, visit, outcome, kind, case)
        if (view.owes.name if kind == "hands_over" and view.owes else view.ring) is None:
            out.setdefault(kind, set()).add(case)
    return out


def test_every_promise_is_named_on_its_card_but_the_held_ones() -> None:
    assert len(promises(WORLD)) > 80
    assert unnamed(WORLD) == HELD_UNNAMED


def test_a_planted_unnamed_ring_is_caught() -> None:
    rings = tuple(r for r in WORLD.content.rings if r.id != "moss")
    planted = replace(WORLD, content=replace(WORLD.content, rings=rings))
    assert unnamed(planted)["calls"] == {"hob_moss"}


def test_the_letting_go_sheet_names_what_was_promised() -> None:
    owed = engine.Open("hob_moss", 400, outcome="hob_moss_owed", calls="hob_moss")
    state = replace(engine.new_game(1, WORLD), day=390, slot=engine.Slot.MORNING, stock=(), ledger=(owed,))
    view = let_go_view(state, WORLD, "hob_moss", promised_only=True)
    assert view is not None and view.promise == "Moss, Hob's dog"
