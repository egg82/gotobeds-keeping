"""A content id some release shipped, of a kind a checkpoint can hold, never leaves the content unless an upgrade step
retires it (`engine/stored/upgrades.py`, `Step.removes`): a checkpoint holding it would otherwise point at nothing.
`ids.json` is the record of what shipped (`held.py`)."""
from gotobeds_app import engine
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.services import shipped
from tests.checkpoint_contract.held import FREE, HELD, KINDS, ids_now, manifest, stranded, string_paths, unlisted

GROW = "grow the record of shipped ids (in app/): python -m tests.checkpoint_contract.write ids"
RETIRE = "a removed id a checkpoint can hold needs an upgrade step that handles it and names it in Step.removes"


def test_every_string_a_state_stores_is_classified_once():
    paths = string_paths(engine.State)
    assert len(paths) > 20, "the walk would pass on nothing"
    assert [p for p in paths if (p in HELD) == (p in FREE)] == []
    assert sorted(set(HELD) | set(FREE)) == sorted(paths)


def test_every_kind_named_is_read_from_the_content_and_has_ids():
    named = {k for kinds in HELD.values() for k in kinds} | set(upgrades.retired())
    assert named <= set(KINDS) and set(KINDS) <= {k for kinds in HELD.values() for k in kinds}
    assert all(ids_now(shipped().world()).values())


def test_the_record_holds_every_shipped_id():
    assert unlisted(manifest(), ids_now(shipped().world())) == {}, GROW


def test_no_shipped_id_is_gone_unless_a_step_retires_it():
    assert stranded(manifest(), ids_now(shipped().world()), upgrades.retired()) == {}, RETIRE


def test_planted_a_removed_id_is_stranded_until_a_step_retires_it_and_a_new_one_is_unlisted():
    shipped_ids = {"beat": {"a", "b"}, "ring": {"r"}}
    now = {"beat": {"a", "c"}, "ring": {"r"}}
    assert stranded(shipped_ids, now, {}) == {"beat": {"b"}}
    assert stranded(shipped_ids, now, {"beat": {"b"}}) == {}
    assert stranded(shipped_ids, now, {"ring": {"b"}}) == {"beat": {"b"}}
    assert unlisted(shipped_ids, now) == {"beat": {"c"}}
    assert unlisted(now, now) == {}


def test_planted_an_unclassified_string_on_a_state_is_found():
    from dataclasses import dataclass

    @dataclass(frozen=True)
    class Grown:
        held: tuple[str, ...]
        new: str | None

    assert string_paths(Grown) == ["held[]", "new"]
