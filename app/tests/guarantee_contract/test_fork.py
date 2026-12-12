"""The acceptance fork (`sim/guarantee/`): work accepted at the counter is forked, and a fork that can't finish it alone
by its due day fails `work_guaranteed`, naming what was never held and where its source was refused. The world is the
calling tests' Pat, owed Lettice's bottle, which uses up a sundew only Pat forages, while she is at the counter."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import Library
from gotobeds_app.content.callings import BottleCalling
from gotobeds_app.engine import SLOT_HOURS, Choose, EndSlot, Serve, Slot, State, World, apply, content_from_data, new_game
from gotobeds_app.sim import Violation, play
from gotobeds_app.sim import main as sim_main
from gotobeds_app.sim import run as run_module
from gotobeds_app.sim.guarantee import Checked, check_accepted
from gotobeds_app.sim.players import PLAYERS
from gotobeds_app.sim.players.imperfect import IMPERFECT, SLIPS
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies import runs as policy_runs
from gotobeds_app.sim.guarantee import runs as guarantee_runs
from gotobeds_app.sim.guarantee.fork import fork_at
from gotobeds_app.sim.sweep.shard import Shard, use
from tests.back_room_contract.build import Case
from tests.back_room_contract.test_call import call_content
from tests.minigames.bottle.sample import first, lettice
from tests.sim_contract.lib import library
from tests.visits_contract.build import calendar, to_counter


CALLINGS = {"first": BottleCalling("band", first()), "lettice": BottleCalling("jory", lettice())}
LIB = replace(library(), callings=CALLINGS)


def _world(wants: list[str] | None = None, again: bool = True) -> World:
    """Pat's day-1 visit, then (with `again`) a chat on day 2 that brings her back to the counter; her sundew forage
    comes at once and wants `wants` in return."""
    data: dict[str, Any] = call_content()
    data["remedies"] = [{"id": "tea", "name": "Tea", "source": "draft"}]
    data["visits"].append({"id": "v_chat", "villager": "pat", "kind": "diagnosis", "source": "draft", "case": "case",
                           "request": ["l"], "on_outcome": data["visits"][0]["on_outcome"]})
    if again:
        data["days"]["played"].append({"day": 2, "morning": ["v_chat"], "afternoon": [], "night": [], "source": "draft"})
    data["sourcing"] = [{"id": "ask_pat", "name": "Ask Pat", "from": {"kind": "forage", "villager": "pat"}, "hours": 1,
                         "brings": {"sundew": 1}, "source": "draft", **({"wants": wants} if wants else {})}]
    return World(calendar(), content_from_data(data), {"case": Case()}, {}, {}, CALLINGS)


def _accepted(w: World) -> tuple[State, State]:
    before = new_game(1, w)
    return before, apply(before, Serve("v_pat", "c1", "real"), w)


def test_work_whose_sundew_comes_back_to_the_counter_in_time_is_quiet() -> None:
    w = _world()
    assert check_accepted(*_accepted(w), LIB, w) == []


def test_work_whose_only_forager_has_gone_fails_naming_the_sundew() -> None:
    w = _world(again=False)
    [found] = check_accepted(*_accepted(w), LIB, w)
    assert found.invariant == "work_guaranteed"
    assert found.detail.startswith("v_pat taken day 1 morning, due 3: sundew never held (ask_pat never offered)")


def test_a_forager_wanting_what_the_shop_cannot_have_fails_and_one_it_holds_is_quiet() -> None:
    w = _world(wants=["tea"])
    [found] = check_accepted(*_accepted(w), LIB, w)
    assert "ask_pat 2m:not_in_stock" in found.detail
    before, after = _accepted(w)
    assert check_accepted(before, replace(after, stock=(("tea", 1),)), LIB, w) == []


def test_the_sundew_on_the_shelf_or_work_already_owed_is_quiet() -> None:
    w = _world(again=False)
    before, after = _accepted(w)
    assert check_accepted(before, replace(after, stock=(("sundew", 1),)), LIB, w) == []
    assert check_accepted(after, apply(after, EndSlot(), w), LIB, w) == [], "nothing newly accepted"


def test_the_fork_drops_the_other_promises_and_keeps_the_rest() -> None:
    w = _world()
    _, after = _accepted(w)
    other = replace(after.ledger[0], visit="v_other")
    open_one = replace(after.ledger[0], visit="v_open", calls=None, outcome=None)
    forked = fork_at(replace(after, ledger=(*after.ledger, other, open_one)), "v_pat")
    assert [o.visit for o in forked.ledger] == ["v_pat", "v_open"]


@pytest.mark.parametrize("slip", sorted(SLIPS))
def test_each_slip_plays_with_its_acceptances_forked(slip: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """On the diligent player, which takes work by day 3; every slip wraps every seeded player the same way."""
    name = f"{slip}:diligent"
    forked: list[str] = []

    def seen(before: State, after: State, lib: Library, w: World) -> Checked:
        forked.extend(o.visit for o in after.ledger if o.promised and o not in before.ledger)
        return Checked([Violation("work_guaranteed", "planted")] if forked else [], 0)
    monkeypatch.setattr(run_module, "accepted", seen)
    run = play(library(), 1, name, 3, using=IMPERFECT[name], forks=True)
    assert forked and [f.violation.detail for f in run.failures] == ["planted"], "the first acceptance is forked"
    assert not play(library(), 1, name, 3, using=IMPERFECT[name]).failures, "forks are off unless asked for"


class Stop(Exception):
    pass


def test_every_slip_wraps_every_seeded_player() -> None:
    assert sorted(IMPERFECT) == sorted(f"{s}:{p}" for s in SLIPS for p in PLAYERS)


def test_the_seeded_sweep_and_the_policies_play_with_forks(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[bool] = []

    def recorded(*args: Any, **kwargs: Any) -> Any:
        asked.append(kwargs.get("forks", False))
        raise Stop
    for module in (sim_main, policy_runs):
        monkeypatch.setattr(module, "play", recorded)
    with pytest.raises(Stop):
        sim_main.seeded(library(), (1, 2))
    with pytest.raises(Stop):
        policy_runs.measure(library(), 1, only=frozenset({load_policies()[0].name}))
    assert asked == [True, True]


@pytest.mark.parametrize(("day", "ask"), [(261, "josiah_shawl"), (163, "hob_moss")])
def test_a_sundew_calling_taken_with_nothing_on_the_shelf_can_be_finished(day: int, ask: str) -> None:
    """The two asks Wat's browband brings, each taken the morning Bryony comes by that afternoon, by a shop that holds
    nothing and has never made a sleep tea: her sundew is in reach that afternoon."""
    w = library().world()
    start = replace(new_game(2, w), day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING],
                    stock=(), results=(("wat_teaches_calling", "browband_called"),))
    before = to_counter(start, w, ask)
    after = apply(before, Choose(ask, f"{ask}_owed"), w)
    assert check_accepted(before, after, library(), w) == []


def test_the_imperfect_players_run_on_their_own_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[tuple[int, int]] = []

    def runs(lib: Library, seeds: int, target: int, jobs: int = 1) -> list[Any]:
        asked.append((seeds, jobs))
        return []
    monkeypatch.setattr(sim_main, "imperfect_runs", runs)
    assert sim_main.main(["--imperfect", "--seeds", "2", "--jobs", "3"]) == 0
    assert asked == [(2, 3)]


def test_shards_play_each_imperfect_run_once(monkeypatch: pytest.MonkeyPatch) -> None:
    def played_job(library: Library, job: tuple[str, int, int]) -> tuple[str, int, int]:
        return job
    monkeypatch.setattr(guarantee_runs, "_played", played_job)
    played: list[Any] = []
    try:
        for index in range(3):
            use(Shard(index, 3))
            played += guarantee_runs.imperfect_runs(library(), 4, 9)
    finally:
        use(Shard())
    assert sorted(played) == sorted((name, seed, 9) for name in IMPERFECT for seed in range(1, 5))
