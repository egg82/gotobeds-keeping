"""The line that shows a name written on Ebba's list (docs/decisions/marsh.md, "The keeper is shown writing the name"): the
command that writes the name says it, and adds the forecast's sentence only while the coming Saturday moves because of
that name and the command is no releasing, whose preview already said the mark moves (#977). No slot's closing says a
name."""
from dataclasses import replace

from gotobeds_app.api.views.ebba.list_line import list_line, list_lines_written
from gotobeds_app.content import load_content
from gotobeds_app.engine import (NO_CONTENT, Days, EndSlot, Entry, Grimoire, Idle, Next, PlayedDay, Scene, Slot, State, Unthread,
                                 Vignette, Villager, When, World, apply, hold_band, new_game)
from gotobeds_app.engine.counter.idle import closing_line

from tests.engine_contract.test_idle import VIGNETTES
from tests.marsh_contract.build import calendar, on

PATRONS = ("bryony", "abner", "lettice")
NAMES = ("one", "two", "three", "four")


def _entry(patron: str) -> Entry:
    return Entry(f"list_{patron}", ("list", patron), "mine", "fact", patron.title(), When("x", ("seen",)), None, "draft")


def _closing(k: int) -> Vignette:
    return Vignette(f"list_{k}", f"l_list_{k}", False, None, "draft", when=When(None, NAMES[k - 1:], hold="names"), names=k)


def world() -> World:
    days = Days((PlayedDay(1, {Slot.MORNING: (), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft"),), ())
    content = replace(NO_CONTENT, idle=Idle(4, (*VIGNETTES, *(_closing(k) for k in (1, 2, 3))), "draft"), days=days,
                      villagers=tuple(Villager(v, v.title(), "patron", None, "draft") for v in PATRONS),
                      grimoire=Grimoire(entries=tuple(_entry(v) for v in PATRONS)), scenes=(Scene("x", (), (), "draft"),))
    return World(calendar(), content)


def at(*written: str) -> State:
    return State(seed=3, day=1, slot=Slot.MORNING, hours_left=4, turn=0, learned=tuple((f"list_{p}", 1) for p in written))


def test_no_closing_says_a_name() -> None:
    w, state = world(), at("abner", "lettice")
    heard: list[str | None] = []
    for _ in range(3):
        heard.append(closing_line(state, w))
        state = apply(state, EndSlot(), w)
        state = replace(state, slot=Slot.MORNING, day=1, hours_left=4)
    assert all(h is not None for h in heard), "control: the slots close on something"
    assert [h for h in heard if h in ("l_list_1", "l_list_2", "l_list_3")] == []


FORECAST = (  # (workings, a name written on day, state day, the band): the name's Saturday is day 6
    ("a name and a week with nothing worked", (), 3, 2, "ahead"),
    ("no name", (), 3, None, "none"),
    ("the week has a releasing, which a keeping tonight only cancels", ((2, "releasing"),), 3, 2, "none"),
    ("the Saturday the name moved has already been read", (), 7, 5, "none"),
    ("one working this week", ((1, "keeping"),), 3, 2, "ahead"),
)


def test_the_forecast_reading_names_the_week_a_name_unsticks() -> None:
    w = world()
    for label, workings, day, name, band in FORECAST:
        state = replace(on(day), workings=workings, learned=(() if name is None else (("list_lettice", name),)))
        assert hold_band(state, w, "forecast") == band, label


WRITE = 'You take out Ebba\'s sheet, the one headed "If nobody minded", and write {} on the first line.'
MOVES = " The church door's water mark will move on Saturday after all."


def test_the_command_that_writes_a_name_says_it_and_the_forecast_it_turns() -> None:
    real = load_content().world()
    before = replace(new_game(1, real), day=26)
    after = replace(before, learned=(("list_lettice", 26),))
    assert hold_band(after, real, "forecast") == "ahead"
    [line] = list_lines_written(before, after, Next(), real)
    assert "".join(s.text for s in line.spans) == WRITE.format("Lettice Crane") + MOVES
    assert list_lines_written(before, before, Next(), real) == []


def test_a_releasing_says_the_name_without_the_forecast_its_preview_gave() -> None:
    real = load_content().world()
    before = new_game(1, real)
    after = replace(before, learned=(("list_wat_grows", 2),))
    assert hold_band(after, real, "forecast") == "ahead"
    [line] = list_lines_written(before, after, Unthread("wat_kit_renewal", ()), real)
    assert "".join(s.text for s in line.spans) == WRITE.format("Wat Fenner")


def test_the_moves_sentence_prints_only_when_the_forecast_says_so() -> None:
    real = load_content().world()
    idle = real.content.idle
    assert idle is not None
    first = next(v for v in idle.closings if v.names == 1)
    base = new_game(1, real)
    day = 40
    still = replace(base, day=day, learned=(("list_lettice", day),))
    said = "".join(s.text for s in list_line(still, real, first, True).spans)
    assert hold_band(still, real, "forecast") == "ahead"
    assert said.endswith("on the first line. The church door's water mark will move on Saturday after all.")
    moved = replace(still, workings=((day - 1, "releasing"),))
    assert hold_band(moved, real, "forecast") == "none"
    assert "".join(s.text for s in list_line(moved, real, first, True).spans).endswith("on the first line.")
    assert "".join(s.text for s in list_line(still, real, first, False).spans).endswith("on the first line.")
