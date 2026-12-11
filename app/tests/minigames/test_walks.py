"""The guided First a case plays when it authors none (`bottle.walk`, `ring.walk`, `forget.walk`): every
shipped case that can be the first of its working has one, it is sound under the minigame's own guide check, the winner it
follows is the same on every call, and each commit line starts with its button's label."""
import re
from pathlib import Path
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.minigames import bottle, forget, ring
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.services import shipped
from tests.minigames.unthread import sample as unthread_sample

LIB = shipped()
VOCABULARY = Path(__file__).resolve().parents[2] / "client" / "src" / "actions" / "vocabulary.ts"
BUNDLE = Path(__file__).resolve().parents[2] / "client" / "src" / "forgetting" / "draw" / "bundle.ts"


def _find(pattern: str, text: str) -> tuple[str, ...]:
    found = re.search(pattern, text)
    assert found, f"the client no longer matches {pattern}"
    return found.groups()


def _labels() -> dict[str, str]:
    """Each control a walk step points at that has a label, read from the client as data: the commit buttons from the
    vocabulary (`id: { label: fixed('Label'), ...`), the herb tools and the cut tie's aria label from the bundle's draw."""
    found = dict(re.findall(r"^\s+(\w+): \{ label: fixed\('([^']+)'\)", VOCABULARY.read_text(), re.M))
    bundle = BUNDLE.read_text()
    loose, light = _find(r"const light = ui\.table\.everyday \? '([^']+)' : '([^']+)'", bundle)
    found.update({"loose": loose, "light": light})
    found["wet"] = _find(r"kind: 'wet', herb: h\.id \}, [^,]+, '([^']+)'", bundle)[0]
    found["cut"] = _find(r"`(Cut) the tie between", bundle)[0]
    assert {"seal", "tie_off", "unthread", "light_bundle", "bind_bundle", "loose", "light", "wet", "cut"} <= set(found), "the probe read no labels"
    return found


def _label_of(case: Any, step: Any) -> str | None:
    """The action id of the control `step` points at when it has a label, else None (an item or a charm is told by its name)."""
    act = step.act
    if isinstance(case, unthread.Case):
        return "unthread" if isinstance(act, ring.Commit) else None
    if isinstance(act, (bottle.Seal, ring.Commit)):
        return "seal" if isinstance(act, bottle.Seal) else "tie_off"
    if isinstance(act, forget.Commit):
        return "bind_bundle" if case.smoke else "light_bundle"
    if isinstance(act, forget.Light):
        return "loose" if case.smoke else "light"
    return "wet" if isinstance(act, forget.Wet) else "cut" if isinstance(act, forget.Cut) else None


def _cases() -> list[tuple[str, Any, Any]]:
    """(id, case, walk) for every shipped case with a walk to derive."""
    out: list[tuple[str, Any, Any]] = []
    out += [(i, c.case, bottle.walk(c.case, c.everyday)) for i, c in LIB.callings.items()]
    out += [(i, c, ring.walk(c)) for i, c in LIB.threadings.items()]
    out += [(i, u.case, unthread.walk(u.case)) for i, u in LIB.unthreadings.items()]
    out += [(i, c, forget.walk(c)) for i, c in LIB.forgettings.items()]
    return out


@pytest.mark.parametrize("case_id, case, walk", _cases(), ids=lambda x: x if isinstance(x, str) and "_" in x else "")
def test_a_walk_exists_and_every_labelled_step_says_its_controls_label(case_id: str, case: Any, walk: Any) -> None:
    assert walk is not None, case_id
    labelled = [(step, _label_of(case, step)) for step in walk.steps]
    assert all(label is None or _labels()[label].lower() in step.do.lower() for step, label in labelled), \
        (case_id, [step.do for step in walk.steps])
    assert labelled[-1][1] is not None and walk.done == ""


def test_the_label_check_can_fail() -> None:
    walk = bottle.walk(LIB.callings["hob_dairy"].case, True)
    assert walk is not None and _label_of(LIB.callings["hob_dairy"].case, walk.steps[-1]) == "seal"
    assert _labels()["seal"].lower() not in "Tie off the thread.".lower()


def _sound(check: Any, case: Any, walk: Any) -> bool:
    return walk is not None and check(case, walk) == ()


def test_every_derived_walk_is_sound_for_its_case() -> None:
    assert all(_sound(bottle.check_guide, c.case, bottle.walk(c.case, c.everyday)) for c in LIB.callings.values())
    assert all(_sound(ring.check_guide, t, ring.walk(t)) for t in LIB.threadings.values())
    assert all(_sound(unthread.check_guide, u.case, unthread.walk(u.case)) for u in LIB.unthreadings.values())
    assert all(_sound(forget.check_guide, f, forget.walk(f)) for f in LIB.forgettings.values())
    assert not _sound(bottle.check_guide, LIB.callings["hob_dairy"].case, bottle.walk(LIB.callings["wat_browband"].case)), \
        "the check can fail: a walk for another case is not sound here"


def test_the_bottle_walk_follows_the_winner_that_lists_first_on_the_board() -> None:
    case = LIB.callings["tom_door"].case
    walk = bottle.walk(case)
    assert walk is not None and bottle.walk(case) == walk
    assert [s.act for s in walk.steps] == [bottle.Add("own_water"), bottle.Add("shaving"), bottle.Add("honey"), bottle.Seal()]
    assert all(s.why.startswith("When it's done: ") for s in walk.steps[:3])
    assert len(bottle.winners(case)) == 2  # the other winner has the honey under the shaving


def test_a_smoke_light_step_says_loose_end_and_a_keeping_says_light() -> None:
    smoke = forget.walk(LIB.forgettings["bells_sickroom"])
    keeping = forget.walk(LIB.forgettings["wilf_agnes"])
    assert smoke is not None and keeping is not None
    assert smoke.steps[0].do.startswith("Leave the loose end") and keeping.steps[0].do.startswith("Light")


def test_a_releasing_with_a_board_and_no_authored_guide_gets_the_walk_on_the_ring_as_met() -> None:
    bare = replace(unthread_sample.two_sets(), guide=None)
    walk = hanging(bare, (), ()).guide
    assert bare.guide is None and walk is not None and walk.steps[-1].do == "Unthread it."
    assert hanging(replace(unthread_sample.first(), guide=None), (), ()).guide is None, "a one-tap case plays no walk"
    own = unthread_sample.first()
    assert hanging(own, (), ()).guide == own.guide and own.guide is not None
    assert hanging(own, ("x",), ()).guide is None, "an authored guide stays on the ring as first hung"


def test_the_probe_can_return_a_label_it_did_not_expect() -> None:
    assert _labels()["seal"] == "Seal it"
