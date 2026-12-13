"""An ask left unanswered is echoed like one turned down (#1093): Hob's Moss and his forgetting, and Ivy's forgetting,
each get a scene on the day their declined echo stands; and where Hob was never brought to ask about Moss, he tells the
shop she is gone before any harvest line speaks of her. Each test starts from a state on the echo's day holding the
results the run would have reached, since walking there costs the whole year; the shop has no ordinary customers, so the
counter shows the story beats. The state is one where the keeper never took the working that spends her last years, so
the year runs on past day 275."""
from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from tests.content.customers.story_world import story_world
from tests.content.test_wat_later_visits import morning

LIB = shipped()
WORLD = story_world(LIB)
CALLED = (("wat_teaches_calling", "browband_called"),)


def shown(day: int, results: tuple[tuple[str, str], ...]) -> list[str]:
    """The beats that come to the counter on `day`, played in order, from a state holding `results`."""
    state: State = morning(day, results=results)
    out: list[str] = []
    while state.day == day and state.slot is not Slot.NIGHT:
        beat = counter(state, WORLD)
        out += [beat] if beat else []
        state = apply(state, Next() if beat else EndSlot(), WORLD)
    return out


def test_moss_left_unanswered_is_echoed_on_day_177() -> None:
    beats = shown(177, (*CALLED, ("hob_moss", "left")))
    assert "echo_hob_moss_left" in beats and "echo_hob_moss" not in beats


def test_where_hob_was_never_asked_about_moss_he_says_she_is_gone_on_day_177() -> None:
    results = (("wat_teaches_calling", "declined"),)
    beats = shown(177, results)
    assert "echo_hob_moss_unasked" in beats and "echo_hob_moss_left" not in beats
    gate = next(n for p in WORLD.content.villagers if p.id == "hob" for n in p.news if n.line == "hob_news_drove_gate")
    harvest = next(d for d in range(178, 300) if WORLD.calendar.facts(d).season == "harvest")
    assert not holds(morning(harvest, results=results), WORLD, gate.when), "the Lammas window is left to his feast line"
    assert holds(morning(harvest + 30, results=results), WORLD, gate.when), "the drove-gate news follows on this route too"


def test_ivys_forgetting_left_unanswered_is_echoed_on_day_149() -> None:
    beats = shown(149, (("lettice_forget", "brother_burnt"), ("ivy_forget", "left")))
    assert "echo_ivy_forget_left" in beats and "echo_ivy_forget" not in beats


def test_hobs_forgetting_left_unanswered_is_echoed_on_day_275() -> None:
    beats = shown(275, (*CALLED, ("hob_moss", "moss_called"), ("lettice_forget", "brother_burnt"), ("hob_forget", "left")))
    assert "echo_hob_forget_left" in beats and "echo_hob_forget" not in beats
