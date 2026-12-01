"""The simulator's names check (`sim/branches/names.py`): every name on Ebba's list in the shipped content is written in a
run steered to each state its `learned` names; a run that never writes it goes red, and a name no run is steered to
is named not checked. A name whose beat falls after `PR_DAYS` is left to the nightly simulator, which runs them all:
a steered run that far into the year is over this suite's per-test budget."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Entry, Grimoire, When
from gotobeds_app.sim.branches.names import NAME_WRITTEN, NAMES_UNSTEERED, Named, check_names
from gotobeds_app.sim.violation import NOT_CHECKED
from tests.sim_contract.lib import library

PR_DAYS = 200


def _day(beat: str | None) -> int:
    return next((d.day for d in library().content.days.played for b in d.beats.values() if beat in b), 0)


SHIPPED = sorted((e.id, x) for e in library().content.grimoire.entries if e.about[0] == "list" and isinstance(e.learned, When)
                 and _day(e.learned.beat) <= PR_DAYS for x in e.learned.states)


def _only(lib: Library, *entries: Entry) -> Library:
    return replace(lib, content=replace(lib.content, grimoire=Grimoire(lib.content.grimoire.tags, entries)))


@pytest.mark.parametrize(("entry", "state"), SHIPPED)
def test_every_shipped_name_is_written_by_a_run_steered_to_its_beat(entry: str, state: str):
    lib = library()
    [e] = [x for x in lib.content.grimoire.entries if x.id == entry]
    assert isinstance(e.learned, When)
    named = check_names(_only(lib, replace(e, learned=replace(e.learned, states=(state,)))))
    assert [(n.entry, n.state, n.written, n.failures) for n in named] == [(entry, state, True, ())]


def test_a_run_that_never_writes_the_name_goes_red():
    lib = library()
    [e] = [x for x in lib.content.grimoire.entries if x.id == "list_lettice"]
    [run] = [n.run for n in check_names(_only(lib, e))][:1]
    [failure] = Named("list_lettice", "coat_burns", run, False).failures
    assert failure.violation.invariant == NAME_WRITTEN and "list_lettice" in failure.violation.detail


def test_a_name_on_no_single_beat_is_named_not_checked():
    lib = library()
    [e] = [x for x in lib.content.grimoire.entries if x.id == "list_lettice"]
    both = When("lettice_coat", ("coat_burns",), also=(When(None, ("close",), trust="lettice"),))
    assert check_names(_only(lib, replace(e, learned=both))) == ()
    assert NAMES_UNSTEERED in NOT_CHECKED
    NOT_CHECKED.pop(NAMES_UNSTEERED)
