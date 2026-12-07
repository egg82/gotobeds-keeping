"""An ask whose night work tonight can't fit says why, as the seal's does (`api/counter_views.py`): the picks that owe the
night's work are left out and `night_short` carries the hours it needs and the hours tonight has left. Over the shipped
content, Bryony's ask for Gran's keeping placed on a night whose morning after is already slept, falling due that night."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
ASK = next(v for v in WORLD.content.visits if v.id == "bryony_keep_gran")
DAY = engine.PlayedDay(32, {engine.Slot.MORNING: (), engine.Slot.AFTERNOON: (), engine.Slot.NIGHT: (ASK.id,)}, False, "draft")
CONTENT = replace(WORLD.content, visits=tuple(replace(v, due_in_days=0) if v.id == ASK.id else v for v in WORLD.content.visits),
                  days=engine.Days((DAY,), ()))
NIGHT = replace(WORLD, content=CONTENT)


def _tonight(hours: int, slept: tuple[int, ...] = (33,)) -> engine.State:
    return engine.State(seed=1, day=32, slot=engine.Slot.NIGHT, hours_left=hours, turn=0, slept=slept)


def test_a_night_too_short_leaves_out_the_picks_that_owe_it_and_says_the_hours() -> None:
    shown = counter_view(_tonight(2), NIGHT)
    assert shown is not None and shown.beat == ASK.id
    assert shown.picks == [] and shown.sealed_until is None
    assert shown.night_short is not None and (shown.night_short.need, shown.night_short.left) == (engine.NIGHT_WORK_HOURS, 2)


def test_a_whole_night_or_a_stay_up_offers_the_picks() -> None:
    for state in (_tonight(engine.NIGHT_WORK_HOURS), _tonight(2, slept=())):
        shown = counter_view(state, NIGHT)
        assert shown is not None and shown.night_short is None and shown.picks
