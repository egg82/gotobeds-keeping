"""The Assessor as the API shows it (`api/views/assessor.py`, `api/counter_views.py`), over the shipped content with
keepings recorded on the nights of days 8, 15 and 22: the readings on days 13, 20 and 27 stick, Cobb's Thursday 25
visit serves the notice and Thursday 32's seals the back room."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.assessor import assessor_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
STUCK = engine.State(seed=1, day=33, slot=engine.Slot.MORNING, hours_left=4, turn=0,
                    workings=tuple((d, "keeping") for d in (8, 15, 22)))


def test_the_block_says_the_seal_the_book_and_what_saturday_decides() -> None:
    view = assessor_view(STUCK, WORLD)
    assert view is not None and (view.level, view.stage) == (3, "seal")
    assert view.sealed is not None and (view.sealed.first.day, view.sealed.until.day) == (33, 37)
    assert view.book_back is not None and view.book_back.day == 39
    nxt = view.next_visit
    assert nxt is not None and (nxt.on.day, nxt.known, nxt.if_stuck, nxt.if_moving) == (39, False, "seal", "notice")
    assert [s.id for s in view.stages] == ["weighs", "notice", "seal"] and len(view.signs) == 2
    assert [s.label for s in view.stages] == ["weighs your stock", "notice; book taken", "back room sealed"]
    assert view.warning == [], "the day after a visit carries no warning"


def test_wat_warns_on_the_last_played_day_before_a_visit_only_when_he_trusts_you() -> None:
    eve = replace(STUCK, day=30)
    view = assessor_view(eve, WORLD)
    assert view is not None and view.warning == []
    trust = (("wat", engine.BOND),)
    trusted = assessor_view(replace(eve, trust=trust), WORLD)
    assert trusted is not None and len(trusted.warning) == 2
    unplayed = assessor_view(replace(eve, day=31, trust=trust), WORLD)
    assert unplayed is not None and unplayed.warning == [], "Wednesday 31 is not played: the warning is Tuesday's"


def test_an_ask_whose_work_the_seal_shuts_out_offers_no_pick_and_says_why() -> None:
    ask = next(v for v in WORLD.content.visits if v.id == "bryony_keep_gran")
    day = engine.PlayedDay(32, {engine.Slot.MORNING: (ask.id,), engine.Slot.AFTERNOON: (), engine.Slot.NIGHT: ()}, False,
                           "draft")
    content = replace(WORLD.content, visits=tuple(replace(v, due_in_days=3) if v.id == ask.id else v for v in WORLD.content.visits),
                      days=engine.Days((day,), ()))
    world = replace(WORLD, content=content)
    state = replace(STUCK, day=32)
    shown = counter_view(state, world)
    assert shown is not None and shown.beat == ask.id
    assert shown.picks == [] and shown.sealed_until is not None and shown.sealed_until.day == 37
    with_time = counter_view(replace(state, day=32, workings=STUCK.workings[:2]), world)
    assert with_time is not None and with_time.sealed_until is None and with_time.picks
