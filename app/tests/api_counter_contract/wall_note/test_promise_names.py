"""Every promise the content can make has its words (`LedgerView.promise`): a remedy's or ring's name, or a verb and the thing
(a ring's `in_sentence` where its name begins with "The", a forgetting case's `named`)."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import LedgerView, ledger_entry
from gotobeds_app.api.views.wall.let_go import let_go_view
from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.services import shipped

WORLD = shipped().world()
KINDS = ("hands_over", "works", "releases", "calls", "forgets")


def promises(world: engine.World) -> list[tuple[str, str, str, str]]:
    """(visit, outcome, kind, case) for every reply of every visit that owes something."""
    return [(v.id, k, kind, getattr(r, kind)) for v in world.content.visits for k, r in v.on_outcome.items() for kind in KINDS
            if getattr(r, kind) is not None]


def card(world: engine.World, visit: str, outcome: str, kind: str, case: str) -> LedgerView:
    owed = replace(engine.Open(visit, 400, outcome=outcome), **{"owes" if kind == "hands_over" else kind: case})
    state = replace(engine.new_game(1, world), day=390, slot=engine.Slot.MORNING, stock=(), ledger=(owed,))
    return ledger_entry(state, world, visit, owed.due)


def unworded(world: engine.World) -> dict[str, set[str]]:
    """The promises with no words, by kind."""
    out: dict[str, set[str]] = {}
    for visit, outcome, kind, case in promises(world):
        if card(world, visit, outcome, kind, case).promise is None:
            out.setdefault(kind, set()).add(case)
    return out


def unspoken(world: engine.World) -> set[str]:
    """The rings whose name begins with "The" and that have no in-sentence form."""
    return {r.id for r in world.content.rings if r.name.startswith("The") and r.in_sentence is None}


def test_every_promise_has_its_words() -> None:
    assert len(promises(WORLD)) > 80
    assert unworded(WORLD) == {}


def test_no_ring_named_with_the_lacks_its_in_sentence_form() -> None:
    assert any(r.name.startswith("The") for r in WORLD.content.rings)
    assert unspoken(WORLD) == set()


def test_a_planted_forgetting_with_no_name_is_caught() -> None:
    real = WORLD.forgettings["lettice_brother"]
    assert isinstance(real, HearthForgetting)
    nameless = HearthForgetting(replace(real.case, named=None))
    planted = replace(WORLD, forgettings={**WORLD.forgettings, "lettice_brother": nameless})
    assert unworded(planted) == {"forgets": {"lettice_brother"}}


def test_a_planted_ring_with_the_and_no_in_sentence_form_is_caught() -> None:
    rings = tuple(replace(r, in_sentence=None) if r.id == "church_bell" else r for r in WORLD.content.rings)
    assert unspoken(replace(WORLD, content=replace(WORLD.content, rings=rings))) == {"church_bell"}


def test_the_words_read_as_the_pattern() -> None:
    said = {p.phrase for v, o, kind, case in promises(WORLD) if (p := card(WORLD, v, o, kind, case).promise) is not None}
    assert {"calling back the church bell", "calling back Moss, Hob's dog", "releasing the miller's girl's keeping",
            "forgetting the months her husband was kept", "Kit's keeping", "Camphor ointment"} <= said


def test_a_releasing_that_lets_out_part_of_a_keeping_never_names_the_whole() -> None:
    owed = {case: p.phrase for v, o, kind, case in promises(WORLD)
            if kind == "releases" and (p := card(WORLD, v, o, kind, case).promise) is not None}
    parts = {case for case in owed if WORLD.releases[case].card is not None}
    whole = {r.id: r.in_sentence or r.name for r in WORLD.content.rings}
    assert {case for case, said in owed.items() if whole[WORLD.releases[case].ring] not in said} == parts
    assert {case: owed[case] for case in parts} == {
        "maud_nights": "releasing Maud's nights", "maud_yesterday": "letting out one of Maud's days",
        "maud_years": "letting out Maud's years", "maud_years_warned": "letting out Maud's years"}


def test_the_letting_go_sheet_names_what_was_promised() -> None:
    owed = engine.Open("hob_moss", 400, outcome="hob_moss_owed", calls="hob_moss")
    state = replace(engine.new_game(1, WORLD), day=390, slot=engine.Slot.MORNING, stock=(), ledger=(owed,))
    view = let_go_view(state, WORLD, "hob_moss", promised_only=True)
    assert view is not None and view.promise is not None and view.promise.phrase == "calling back Moss, Hob's dog"
