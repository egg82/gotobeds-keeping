"""A lapsed promise's note stays up, marked, through the first played day after it (docs/decisions/counter.md, "A lapsed
promise keeps its note, marked"): `StateView.lapsed`, over the shipped year."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.lapsed import lapsed_view
from gotobeds_app.services import shipped

W = shipped().world()
AMOS, DUE = "amos_hands_chilblains", 12
OUTCOME = next(o for o, r in W.content.visit_by_id[AMOS].on_outcome.items() if r.hands_over == "camphor_ointment")
OWED = engine.Open(AMOS, DUE, owes="camphor_ointment", outcome=OUTCOME)
PLAYED = [d.day for d in W.content.days.played]


def owing(entry: engine.Open = OWED) -> engine.State:
    """The night of Amos's due day, his promise open and nothing else to come."""
    return replace(engine.new_game(1, W), day=DUE, slot=engine.Slot.NIGHT, hours_left=0, beat=0, stock=(), ledger=(entry,),
                   diagnosed=((AMOS, "chilblains", "comfrey"),))


def up(state: engine.State) -> list[tuple[str, str, int]]:
    return [(n.visit, n.remedy.id, n.due.day) for n in lapsed_view(state, W)]


def test_the_note_is_up_through_the_first_played_day_after_it_lapsed() -> None:
    before = owing()
    assert up(before) == []
    state = engine.apply(before, engine.EndSlot(), W)
    assert state.day > DUE and state.ledger == ()
    last = next(d for d in PLAYED if d > DUE)
    want = [(AMOS, "camphor_ointment", DUE)]
    assert up(state) == want and up(replace(state, day=last, slot=engine.Slot.NIGHT)) == want
    assert up(replace(state, day=last + 1)) == []


def test_a_promise_kept_or_let_go_leaves_no_note() -> None:
    kept = engine.apply(owing(replace(OWED, set_aside=True)), engine.EndSlot(), W)
    gone = engine.apply(engine.apply(owing(), engine.LetItGo(AMOS), W), engine.EndSlot(), W)
    assert kept.day > DUE and gone.day > DUE
    assert up(kept) == [] and up(gone) == []


def test_a_fixed_ending_takes_the_note_down() -> None:
    state = engine.apply(owing(), engine.EndSlot(), W)
    assert up(state) and up(replace(state, ending=engine.Reached("the_shop", "lettice", "light"))) == []
