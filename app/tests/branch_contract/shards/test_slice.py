"""A pull request's slice of the sweep and the floor (`sim/sweep/slice.py`): the first run of each kind, the runs the change
touches up to the cap, the rest counted by kind for the nightly, and `mine` playing and recording only the slice's runs."""
from collections.abc import Iterator
from pathlib import Path

import pytest

from gotobeds_app.sim.sweep.shard import Shard, fresh, mine, recorded, sliced, use
from gotobeds_app.sim.sweep.slice import KIND_MODULES, SIM, Slice, Touched, kind

ROOT = Path(__file__).resolve().parents[4]
NAMES = ["branch:a:x", "branch:b:x", "branch:c:y", "trust:a:close", "trust:d:close", "pace:yes:a", "nine_nights", "way:wat"]


@pytest.fixture(autouse=True)
def whole_again() -> Iterator[None]:
    fresh()
    yield
    sliced(None)
    use(Shard())
    fresh()


def test_an_untouched_slice_plays_the_first_of_each_kind():
    picked = Slice(Touched(), cap=10)
    assert [NAMES[i] for i in picked.keep(NAMES)] == ["branch:a:x", "trust:a:close", "pace:yes:a", "nine_nights", "way:wat"]
    assert (picked.kept, picked.met, picked.added, picked.left.total()) == (5, 8, 0, 0)
    assert kind("nine_nights") == "ending" and kind("way:wat") == "way"


def test_a_touched_id_adds_every_run_naming_it_and_a_touched_module_its_whole_kind():
    by_id = Slice(Touched(ids=frozenset({"c", "d"})), cap=10)
    assert [NAMES[i] for i in by_id.keep(NAMES)] == ["branch:a:x", "branch:c:y", "trust:a:close", "trust:d:close", "pace:yes:a",
                                                     "nine_nights", "way:wat"]
    by_module = Slice(Touched(paths=(f"{SIM}branches/check.py",)), cap=10)
    assert sum(NAMES[i].startswith(("branch:", "trust:")) for i in by_module.keep(NAMES)) == 5


def test_the_touched_runs_past_the_cap_are_counted_by_kind_not_played():
    picked = Slice(Touched(paths=(f"{SIM}branches/check.py",)), cap=1)
    kept = [NAMES[i] for i in picked.keep(NAMES)]
    assert "branch:b:x" in kept and "branch:c:y" not in kept and "trust:d:close" not in kept
    assert picked.added == 1 and dict(picked.left) == {"branch": 1, "trust": 1}


def test_mine_plays_and_records_only_the_slice_and_shards_it():
    steers = [(1, n) for n in NAMES]
    sliced(Slice(Touched(), cap=0).keep)
    assert [NAMES[i] for i in mine(steers)] == ["branch:a:x", "trust:a:close", "pace:yes:a", "nine_nights", "way:wat"]
    every, owned = recorded()
    assert len(every) == len(owned) == 5
    fresh()
    halves: list[int] = []
    for index in (0, 1):
        use(Shard(index, 2))
        halves += mine(steers)
    assert sorted(halves) == [0, 3, 5, 6, 7]


def test_every_kind_s_modules_are_on_disk():
    assert {"branch", "name", "pace", "marks", "assessor", "ending", "way", "taking"} <= KIND_MODULES.keys()
    missing = [m for ms in KIND_MODULES.values() for m in ms if not (ROOT / m).exists()]
    assert missing == []
