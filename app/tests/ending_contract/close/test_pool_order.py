"""The epilogue pool's order follows its rule (docs/decisions/endings.md, "The ending acknowledges what the player did,
then ends"): groups come by kind, and a group's kind is a field on the group, never read from its ids."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import close_chosen
from gotobeds_app.engine.content.model_endings import POOL_KINDS, Close
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import fixed, shipped_world

CONTROL = (("bryony_keep_gran", "you_asked"), ("nan_undo_gran", "gran_freed"), ("lettice_forget", "declined"),
           ("wat_kit_grow", "kit_grows"), ("wat_sedge_rings", "almswoman_freed"), ("abner_maud_changing", "maud_changing"),
           ("bryony_called_it_off", "seen"))
"""Playtest 5's control close on seed 1: Gran freed, Lettice's forgetting declined, Kit grows, the almswoman released,
Maud changing, and Bryony's wedding off."""


def _close() -> Close:
    endings = shipped_world().content.endings
    assert endings is not None and endings.close is not None
    return endings.close


def test_every_pool_group_has_a_kind_and_the_kinds_come_in_the_rules_order():
    kinds = [g.kind for g in _close().pool]
    assert all(k in POOL_KINDS for k in kinds), kinds
    assert set(kinds) == set(POOL_KINDS), "every kind is used, so the order below covers each"
    assert kinds == sorted(kinds, key=POOL_KINDS.index)


def test_the_finale_groups_carry_no_kind():
    assert all(g.kind is None for g in _close().finale)


def test_the_control_close_plays_both_refusals_with_every_release_held():
    w = shipped_world()
    state = replace(fixed("nine_nights", "patron", "light", results=CONTROL), learned=(("list_bryony_tom", 200),))
    played = close_chosen(state, w, "nine_nights")
    assert "epi_lettice_refused_warm" in played and "epi_wedding_off_warm" in played


JOSIAH = {"declined": "refused", "shawl_called": "shawl", "left": "unanswered", "none": "promise"}
"""Where Josiah's shawl stands, and the epilogue pair that tells it: `none` is the promise let lapse, which an ask visit records
only for its owing pick, and `left` is the ask put off."""
MARSH = {k: v for k, v in JOSIAH.items() if v in ("refused", "shawl")}
"""The marsh tells only his refusal and the shawl called: no run into the marsh let his promise lapse or put his ask off
(#1089)."""


@pytest.mark.parametrize(("ending", "kind", "suffix"), [("nine_nights", "patron", "warm"), ("into_the_marsh", "marsh", "marsh")])
@pytest.mark.parametrize("standing", [*JOSIAH, "unmet", "owed"])
def test_no_save_hears_two_of_josiah_s_lines_across_the_pool(ending: str, kind: str, suffix: str, standing: str):
    w = shipped_world()
    state = fixed(ending, kind, "years", results=(("josiah_shawl", standing),))
    lines = JOSIAH if suffix == "warm" else MARSH
    ours = [s for g in _close().pool for s in g.scenes if s.startswith("epi_josiah_") and s.endswith(suffix)]
    assert set(ours) == {f"epi_josiah_{x}_{suffix}" for x in lines.values()}
    told = [s for s in ours if comes(state, w, s)]
    assert told == ([f"epi_josiah_{lines[standing]}_{suffix}"] if standing in lines else [])


MOSS = {"moss_called": "epi_moss_{}", "declined": "epi_moss_refused_{}", "left": "epi_moss_left_{}", "none": "epi_moss_lapsed_{}"}
"""Where Hob's asking after Moss stands, and the epilogue that tells it (`none` is the promise let lapse, as for Josiah)."""


@pytest.mark.parametrize(("ending", "kind", "suffix"), [("nine_nights", "patron", "warm"), ("into_the_marsh", "marsh", "marsh")])
@pytest.mark.parametrize("standing", [*MOSS, "unmet", "owed"])
def test_moss_s_group_tells_each_way_the_asking_went_once_and_no_other(ending: str, kind: str, suffix: str, standing: str):
    w = shipped_world()
    state = fixed(ending, kind, "years", results=(("hob_moss", standing),))
    group = next(g.scenes for g in _close().pool if "epi_moss_warm" in g.scenes)
    told = [s for s in group if comes(state, w, s)]
    assert told == ([MOSS[standing].format(suffix)] if standing in MOSS else [])
