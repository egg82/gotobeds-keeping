"""Saves contract: a build older than a save's last writer neither reads nor writes it (Unavailable "newer_build")."""
import pytest

from gotobeds_app.saves.interface import Unavailable
from tests.saves_contract.world import World, cmd


def written_by(world: World, release: int) -> tuple[int, int]:
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    world.make_saves(release).append(a, s, 0, [cmd("by-newer-build")])
    return a, s


def test_an_older_build_cannot_load_or_append_to_a_newer_builds_save(world: World):
    a, s = written_by(world, 5)
    old = world.make_saves(4)
    with pytest.raises(Unavailable) as loaded:
        old.load(a, s)
    assert loaded.value.reason == "newer_build"
    with pytest.raises(Unavailable) as appended:
        old.append(a, s, 1, [cmd("old-build")])
    assert appended.value.reason == "newer_build"
    assert [c.kind for c in world.make_saves(5).load(a, s).commands] == ["by-newer-build"]


def test_the_same_or_a_newer_build_can_read_and_write(world: World):
    a, s = written_by(world, 5)
    assert world.make_saves(5).load(a, s).info.commands == 1
    assert world.make_saves(6).load(a, s).info.commands == 1
    assert world.make_saves(6).append(a, s, 1, [cmd("by-six")]).commands == 2
    with pytest.raises(Unavailable):
        world.make_saves(5).append(a, s, 2, [cmd("by-five")])


def test_each_append_records_the_writers_release(world: World):
    a, s = written_by(world, 5)
    world.make_saves(7).append(a, s, 1, [cmd("by-seven")])
    with pytest.raises(Unavailable):
        world.make_saves(6).load(a, s)
    assert world.make_saves(7).load(a, s).info.commands == 2

