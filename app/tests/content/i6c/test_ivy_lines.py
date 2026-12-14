"""Ivy's two reworded lines (#1094): the harvest news about the marsh stays on the two forgetting results that carry it,
and the egg she leaves by the scales is the closing a years-spent Ivy visit takes."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine.counter.idle import closing
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.engine.passing.beat_state import holds
from tests.content.i6c.walk import W

NEWS = "ivy_news_harvest_21"


def _days_it_holds(forget: str) -> list[int]:
    when = next(n.when for p in W.content.villagers for n in p.news if n.line == NEWS)
    state = replace(engine.new_game(1, W), results=(("ivy_forget", forget),))
    return [d for d in range(1, 430) if holds(replace(state, day=d), W, when)]


def test_the_harvest_news_about_the_marsh_holds_for_the_kept_and_lost_faces_only() -> None:
    assert _days_it_holds("ivy_face_kept") and _days_it_holds("ivy_face_kept") == _days_it_holds("ivy_face_lost")
    assert not _days_it_holds("declined") and not _days_it_holds("unmet")


def _closing(played_ivy: bool) -> str | None:
    day = next(d.day for d in W.content.days.played if any(
        W.content.visit_by_id[b].villager == "ivy" for b in slot_beats(
            replace(engine.new_game(1, W), day=d.day), W, d.day, engine.Slot.MORNING) if b in W.content.visit_by_id))
    beats = slot_beats(replace(engine.new_game(1, W), day=day), W, day, engine.Slot.MORNING)
    state = replace(engine.new_game(1, W), day=day, slot=engine.Slot.MORNING, hours_left=4,
                    beat=len(beats) if played_ivy else 0, workings=tuple((i, "keeping") for i in range(1, 5)))
    found = closing(state, W)
    return found.line if found else None


def test_the_egg_by_the_scales_closes_the_slot_after_ivys_visit_once_the_years_are_plain() -> None:
    assert _closing(True) == "ivy_tea_back"
    assert _closing(False) != "ivy_tea_back"
