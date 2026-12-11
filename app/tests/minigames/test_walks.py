"""The guided First a case plays when it authors none (`bottle.walk`, `ring.walk`, `unthread.walk`, `forget.walk`): every
shipped case that can be the first of its working has one, it is sound under the minigame's own guide check, the winner it
follows is the same on every call, and each commit line starts with its button's label."""
import re
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.minigames import bottle, forget, ring
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.services import shipped

LIB = shipped()
VOCABULARY = Path(__file__).resolve().parents[2] / "client" / "src" / "actions" / "vocabulary.ts"


def _labels() -> dict[str, str]:
    """Each working control's label in the client's vocabulary, read as data: `id: { label: fixed('Label'), ...`."""
    found = dict(re.findall(r"^\s+(\w+): \{ label: fixed\('([^']+)'\)", VOCABULARY.read_text(), re.M))
    assert {"seal", "tie_off", "unthread", "light_bundle", "bind_bundle"} <= set(found), "the probe read no labels"
    return found


def _cases() -> list[tuple[str, Any, Any, str]]:
    """(id, case, walk, the commit control's action id) for every shipped case with a walk to derive."""
    out: list[tuple[str, Any, Any, str]] = []
    out += [(i, c.case, bottle.walk(c.case), "seal") for i, c in LIB.callings.items()]
    out += [(i, c, ring.walk(c), "tie_off") for i, c in LIB.threadings.items()]
    out += [(i, u.case, unthread.walk(u.case), "unthread") for i, u in LIB.unthreadings.items()]
    out += [(i, c, forget.walk(c), "bind_bundle" if c.smoke else "light_bundle") for i, c in LIB.forgettings.items()]
    return out


@pytest.mark.parametrize("case_id, case, walk, button", _cases(), ids=lambda x: x if isinstance(x, str) and "_" in x else "")
def test_a_walk_exists_and_ends_on_its_buttons_label(case_id: str, case: Any, walk: Any, button: str) -> None:
    assert walk is not None, case_id
    last = walk.steps[-1]
    assert last.do.startswith(_labels()[button]), (case_id, last.do)
    assert walk.done == ""


def _sound(check: Any, case: Any, walk: Any) -> bool:
    return walk is not None and check(case, walk) == ()


def test_every_derived_walk_is_sound_for_its_case() -> None:
    assert all(_sound(bottle.check_guide, c.case, bottle.walk(c.case)) for c in LIB.callings.values())
    assert all(_sound(ring.check_guide, t, ring.walk(t)) for t in LIB.threadings.values())
    assert all(_sound(unthread.check_guide, u.case, unthread.walk(u.case)) for u in LIB.unthreadings.values())
    assert all(_sound(forget.check_guide, f, forget.walk(f)) for f in LIB.forgettings.values())
    assert not _sound(bottle.check_guide, LIB.callings["hob_dairy"].case, bottle.walk(LIB.callings["wat_browband"].case)), \
        "the check can fail: a walk for another case is not sound here"


def test_the_bottle_walk_follows_the_winner_that_lists_first_on_the_board() -> None:
    case = LIB.callings["hob_dairy"].case
    walk = bottle.walk(case)
    assert walk is not None and bottle.walk(case) == walk
    assert [s.act for s in walk.steps] == [bottle.Add("own_water"), bottle.Add("pins"), bottle.Add("honey"), bottle.Seal()]
    assert [s.why for s in walk.steps[:3]] == [case.item(i).rule for i in ("own_water", "pins", "honey")]
    assert len(bottle.winners(case)) == 2  # the other winner has the honey under the pins


def test_a_smoke_light_step_says_loose_end_and_a_keeping_says_light() -> None:
    smoke = forget.walk(LIB.forgettings["bells_sickroom"])
    keeping = forget.walk(LIB.forgettings["wilf_agnes"])
    assert smoke is not None and keeping is not None
    assert smoke.steps[0].do.startswith("Leave the loose end") and keeping.steps[0].do.startswith("Light")


def test_a_one_tap_releasing_keeps_no_guide_and_a_surface_releasing_gets_the_walk() -> None:
    assert hanging(LIB.unthreadings["gran_undone"].case, (), ()).guide is None
    assert hanging(LIB.unthreadings["sedge_girl_release"].case, (), ()).guide is not None
    assert hanging(LIB.unthreadings["maud_whole"].case, ("x",), ()).guide is None  # not on the ring as first hung


def test_the_probe_can_return_a_label_it_did_not_expect() -> None:
    assert _labels()["seal"] == "Seal it"
