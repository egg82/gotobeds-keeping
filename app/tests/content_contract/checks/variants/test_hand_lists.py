"""The bases that still step aside by hand are held (`content/variants/hand_lists.py`, `hand_listed.json`): a base not in
the ledger fails, so a new one is written with `variants`; an entry that is no longer hand-listed fails, so the ledger
only shrinks. On main at 362d7e6 the detector finds 46 beat pairs on 40 bases."""
from collections import Counter

from gotobeds_app.content.variants.hand_lists import Group, HandListed, beat_ids, groups_of, hand_listed, held
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine import When
from gotobeds_app.services import shipped
from tests.content.regulars.test_stepping_aside import KEPT_SILENT

CLASSES = {"kept_silent", "inexpressible", "unreached"}
Key = tuple[str, str]


def _problems(found: list[HandListed], ledger: list[dict[str, str]]) -> tuple[set[Key], set[Key]]:
    """The hand-listed (base, beat) pairs the ledger lacks, and the ledger's that are no longer hand-listed."""
    have = {(f.base, f.beat) for f in found}
    held_keys = {(r["base"], r["beat"]) for r in ledger}
    return have - held_keys, held_keys - have


def _shipped() -> list[HandListed]:
    lib = shipped()
    cache: dict[str, frozenset[str]] = {}

    def states(beat: str) -> frozenset[str]:
        if beat not in cache:
            cache[beat] = frozenset(beat_states(lib.content, lib.threadings, lib.unthreadings, beat, lib.callings, lib.forgettings))
        return cache[beat]

    return hand_listed(beat_ids(lib.content), groups_of(lib.world()), states)


def test_every_hand_listed_base_is_in_the_ledger_and_every_ledger_entry_is_hand_listed() -> None:
    found = _shipped()
    assert found, "the detector saw no hand-listed base, so it can no longer see them"
    new, stale = _problems(found, held())
    assert (sorted(new), sorted(stale)) == ([], []), "new: write it with `variants`; stale: delete its ledger row"


def test_each_ledger_row_has_a_class_and_kept_silent_is_the_decisions_list() -> None:
    rows = held()
    assert {r["class"] for r in rows} <= CLASSES
    assert len({(r["base"], r["beat"]) for r in rows}) == len(rows)
    assert {r["base"] for r in rows if r["class"] == "kept_silent"} == {base for base, _, _ in KEPT_SILENT}, Counter(
        r["class"] for r in rows)


BEATS = {"ann": frozenset({"a", "b", "c", "unmet"}), "gate": frozenset({"x", "y"})}


def _plant(base_states: tuple[str, ...], variant_states: tuple[str, ...]) -> list[Group]:
    return [("slot", "day 1 morning", [("base", When("ann", base_states)), ("variant", When("ann", variant_states))])]


def _detect(groups: list[Group]) -> list[HandListed]:
    return hand_listed(set(BEATS), groups, BEATS.__getitem__)


def test_a_planted_hand_listed_base_is_found_and_goes_red_when_the_ledger_lacks_it() -> None:
    found = _detect(_plant(("b", "c"), ("a",)))
    assert [(f.base, f.beat, sorted(f.gap)) for f in found] == [("base", "ann", ["unmet"])]
    assert _problems(found, []) == ({("base", "ann")}, set())


def test_a_ledger_row_whose_base_is_no_longer_hand_listed_goes_red_as_stale() -> None:
    row = {"base": "base", "beat": "ann", "class": "unreached"}
    assert _problems(_detect(_plant(("b", "c"), ("a",))), [row]) == (set(), set())
    gone = _detect(_plant(("b",), ("a",)))
    assert gone == [], "a base naming one state is not a hand list"
    assert _problems(gone, [row]) == (set(), {("base", "ann")})


def test_a_base_that_leaves_out_a_settled_state_is_not_counted_and_one_that_names_every_state_is_not() -> None:
    assert _detect(_plant(("a", "b"), ("unmet",))) == [], "c is left out and is settled: the writers' choice, not a gap"
    assert _detect(_plant(("a", "b", "c", "unmet"), ("a",))) == [], "a base naming every state needs no variant"
