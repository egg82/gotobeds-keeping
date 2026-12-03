"""The test shards (tests/shards.py) cover the suite exactly once, and the check that says so can fail. The collector is
a stand-in that reads `--ignore` and path arguments over a small tree, so the proof costs no real collection; the real one
is the `tests-cover` job."""
from pathlib import Path

from tests.shards import NAMED, REST, problems, shard_args

TESTS = Path(__file__).resolve().parents[1]
TREE = {"a": ["a/t::1", "a/t::2"], "b": ["b/t::1"], "c": ["c/t::1", "c/t::2"], "": ["top::1"]}


def fake_collect(args: list[str]) -> list[str]:
    paths = [a.removeprefix("tests/") for a in args if not a.startswith("--")] or ["tests"]
    ignored = {a.removeprefix("--ignore=tests/") for a in args if a.startswith("--ignore=")}
    return [i for d, ids in TREE.items() if d not in ignored and ("tests" in paths or d in paths) for i in ids]


def test_a_named_directory_is_a_directory_in_one_shard():
    named = [d for dirs in NAMED.values() for d in dirs]
    assert len(named) == len(set(named)), "a directory named by two shards"
    assert all((TESTS / d).is_dir() for d in named), "a named shard directory that does not exist"
    assert REST not in NAMED


def test_the_catch_all_ignores_exactly_the_named_directories():
    rest = shard_args()[REST]
    assert rest[0] == "tests"
    assert sorted(rest[1:]) == sorted(f"--ignore=tests/{d}" for dirs in NAMED.values() for d in dirs)


def test_shards_that_split_the_tree_with_a_catch_all_cover_it():
    shards = {"x": ["tests/a"], "y": ["tests/b"], REST: ["tests", "--ignore=tests/a", "--ignore=tests/b"]}
    assert problems(shards, fake_collect) == []


def test_a_directory_no_shard_runs_goes_red():
    shards = {"x": ["tests/a"], REST: ["tests", "--ignore=tests/a", "--ignore=tests/c"]}
    found = problems(shards, fake_collect)
    assert len(found) == 1 and found[0].startswith("in no shard (2)")


def test_a_directory_two_shards_run_goes_red():
    shards = {"x": ["tests/a"], "y": ["tests/a", "tests/b"], REST: ["tests", "--ignore=tests/a", "--ignore=tests/b"]}
    found = problems(shards, fake_collect)
    assert len(found) == 1 and found[0].startswith("in more than one shard (2)")


def test_an_empty_whole_collection_is_a_failure_not_a_pass():
    assert problems({"x": ["tests/a"]}, lambda args: []) == ["the unsharded collection found no tests"]
