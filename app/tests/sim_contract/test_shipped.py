from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine.marsh.assessor import calls, own_day, own_scene
from gotobeds_app.engine import Choose, Make, Reached, World, keepings_paid, new_game, over, walk_day, when_of
from gotobeds_app.sim.branches.check import RIDING_UNSTEERED, SAVE_STATE_UNSTEERED
from gotobeds_app.sim.deadlines import CALLING_WANTS
from gotobeds_app.sim import NOT_CHECKED, check_branches, check_cases, play
from gotobeds_app.sim.branches.reached import CONTENT_REACHED
from gotobeds_app.sim.violation import CHECKED_NIGHTLY, Violation
from gotobeds_app.sim.replay import check_replay
from gotobeds_app.sim import main as sim_main
from gotobeds_app.sim.run import steps
from gotobeds_app.sim.sweep import reach_summary
from gotobeds_app.sim.branches import Branch, Named, check_names
from gotobeds_app.sim.branches.steer import once_per_state, pinned, steered
from gotobeds_app.sim.players import PLAYERS
from gotobeds_app.sim import Failure, Readout, Run
from gotobeds_app.sim.main import main, target_day
from gotobeds_app.sim.policies import Measured, load_policies
from gotobeds_app.sim.scenes import Climbed
from gotobeds_app.sim.story.marks import Density
from gotobeds_app.sim.story.reach import Reach
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

SEEDS = (1, 2, 3)
MAY_FAIR_ENDS = 90
"""The morning after the May fair: Wat's keepings and their renewals are counted to here, before the summer's."""
GRAN_ASKED_BY = {who: (("bryony_keep_gran", who),) for who in ("bryony_asked", "you_asked")}
"""Day 23's one story pick that changes what a run pays: who asked for Gran's keeping. A test that depends on it names the
pick, because the player's own choice comes from the seed's random stream and moves with any change in the commands before."""
ALMSWOMAN_FREED = ("wat_sedge_rings", "almswoman_freed")
"""Day 40's winning answer that frees Mother Sedge's almswoman rather than letting her ring lapse: named for the same reason."""
MAUD_RELEASED = ("abner_maud_changing", "abner_release_whole")
"""Day 276's winning answer that releases Maud whole rather than leaving Abner her ring (both meet her real problem):
named, since which of the two the seed's draws land on moves with every pick added before it."""


def _playing(seed: int, player: str, asked_by: str, *aims: tuple[str, str]):
    return play(library(), seed, player, MAY_FAIR_ENDS, using=pinned(PLAYERS[player], (*GRAN_ASKED_BY[asked_by], *aims)))


def per_pr_day(lib: Library) -> int:
    """The morning after the ending day: where a pull request's seeded runs stop. The year after it (the next year's nine
    nights, and the walk into the marsh it brings the players who renew every ring) is played by the nightly simulator,
    to `target_day`, and the Nine nights scene by `tests/ending_contract/test_nine_nights.py`."""
    endings = lib.content.endings
    return target_day(lib) if endings is None else min(target_day(lib), endings.day + 1)


WINDOWS = (range(0, 40), range(40, 120), range(120, 200), range(200, 10_000))
"""The days each test of a seeded run checks, so that each is under the per-test ceiling with room: the early days hold the
most steps. Each plays the run from the start, the days before its own unchecked, and stops where its own end."""


@pytest.mark.parametrize("window", WINDOWS, ids=lambda w: f"from day {w.start}")
@pytest.mark.parametrize("player", ["random", "diligent", "obliging"])
@pytest.mark.parametrize("seed", SEEDS)
def test_the_shipped_content_plays_with_no_invariant_broken(seed: int, player: str, window: range):
    run = play(library(), seed, player, min(window.stop, per_pr_day(library())), checked=window)
    assert run.failures == ()


REPLAYED_TO = 120
"""The day a seeded run's log is replayed to in a pull request: the replay costs about as much as the play again, and a
log's replay is the same pure `apply` on every day. The sweep's and the nightly's checked runs replay the whole year's."""


@pytest.mark.parametrize("player", ["random", "diligent", "obliging"])
@pytest.mark.parametrize("seed", SEEDS)
def test_a_seeded_run_reaches_its_day_and_plays_the_days_it_should(seed: int, player: str):
    """The run the window tests check, played to the end with nothing checked on the way: the days it played are those the
    content has."""
    run = play(library(), seed, player, per_pr_day(library()), checked=False)
    assert run.failures == ()
    ended = run.state.ending is not None and over(run.state, library().world())  # an ending's end card stops play
    assert run.state.day >= per_pr_day(library()) or ended
    walked = walk_day(run.state, library().world())  # the days after the dawn the shopkeeper walks into the marsh are never played; the dawn itself is reached
    days = [d for d in library().content.days.played if d.day <= run.state.day and (walked is None or d.day <= walked)]
    ungated = {d.day for d in days if any(when_of(library().world(), b) is None for beats in d.beats.values() for b in beats)}
    assert ungated <= run.readout.played_days <= {d.day for d in days}  # a branch's days come only on its branch
    assert run.readout.total() and run.readout.minutes > 0


def _ordinary_customers_remedies(run: Run) -> tuple[int, int]:
    """The remedies `run` made, and the hand-overs it took, for the ordinary customers' promises: a pool visit's reply that
    hands a remedy over."""
    world, pool = library().world(), library().content.customers
    assert pool is not None
    owed = {r.hands_over for v in library().content.visits if v.id in pool.visits for r in v.on_outcome.values() if r.hands_over}
    makes = {r.id for r in world.content.recipes if r.makes in owed}
    handed = sum(b in pool.visits and r != "none" and any(o.visit == b and o.owes for o in before.ledger)
                 for before, after in steps(run, world) if after is not None for b, r in after.results[len(before.results):])
    return sum(isinstance(c, Make) and c.recipe in makes for c in run.log), handed


@pytest.mark.parametrize("player", ["random", "diligent", "obliging"])
@pytest.mark.parametrize("seed", SEEDS)
def test_a_seeded_runs_log_replays_to_its_state(seed: int, player: str):
    run = play(library(), seed, player, min(REPLAYED_TO, per_pr_day(library())), checked=False)
    assert run.failures == () and run.log and check_replay(seed, run.log, library().world(), run.state) == []


def test_the_diligent_player_serves_the_commissions_and_lapses_none():
    run = play(library(), 1, "diligent", per_pr_day(library()), checked=False, using=pinned(PLAYERS["diligent"], (ALMSWOMAN_FREED, MAUD_RELEASED)))
    assert run.readout.diagnoses - run.readout.customers == 15 and run.readout.lapsed == 0  # Bryony's two, Wat's three, Lettice's four, Josiah's one, Abner's five
    assert run.readout.customers > 0  # and the ordinary customers who came
    assert run.readout.releasings == 7  # the almswoman, Gran at Nan's asking, Kit, and Maud's nights, yesterday, years and all
    eels_salted = dict(run.state.results)["wilf_eels"] == "traded"  # whether the hours at his visit allow the trade is the run's own
    customers_made, customers_handed = _ordinary_customers_remedies(run)
    assert customers_made > 0 and customers_handed > 0  # control: the ordinary customers' promises are in the run's counts
    assert (run.readout.makes - customers_made, run.readout.hand_overs - customers_handed) == (4 + eels_salted, 4)  # Bryony's and Jory's sleep tea, Josiah's fog syrup and Maud's angelica handed over, and Wilf's eels salted when taken


def test_wats_visit_is_told_what_the_chart_showed_with_nothing_broken():
    told = _playing(3, "diligent", "bryony_asked", ALMSWOMAN_FREED)
    assert told.failures == ()
    assert dict(told.state.results)["wat_kit_renewal"] == "wat_told" and keepings_paid(told.state) == 4  # Gran's, Mother Sedge's other two renewed once the almswoman is freed, and Bryony's at the May fair


def test_wats_visit_has_kits_keeping_renewed_and_threaded_with_nothing_broken():
    renewed = _playing(1, "obliging", "you_asked")
    assert renewed.failures == ()
    assert dict(renewed.state.results)["wat_kit_renewal"] == "kit_kept" and keepings_paid(renewed.state) == 4  # Kit's, Gran's, and two of Mother Sedge's: two share night 46


def test_mother_sedges_rings_play_to_the_day_the_last_ring_has_given_way_or_been_renewed():
    """A player who releases the almswoman, the one the chart shows kept for the wrong reason, renews the other two
    inside their slack days: it never waits past a ring it could renew, so no year-long wait lapses them."""
    run = play(library(), 1, "steered", 47, using=once_per_state(steered((("wat_sedge_rings", "alms_release"),))))
    assert run.failures == () and 47 <= run.state.day <= 80  # the skip after the crunch lands on Gran's visit
    assert dict(run.state.results)["wat_sedge_rings"] == "almswoman_freed"
    assert ("sedge_alms", "released") in run.state.released
    assert {h.ring for h in run.state.wall if h.due is not None and h.due > 60} >= {"sedge_ferry", "sedge_girl"}
    assert not [r for r, how in run.state.released if how == "lapsed"]


@pytest.mark.parametrize("asked_by", GRAN_ASKED_BY)
@pytest.mark.parametrize("player", ["diligent", "obliging"])
def test_gran_is_kept_whoever_asked(player: str, asked_by: str):
    run = _playing(1, player, asked_by)
    assert dict(run.state.results)["bryony_keep_gran"] == "gran_kept"
    assert [ring for ring, _ in run.state.asked].count("gran") == 1


@pytest.mark.parametrize("asked_by", GRAN_ASKED_BY)
def test_a_pinned_pick_is_taken_on_every_seed_and_leaves_the_rest_of_the_run_alone(asked_by: str):
    """Seeds 1 to 5 of the diligent player pick both ways unpinned; pinned, each takes the aimed one, and only the pick
    differs from the seed's own run."""
    for seed in range(1, 6):
        own = play(library(), seed, "diligent", 24, checked=False)
        pinned_run = play(library(), seed, "diligent", 24, using=pinned(PLAYERS["diligent"], GRAN_ASKED_BY[asked_by]), checked=False)
        assert [c.pick for c in pinned_run.log if isinstance(c, Choose)] == [asked_by]
        assert [c for c in own.log if not isinstance(c, Choose)] == [c for c in pinned_run.log if not isinstance(c, Choose)]


def test_a_seed_plays_the_same_every_time():
    first, again = (play(library(), 2, "random", 8) for _ in range(2))
    assert first.log == again.log and first.state == again.state and first.log


def test_seeds_differ():
    logs = {play(library(), seed, "random", 8).log for seed in range(1, 6)}
    assert len(logs) > 1


def test_every_shipped_case_solves_with_no_shortcut():
    assert check_cases(library()) == []


def test_what_cannot_be_checked_yet_is_named():
    """The riding scenes, Ebba's reports and the regulars' signs, go unchecked, named once a branch check that meets them
    runs in this worker (`branch_contract/test_sim.py`, in any order). A forager's price for a calling back's sundew is
    left to the acceptance fork, nightly (`sim/deadlines.py`, `sim/guarantee/`), named on import. The Assessor's scenes are checked in the sweep and the
    beats waiting on an ending nightly (`sim/scenes/`)."""
    assert set(NOT_CHECKED) <= {RIDING_UNSTEERED, SAVE_STATE_UNSTEERED}
    assert CALLING_WANTS in CHECKED_NIGHTLY


def test_the_command_line_prints_readouts_and_the_unchecked(capsys: pytest.CaptureFixture[str],
                                                           monkeypatch: pytest.MonkeyPatch):
    """One branch stands in for the full sweep, to keep under the ceiling (`branch_contract/test_sim.py` checks one per
    class), and the reach check over those few steered runs passes, since they reach little (`branch_contract/test_reached.py` checks
    it). The stand-in takes the library and the jobs alone, so a filter passed to `check_branches` here, which would drop branches
    from the nightly simulator, goes red."""
    def one_branch(lib: Library, *, jobs: int) -> tuple[Branch, ...]:
        return check_branches(lib, frozenset({"bryony_slept"}), jobs=jobs)

    monkeypatch.setattr(sim_main, "check_branches", one_branch)
    def one_name(lib: Library, *, jobs: int) -> tuple[Named, ...]:
        return check_names(lib, frozenset({"list_lettice_late"}), checked=False)  # the printing is under test, not the run's checks

    monkeypatch.setattr(sim_main, "check_names", one_name)
    def no_term_bands(lib: Library, world: World, *, jobs: int) -> list[Branch]:
        return []

    monkeypatch.setattr(sim_main, "check_term_bands", no_term_bands)
    def all_reached(world: World, runs: list[Run]) -> tuple[Failure, ...]:
        assert runs  # the one beat's branch runs and the one name's
        return ()

    monkeypatch.setattr(sim_main, "check_reached", all_reached)
    def all_said(world: World, runs: list[Run]) -> tuple[Failure, ...]:  # its own test: branch_contract/test_reached.py
        return ()

    monkeypatch.setattr(sim_main, "check_feast_lines", all_said)
    def news_said(world: World, said: frozenset[str], sweep: str = "pr") -> tuple[Failure, ...]:  # its own test: branch_contract/test_news_lines.py
        return ()

    monkeypatch.setattr(sim_main, "check_news_lines", news_said)
    monkeypatch.setattr(sim_main, "check_held_lines", news_said)
    def all_written(world: World, runs: tuple[Run, ...]) -> tuple[Failure, ...]:  # its own test: book_contract/test_arrival.py
        return ()

    monkeypatch.setattr(sim_main, "check_history", all_written)
    def no_climb(lib: Library, jobs: int) -> Climbed:  # its own test: branch_contract/test_assessor_reach.py
        return Climbed((), ())

    monkeypatch.setattr(sim_main, "check_assessor", no_climb)
    def no_pace(lib: Library, *, jobs: int) -> tuple[tuple[Run, ...], tuple[Failure, ...]]:  # its own tests: test_policies.py
        return (), ()

    monkeypatch.setattr(sim_main, "pace_failures", no_pace)
    def one_density(lib: Library, jobs: int) -> list[Density]:  # its own tests: marks_contract/test_mark_density.py
        return [Density("aims_one", 1, 20, 3, 3)]

    monkeypatch.setattr(sim_main, "measure_density", one_density)
    monkeypatch.setattr(sim_main, "load_floor", lambda: {"aims_one": 3})
    monkeypatch.setattr(sim_main, "load_content", library)  # the one the module already loaded, not the files again
    assert main(["--seeds", "1", "--days", "4"]) == 0
    out = capsys.readouterr().out
    for event in ("sim.day", "sim.run", "sim.name", "sim.vignettes", "sim.shop", "sim.reached", "sim.history", "sim.marks", "sim.done"):
        assert f"event={event}" in out
    assert out.count("event=sim.run") == 3 and "minutes=" in out  # each player
    assert "closed=" in out and "repeat_rate=" in out and "plain_pool=" in out


def test_the_reach_readout_prints_each_ending_beside_the_target_of_the_one_the_policy_aims_at(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
    """The runs themselves are the nightly job's; one hand-built run stands in to keep under the ceiling."""
    def one_run(lib: Library, seeds: int, *, jobs: int) -> list[Measured]:
        world = lib.world()
        ended = replace(new_game(1, world), ending=Reached("nine_nights", "patron", "sleep", None))
        reach = Reach()
        reach.add(Run(1, "p", 2, ended, (), (), Readout(minutes=750.0, customer_minutes=300.0), 0))
        policy = next(p for p in load_policies() if p.name == "aims_one")
        return [Measured(policy, "nine_nights", reach, ())]

    monkeypatch.setattr(sim_main, "measure", one_run)
    def news_said(world: World, said: frozenset[str], sweep: str) -> tuple[Failure, ...]:  # its own test: branch_contract/test_news_lines.py
        return ()

    monkeypatch.setattr(sim_main, "check_news_lines", news_said)
    assert main(["--reach", "--seeds", "1"]) == 0
    out = capsys.readouterr().out
    assert "policy=aims_one aim=nine_nights ending=nine_nights target=60 measured=100.0 runs=1" in out
    assert "ending=honest_prices target=- measured=0.0" in out and "ending=into_the_marsh target=- measured=0.0" in out
    assert "policy=aims_one aim=nine_nights ending=the_shop target=- measured=0.0" in out  # the shop's target stays null
    assert "ending=light target=- measured=0.0" in out  # the light version's target is the careful policy's
    assert "event=sim.hours policy=aims_one aim=nine_nights least=12.5 mean=12.5 most=12.5 customers=5.0 band=10-14 runs=1 hours_model=12.5 hours_measured=0.0 unpriced_kinds=0" in out
    assert "event=sim.done seeds=1 shard=1/1 floor=false reach=true endings=false imperfect=false violations=0" in out


@pytest.mark.parametrize(("seeds", "violations", "checked"), [(1, 0, "false"), (100, 1, "true")])
def test_reach_holds_are_judged_only_at_the_floors_seed_count(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, seeds: int, violations: int, checked: str):
    """A planted hold no run says fails at the floor's 100 seeds and is not judged, with the readout saying so, at any other."""
    def one_run(lib: Library, seeds: int, *, jobs: int) -> list[Measured]:
        return []

    def planted(world: World, said: frozenset[str], sweep: str) -> tuple[Failure, ...]:
        return (Failure(0, "reached", Violation(CONTENT_REACHED, "planted reach hold, said in no run"), ()),)

    monkeypatch.setattr(sim_main, "measure", one_run)
    def no_floor(rows: dict[str, tuple[int, int]], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
        return []

    def none_stale(world: World, said: frozenset[str]) -> tuple[Failure, ...]:
        return ()

    monkeypatch.setattr(reach_summary, "floor_failures", no_floor)
    monkeypatch.setattr(reach_summary, "check_news_lines", planted)
    monkeypatch.setattr(reach_summary, "check_held_lines", none_stale)
    assert main(["--reach", "--seeds", str(seeds)]) == violations
    assert f"event=sim.reach_holds seeds={seeds} floor_seeds=100 checked={checked} violations={violations}" in capsys.readouterr().out


def test_the_weighing_on_an_unplayed_thursday_stops_a_skip_and_is_played_that_afternoon() -> None:
    """Keepings every night from day one climb Cobb a stage a week; the first Thursday the shipped calendar leaves unplayed
    and he stands at a stage on is a stop, and its afternoon opens on his call and tells the stage (#715). The state is
    built, not played, so the case fails loudly, rather than passing untested, if the calendar has no such Thursday."""
    world = library().world()
    law = world.content.assessor
    assert law is not None and law.call is not None
    played = {d.day for d in world.content.days.played}
    found = [(own_day(state, world), state) for start in range(15, 60) if (state := on(start, tuple(range(1, start))))]
    day, state = next(((d, s) for d, s in found if d is not None and d not in played), (None, None))
    assert day is not None and state is not None, "no unplayed Thursday stage follows keepings every night"
    stage = next(c.stage for c in calls(replace(state, day=day), world) if c.day == day)
    assert stage is not None and own_scene(replace(state, day=day), world, day) == (law.call, stage.scene)
