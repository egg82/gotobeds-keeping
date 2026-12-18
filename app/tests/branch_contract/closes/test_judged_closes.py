"""Every scene of the endings' close is judged in one nightly job (`sim/scenes/judged_closes.py`): in `--reach` when its
runs show it often, in `--endings` when it has to be steered to. A scene on neither list or on both fails here, and a
planted scene nothing reaches goes red in each job."""

from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Reached, State, When, World
from gotobeds_app.sim import play
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.scenes import check_ending_scenes, endings
from gotobeds_app.sim.scenes.closes import Closing, close_candidates, closings
from gotobeds_app.sim.scenes.judged_closes import JudgedCloses, close_failures, load_judged_closes
from gotobeds_app.sim.story.close import Closed, close_of, shown
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.ending_contract.shipped_walk import walk
from tests.sim_contract.lib import library

POOL, FINALE = "planted_epilogue", "planted_finale"
COMMON = 10
"""The fewest runs that put a scene on the `reach` list."""


LIGHT_SHOP = When(None, ("light",), ending="the_shop")
"""No run can bring it: the shop is coloured by its customers, never by a cost."""


def planted(never: When = LIGHT_SHOP) -> Library:
    """The shipped content with a scene in the close's pool and one in its finale, each waiting on `never`."""
    lib, content = library(), library().content
    assert content.endings is not None and content.endings.close is not None
    close = content.endings.close
    like = {g.scenes[0] for g in (close.pool[0], close.finale[0])}
    scenes = [replace(s, id=i, when=never) for i, s in zip((POOL, FINALE), (s for s in content.scenes if s.id in like), strict=True)]
    close = replace(close, pool=(*close.pool, replace(close.pool[-1], scenes=(POOL,))),
                    finale=(*close.finale, replace(close.finale[-1], scenes=(FINALE,))))
    return replace(lib, content=replace(content, scenes=(*content.scenes, *scenes), endings=replace(content.endings, close=close)))


def unlisted(world: World, judged: JudgedCloses) -> tuple[set[str], set[str]]:
    """The close's scenes on neither list, and the listed names that are on both or no scene of the close."""
    scenes = {c.scene for c in closings(world)}
    return scenes - judged.reach.keys() - judged.steered, (judged.reach.keys() & judged.steered) | ((judged.reach.keys() | judged.steered) - scenes)


def test_every_scene_of_the_close_is_on_one_list():
    judged = load_judged_closes()
    assert judged.reach and judged.steered
    assert unlisted(library().world(), judged) == (set(), set())
    assert {s: n for s, n in judged.reach.items() if n < COMMON} == {}


def test_a_new_scene_on_neither_list_and_a_name_that_is_no_scene_are_found():
    judged = load_judged_closes()
    assert unlisted(planted().world(), judged) == ({POOL, FINALE}, set())
    stale = replace(judged, steered=judged.steered | {"gone", next(iter(judged.reach))})
    assert unlisted(library().world(), stale) == (set(), {"gone", next(iter(judged.reach))})


def test_a_listed_scene_no_run_shows_fails_the_reach_job():
    judged = JudgedCloses(10, {"close_list_stranger": 30, FINALE: 12}, frozenset())
    runs = [Closed("sent_home", 1, 0, True, frozenset({"close_list_stranger"}))]
    assert [(f.violation.invariant, f.violation.detail) for f in close_failures(shown(runs), 10, judged)] == [
        (BRANCH_REACHABLE, f"{FINALE} came in no run of the sweep; 12 runs showed it when it was listed")]
    assert close_failures(shown(runs), 9, judged) == []


def test_a_scene_in_a_run_that_never_reached_its_end_card_is_not_shown():
    assert shown([Closed("sent_home", 1, 0, False, frozenset({"close_list_stranger"}))]) == {}


def brings(monkeypatch: pytest.MonkeyPatch, state: State | None) -> None:
    """Every candidate's run ends in `state`, or on day 2 with no ending."""
    stood = play(library(), 1, "diligent", 2, checked=False)

    def played(lib: Library, seed: int, name: str, day: int, **_: object) -> Run:
        return stood if state is None else replace(stood, state=state)
    monkeypatch.setattr(endings, "play", played)


def test_a_steered_scene_nothing_reaches_fails_the_endings_job(monkeypatch: pytest.MonkeyPatch):
    brings(monkeypatch, None)
    monkeypatch.setattr(endings, "load_judged_closes", lambda: JudgedCloses(100, {}, frozenset({POOL})))
    found = check_ending_scenes(planted(), only=frozenset({POOL, FINALE}))
    assert [(b.beat, b.came) for b in found.branches] == [(POOL, False)]
    assert [(f.violation.invariant, f.violation.detail) for f in found.failures] == [
        (BRANCH_REACHABLE, f"{POOL} did not come with its ending the_shop")]


def test_a_steered_scene_no_route_can_close_fails_the_endings_job(monkeypatch: pytest.MonkeyPatch):
    """Waiting on two endings at once, it has no candidate to play."""
    monkeypatch.setattr(endings, "load_judged_closes", lambda: JudgedCloses(100, {}, frozenset({FINALE})))
    both = When(None, ("few",), ending="the_shop", also=(When(None, ("years",), ending="nine_nights"),))
    found = check_ending_scenes(planted(both), only=frozenset({FINALE}))
    assert [f.violation.detail for f in found.failures] == [f"{FINALE} did not come with its ending -"]


def test_a_steered_scene_comes_only_when_the_close_plays_it(monkeypatch: pytest.MonkeyPatch):
    state = replace(walk(), ending=Reached("nine_nights", "patron", "light", None))
    closed = close_of(state, library().world())
    assert closed is not None and closed.card and closed.scenes
    came, other = min(closed.scenes), "epi_josiah_shawl_marsh"
    assert other not in closed.scenes
    brings(monkeypatch, state)
    monkeypatch.setattr(endings, "load_judged_closes", lambda: JudgedCloses(100, {}, frozenset({came, other})))
    found = check_ending_scenes(library(), only=frozenset({came, other}))
    assert {b.beat: b.came for b in found.branches} == {came: True, other: False}


def _closing(scene: str) -> Closing:
    return next(c for c in closings(library().world()) if c.scene == scene)


def test_a_scene_waiting_on_a_fate_ahead_in_the_pool_is_cleared_through_the_visits_that_write_it():
    """Bryony's wedding called off waits on her fate and stands ahead of Josiah's shawl: each candidate that clears the pool
    lets go the visits that write it."""
    shawl = _closing("epi_josiah_shawl_marsh")
    assert {"bryony_tom_cough", "bryony_tom_again"} <= set(shawl.ahead)
    assert "bryony_tom_cough" not in _closing("epi_wedding_off_marsh").ahead
    first = next(iter(close_candidates(library(), shawl, frozenset({"into_the_marsh"}))))
    assert ("bryony_tom_cough", "none") in first.aims
