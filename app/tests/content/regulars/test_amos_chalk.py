"""Amos's chalk line (`docs/story/village/amos.md`, "News he'd carry"): said once a save, at the first of his customer visits
to come to the counter while the mark moves, once two Saturdays have been chalked, and never to an earlier one or a second; every other Amos visit says its own
news (`counter/news.py`)."""
from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim import play

LIB = shipped()
WORLD = LIB.world()
CHALK = "amos_chalk_moved"


def amos_news(seed: int, player: str = "diligent") -> tuple[list[tuple[int, str, str, bool]], tuple[tuple[str, str, int], ...]]:
    """(day, visit, news line, mark moving after two Saturdays chalked) for each Amos customer visit that comes to the counter in a diligent run, and
    what Amos's visits left in `State.said`."""
    run = play(LIB, seed, player, 40, checked=False)
    state, seen = engine.new_game(seed, WORLD), list[tuple[int, str, str, bool]]()
    for command in run.log:
        at = engine.counter(state, WORLD)
        visit = WORLD.content.visit_by_id.get(at or "")
        if visit is not None and visit.villager == "amos" and visit.news and not any(s[1] == visit.id for s in seen):
            moving = (engine.hold_band(state, WORLD, "stuck") == "moving"
                      and engine.hold_band(state, WORLD, "chalked") in ("two", "many"))
            seen.append((state.day, visit.id, engine.request_lines(state, WORLD, visit)[-1], moving))
        state = engine.apply(state, command, WORLD)
    return seen, tuple(w for w in state.said if w[0].startswith("amos_"))


def test_the_chalk_line_is_said_once_to_the_first_visit_after_two_chalked_Saturdays_that_finds_the_mark_moving() -> None:
    seen, written = amos_news(3)
    said = [s for s in seen if s[2] == CHALK]
    assert len(said) == 1 and len(seen) > 1, f"{seen}"
    assert all(s[3] and s[0] >= 14 for s in said), "never before the third week: the readings before day one are not the game's own"
    assert any(s[0] < 14 for s in seen), "Amos comes in the first two weeks, when the mark has only its readings from before day one"
    assert [w for w in written if w[1] == CHALK] == [(said[0][1], CHALK, said[0][0])], "the chalk line is written once, with the visit that said it"
    assert seen.index(said[0]) == next(i for i, s in enumerate(seen) if s[3]), "the first visit with the mark moving says it"
    assert all(s[2].endswith(("_news", "_news_green", "_news_harvest")) or s[2].startswith(("amos_news_", "amos_first_case_"))
               for s in seen if s[2] not in (CHALK, "amos_sit_down"))


def test_a_week_the_mark_stuck_says_its_still_line_once_and_the_chalk_line_waits_for_a_moved_week() -> None:
    seen, written = amos_news(3, "obliging")
    lines = [s[2] for s in seen]
    assert "amos_still_one" in lines and CHALK in lines and lines.index("amos_still_one") < lines.index(CHALK)
    assert lines.count("amos_still_one") == 1 and lines.count(CHALK) == 1
    assert [line for _, line, _ in written if line != "amos_sit_down" and not line.startswith(("amos_news_", "amos_first_case_"))] == ["amos_still_one", CHALK]
