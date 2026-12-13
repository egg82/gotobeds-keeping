"""The close every ending plays before its closing, and the end card after it (docs/decisions/endings.md, "The ending
acknowledges what the player did, then ends"): each finale group plays its first scene that holds; the epilogue pool
plays at most `most` lines, the first groups that hold in data order, skipping an ending that already says it; then play
is over, every command is refused and the end card names the ending."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (ContentFormatError, EndingType, EndSlot, Next, Reached, Refused, State, World, apply,
                                 card_line, close_chosen, counter, endings_from_data, over, years_spent)
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.engine.content.model_endings import MOST_EPILOGUE
from gotobeds_app.engine.content.model_when import When
from tests.ending_contract.shipped_walk import kit_ring, overriding, shipped_world, walk
from tests.ending_contract.test_walk import crossing

COLOUR = {"shop": "few", "everyone_else": "light", "marsh": "years"}
EVERY_POOL = (("bryony_keep_gran", "gran_kept"), ("nan_undo_gran", "left"), ("wat_kit_renewal", "kit_kept"), ("wat_kit_grow", "wat_tonic"),
              ("wat_kit_cough", "wat_linctus"), ("hob_moss", "moss_called"), ("lettice_forget", "brother_burnt"),
              ("ivy_ring", "declined"), ("abner_maud_changing", "maud_changing"), ("wat_almswoman_chest", "wat_fetches_nephew"),
              ("wat_teaches_calling", "browband_called"))
"""Results that make many pool groups hold at once."""


def _fixed(ending: str, kind: str, results: tuple[tuple[str, str], ...] = (), colouring: str | None = None,
           hung: bool = True) -> State:
    state = kit_ring(walk(), hung)
    return replace(state, ending=Reached(ending, kind, colouring or COLOUR.get(kind, "light"), None),
                   results=overriding(state, results))


def _pool(w: World) -> set[str]:
    close = w.content.endings.close if w.content.endings is not None else None
    assert close is not None
    return {s for g in close.pool for s in g.scenes}


def test_the_pool_plays_at_most_four_lines_the_first_groups_that_hold():
    w = shipped_world()
    pool = [s for s in close_chosen(_fixed("the_broker", "mix", EVERY_POOL), w, "the_broker") if s in _pool(w)]
    assert pool == ["epi_gran_kept_without", "epi_moss_warm", "epi_lettice_forgot_warm", "epi_ivy_refused_warm"], \
        "Kit and Maud are skipped in The broker, which tells both"
    nine = [s for s in close_chosen(_fixed("nine_nights", "patron", EVERY_POOL), w, "nine_nights") if s in _pool(w)]
    assert nine == ["epi_gran_kept_without", "epi_kit_kept_warm", "epi_moss_warm", "epi_lettice_forgot_warm"]


def test_kit_s_pool_line_follows_where_his_ring_stands_and_what_was_done_for_him():
    w = shipped_world()
    def kit(results: tuple[tuple[str, str], ...], hung: bool, ending: str = "nine_nights", kind: str = "patron") -> list[str]:
        return [s for s in close_chosen(_fixed(ending, kind, results, hung=hung), w, ending) if s.startswith("epi_kit_")]
    linctus, declined = (("wat_kit_grow", "wat_tonic"), ("wat_kit_cough", "wat_linctus")), (("wat_kit_grow", "wat_tonic"), ("wat_kit_cough", "declined"))
    easy, saltcote = (("wat_kit_cough", "wat_easy_end"),), (("wat_kit_cough", "kit_to_saltcote"),)
    assert kit((("wat_kit_renewal", "kit_kept"), *linctus), True) == ["epi_kit_kept_warm"]
    assert kit((("wat_kit_renewal", "kit_kept"), *declined), True) == ["epi_kit_cold_warm"]
    assert kit((("wat_kit_renewal", "kit_kept"), *linctus), False) == ["epi_kit_gave_warm"]
    assert kit(declined, False) == ["epi_kit_gave_warm"]
    assert kit(easy, False) == ["epi_kit_ended_warm"] and kit(saltcote, False) == ["epi_kit_saltcote_warm"]
    assert kit(saltcote, True) == ["epi_kit_saltcote_warm"]
    assert kit((("wat_kit_renewal", "wat_not_due"), *linctus), True) == ["epi_kit_kept_warm_first"]
    assert kit((("wat_kit_renewal", "wat_not_due"), *declined), True) == ["epi_kit_cold_warm"]
    assert kit(linctus, True) == ["epi_kit_kept_warm_first"]


def test_every_ending_plays_at_most_most_lines_and_more_would_show():
    w = shipped_world()
    endings = w.content.endings
    assert endings is not None and endings.close is not None and endings.close.most <= MOST_EPILOGUE
    for e in endings.endings:
        state = crossing() if e.kind == "marsh" else _fixed(e.id, e.kind, EVERY_POOL)
        state = replace(state, results=overriding(state, EVERY_POOL)) if e.kind == "marsh" else state
        assert len([s for s in close_chosen(state, w, e.id) if s in _pool(w)]) <= endings.close.most, e.id
    wide = replace(w, content=replace(w.content, endings=replace(endings, close=replace(endings.close, most=6))))
    assert len([s for s in close_chosen(_fixed("nine_nights", "patron", EVERY_POOL), wide, "nine_nights") if s in _pool(w)]) > 4, \
        "the cap is what holds it: lifted, the same save plays more"


def test_a_close_that_allows_more_than_five_lines_is_refused():
    data: dict[str, object] = {"day": 1, "endings": [], "source": "draft", "close": {"finale": [{"scenes": ["a"]}], "most": MOST_EPILOGUE + 1,
                                                                  "pool": [{"scenes": ["b"]}]}}
    with pytest.raises(ContentFormatError) as e:
        endings_from_data(data)
    assert (e.value.where, e.value.reason) == ("close.most", "bad_value")


def test_the_marsh_plays_the_marsh_lines_and_the_warm_endings_the_warm_ones():
    w = shipped_world()
    marsh = replace(crossing(), results=(("hob_moss", "moss_called"),))
    after = apply(marsh, EndSlot(), w)
    assert "epi_moss_marsh" in close_chosen(after, w, "into_the_marsh")
    assert "epi_moss_warm" in close_chosen(_fixed("spread_thin", "spread_thin", (("hob_moss", "moss_called"),)), w, "spread_thin")


def test_the_marsh_says_what_became_of_kit_by_where_his_ring_stands_and_what_was_done_for_him():
    w = shipped_world()
    def kit(results: tuple[tuple[str, str], ...], hung: bool) -> list[str]:
        base = kit_ring(crossing(), hung)
        base = base if hung else replace(base, released=(("kit", "lapsed"),))
        after = apply(replace(base, results=overriding(base, results)), EndSlot(), w)
        return [s for s in close_chosen(after, w, "into_the_marsh") if s.startswith("epi_kit_")]
    grown = ("wat_kit_grow", "wat_tonic")
    assert kit((grown, ("wat_kit_cough", "wat_linctus")), True) == ["epi_kit_kept_marsh"]
    assert kit((grown, ("wat_kit_cough", "wat_linctus")), False) == ["epi_kit_gave_marsh"]
    assert kit((("wat_kit_cough", "wat_easy_end"),), True) == ["epi_kit_ended_marsh"]
    assert kit((("wat_kit_cough", "wat_awake_end"),), False) == ["epi_kit_ended_marsh"]


def test_the_years_beat_stays_quiet_when_the_years_colour_the_ending():
    w = shipped_world()
    spent = replace(_fixed("nine_nights", "patron", colouring="sleep"), workings=((10, "keeping"),))
    assert years_spent(spent, w) == 3 and "close_years_home_first" in close_chosen(spent, w, "nine_nights")
    years = replace(spent, ending=Reached("nine_nights", "patron", "years", None))
    assert not any(s.startswith("close_years_home") for s in close_chosen(years, w, "nine_nights"))


def test_the_years_left_read_edge_from_the_workings_to_spare_figure():
    w, state = shipped_world(), walk()
    edge = When(None, ("edge",), years="left")
    assert not holds(state, w, edge)
    near = replace(state, workings=tuple((d, "keeping") for d in range(1, 7)))  # 6 paid: 39 years, the next takes the last
    assert holds(near, w, edge)


def _to_card(state: State, w: World) -> tuple[State, list[str]]:
    seen: list[str] = []
    for _ in range(600):
        if over(state, w):
            break
        beat = counter(state, w)
        if beat is not None:
            seen.append(beat)
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return state, seen


def _rows() -> tuple[EndingType, ...]:
    endings = shipped_world().content.endings
    assert endings is not None
    return endings.endings


@pytest.mark.parametrize("ending", [e.id for e in _rows()])
def test_every_ending_reaches_its_end_card_after_its_closing_and_then_refuses_everything(ending: str):
    w = shipped_world()
    row = next(e for e in _rows() if e.id == ending)
    start = apply(crossing(), EndSlot(), w) if row.kind == "marsh" else _fixed(row.id, row.kind)
    end, seen = _to_card(start, w)
    card = card_line(end, w)
    assert over(end, w) and card is not None and card[0] == row.name
    assert row.kind == "marsh" or set(row.closing) & set(seen), "the closing image comes before the card"
    for command in (Next(), EndSlot()):
        with pytest.raises(Refused) as refused:
            apply(end, command, w)
        assert refused.value.reason == "game_over"


def test_an_ending_with_no_closing_never_shows_a_card():
    w = shipped_world()
    endings = w.content.endings
    assert endings is not None
    bare = tuple(replace(e, closing=()) if e.id == "the_shop" else e for e in endings.endings)
    open_ended = replace(w, content=replace(w.content, endings=replace(endings, endings=bare)))
    end, _ = _to_card(_fixed("the_shop", "shop"), open_ended)
    assert not over(end, open_ended) and card_line(end, open_ended) is None
