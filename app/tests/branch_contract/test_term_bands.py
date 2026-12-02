"""The simulator's check on terms keyed on trust (`sim/branches/term_bands.py`): every shipped band-keyed term is taken
in a run steered to each band it names, and a term out of reach, or offered beside the one for another band, goes
red."""
import copy
import json
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import Library
from gotobeds_app.content.load import DATA
from gotobeds_app.engine import CONTENT_KINDS, OPTIONAL_CONTENT_KINDS, content_from_data
from gotobeds_app.sim.branches import check_term_bands
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library

SEDGE = "wat_sedge_rings"


def _visits() -> list[dict[str, Any]]:
    return copy.deepcopy(json.loads((DATA / "visits.json").read_text()))


def _with(visits: list[dict[str, Any]]) -> Library:
    """The shipped library with `visits` in place of the shipped visits."""
    raw = {k: json.loads((DATA / f"{k}.json").read_text()) for k in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)
           if (DATA / f"{k}.json").exists()}
    lib = library()
    return replace(lib, content=replace(lib.content, visits=content_from_data({**raw, "visits": visits}).visits))


def _set_trust(visits: list[dict[str, Any]], term: str, bands: list[str] | None) -> None:
    for v in visits:
        for r in v.get("on_outcome", {}).values():
            for t in r.get("terms", []):
                if t["id"] == term:
                    if bands is None:
                        t.pop("trust", None)
                    else:
                        t["trust"] = bands


CASES = [("wat_chestnuts", "even", "wat_kit_renewal"), ("wat_chestnuts_dear", "wary", SEDGE)]
"""Each band-keyed term and band whose first offering takes it, with the visit that does."""


def test_every_shipped_band_keyed_term_and_band_has_a_case_here() -> None:
    shipped = {(t.id, b) for v in library().content.visits for r in v.on_outcome.values() for t in r.terms
               for b in t.trust}
    assert shipped == {(t, b) for t, b, _ in CASES} | {("wat_chestnuts", "close")}


@pytest.mark.parametrize(("term", "band", "visit"), CASES)
def test_a_shipped_band_keyed_term_is_taken_in_its_band(term: str, band: str, visit: str) -> None:
    lib = library()
    [branch] = check_term_bands(lib, lib.world(), frozenset({term}), frozenset({band}), checked=False)
    assert (branch.beat, branch.state, branch.came, branch.failures) == (f"{term} on {visit}", band, True, ())


def test_close_is_out_of_reach_on_wats_first_visits() -> None:
    lib = library()
    [branch] = check_term_bands(lib, lib.world(), frozenset({"wat_chestnuts"}), frozenset({"close"}),
                                frozenset({"wat_kit_renewal", SEDGE}), checked=False)
    assert branch.beat == f"wat_chestnuts on {SEDGE}" and not branch.came


def test_close_is_found_on_a_later_visit() -> None:
    lib = library()
    [branch] = check_term_bands(lib, lib.world(), frozenset({"wat_chestnuts"}), frozenset({"close"}),
                                frozenset({"wat_kit_grow"}), checked=False)
    assert (branch.beat, branch.came, branch.failures) == ("wat_chestnuts on wat_kit_grow", True, ())


def test_a_band_out_of_reach_wherever_the_term_is_offered_goes_red() -> None:
    visits = _visits()
    _set_trust(visits, "wat_chestnuts_dear", ["close"])
    for visit, reply in (("wat_kit_grow", "wat_release_kit"), ("wat_kit_again", "wat_kit_again")):
        grow = next(v for v in visits if v["id"] == visit)["on_outcome"][reply]
        grow["terms"] = [t for t in grow["terms"] if t["id"] != "wat_chestnuts_dear"]
    lib = _with(visits)
    [branch] = check_term_bands(lib, lib.world(), frozenset({"wat_chestnuts_dear"}), frozenset({"close"}), checked=False)
    assert branch.beat == f"wat_chestnuts_dear on {SEDGE}" and not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]


def test_a_dearer_term_offered_in_every_band_goes_red_where_it_crowds_out_the_other() -> None:
    visits = _visits()
    _set_trust(visits, "wat_chestnuts_dear", None)
    lib = _with(visits)
    [branch] = check_term_bands(lib, lib.world(), frozenset({"wat_chestnuts"}), frozenset({"close"}),
                                frozenset({"wat_kit_grow"}), checked=False)
    assert branch.beat == "wat_chestnuts on wat_kit_grow" and not branch.came
