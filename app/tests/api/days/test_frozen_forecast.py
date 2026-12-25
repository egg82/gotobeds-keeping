"""Once an ending is fixed nothing is forecast that will not come (docs/decisions/endings.md, "Once an ending is fixed,
play is its own scenes"): at every stop from the fixing to the end card, in every ending, the week strip names no village
day or event and no feast but today's, the cart line is not said, and the Assessor's plaque has no visit or warning."""
from dataclasses import replace

import pytest

from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.save_views import summary_of
from gotobeds_app.api.schedule_views import schedule_view
from gotobeds_app.api.views.assessor import assessor_view
from gotobeds_app.api.views.days.week import cart_line, week_view
from gotobeds_app.engine import EndSlot, Next, Reached, Slot, State, apply, card_line, counter, new_game
from tests.ending_contract.shipped_walk import shipped_world, walk

WORLD = shipped_world()
ENDINGS = [e.id for e in WORLD.content.endings.endings] if WORLD.content.endings else []


def fixed(ending: str) -> State:
    one = next(e for e in WORLD.content.endings.endings if e.id == ending) if WORLD.content.endings else None
    assert one is not None
    return replace(walk(), ending=Reached(one.id, one.kind, "sleep", one.patrons[0] if one.kind == "patron" else None))


def walked() -> State:
    """Night 30 of a save whose last keeping took its years past the limit: the next dawn is the walk into the marsh."""
    workings = (*((d, "keeping") for d in range(2, 9)), (30, "keeping"))
    return apply(replace(new_game(1, WORLD), day=30, slot=Slot.NIGHT, hours_left=6, workings=workings), EndSlot(), WORLD)


def stops(ending: str) -> list[State]:
    """The save as the ending is fixed, then after each step to its end card."""
    state = walked() if ending == "into_the_marsh" else fixed(ending)
    out: list[State] = []
    while card_line(state, WORLD) is None and len(out) < 200:
        out.append(state)
        state = apply(state, Next() if counter(state, WORLD) is not None else EndSlot(), WORLD)
    return [*out, state]


def silent(state: State) -> None:
    week = week_view(state, WORLD)
    assert [d.day.village_names for d in week] == [[]] * len(week)
    assert [d.day.events for d in week] == [[]] * len(week)
    assert [d.day.feast for d in week[1:]] == [None] * (len(week) - 1)
    assert cart_line(state, WORLD) is None
    plaque = assessor_view(state, WORLD)
    assert plaque is not None and plaque.next_visit is None and plaque.warning == []


@pytest.mark.parametrize("ending", ENDINGS)
def test_nothing_is_forecast_from_the_fixing_to_the_card(ending: str) -> None:
    seen = stops(ending)
    assert len(seen) > 1
    for state in seen:
        silent(state)


@pytest.mark.parametrize("ending", ENDINGS)
def test_the_calendar_sheet_expects_nothing_after_today(ending: str) -> None:
    for state in stops(ending):
        sheet = schedule_view(state, WORLD)
        later = [*sheet.certain[1:], *sheet.rumoured]
        assert [d.expected for d in later] == [[]] * len(later)
        assert [d.rumours for d in later] == [[]] * len(later)
        assert [d.arrivals for d in sheet.certain[1:]] == [[]] * len(sheet.certain[1:])
        assert [d.day.village_names for d in later] == [[]] * len(later)
        assert [d.day.events for d in later] == [[]] * len(later)
        assert [d.day.feast for d in later] == [None] * len(later)


def test_the_days_own_feast_stays() -> None:
    last = stops("nine_nights")[-1]
    assert week_view(last, WORLD)[0].day.feast is not None


@pytest.mark.parametrize("ending", ["nine_nights", "honest_prices"])
def test_the_day_label_and_the_end_preview_name_no_villager(ending: str) -> None:
    for state in stops(ending):
        shown = state_view(1, state, WORLD)
        assert shown.village_names == [] and shown.end_lands is not None and shown.end_lands.day.village_names == []


@pytest.mark.parametrize("ending", ENDINGS)
def test_the_summary_names_the_ending_only_at_its_card(ending: str) -> None:
    seen = stops(ending)
    summaries = [summary_of(state, WORLD) for state in seen]
    assert [s.village_names for s in summaries] == [[]] * len(seen)
    assert [s.ended for s in summaries[:-1]] == [None] * (len(seen) - 1)
    card = card_line(seen[-1], WORLD)
    assert card is not None and summaries[-1].ended == card[0]


def test_a_save_not_yet_ended_keeps_its_village_and_no_ending() -> None:
    summary = summary_of(replace(walk(), ending=None), WORLD)
    assert summary.village_names == ["Mr Cobb"] and summary.ended is None


@pytest.mark.xfail(strict=True, reason="wants_view has no check for a fixed ending: the note stays, naming the carter")
def test_no_want_is_on_the_wall_once_an_ending_is_fixed() -> None:
    state = replace(fixed("nine_nights"), wants=("salt_jar_empty",), stock=())
    assert state_view(1, replace(state, ending=None), WORLD).wants
    assert state_view(1, state, WORLD).wants == []
