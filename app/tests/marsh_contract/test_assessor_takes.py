"""The notice takes what the weighing wrote (#967; docs/decisions/marsh.md, "The notice takes what the weighing wrote"):
every unit held, for good, recorded in the notice's own result and said in its scene; nothing when nothing was written or
none is held. Day 11 is a weighing on the shipped content, day 18 with two keepings a notice."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.assessor import assessor_view
from gotobeds_app.engine.content.assessor import assessor_from_data
from gotobeds_app.engine.content.error import ContentFormatError
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

WEIGH, NOTICE, TOOK = "cobb_weighs", "cobb_notice", "cobb_notice_took"


def _walk(state: engine.State, scene: str) -> engine.State:
    world = library().world()
    while engine.counter(state, world) != scene:
        state = engine.apply(state, engine.Next(), world)
    return state


def _notice(written: str | None, stock: tuple[tuple[str, int], ...]) -> engine.State:
    """The notice at the counter on day 18, after a weighing that wrote `written` (None: nothing), with `stock` held."""
    rows = ((("cobb_introduced", "seen"),) + (() if written is None else ((WEIGH, written),)) + ((WEIGH, "seen"),))
    return _walk(replace(on(18, (2, 8)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=rows, met=("cobb",),
                         stock=stock), NOTICE)


def _says(state: engine.State) -> dict[str, str]:
    view = counter_view(state, library().world())
    assert view is not None
    return {x.id: "".join(s.text for s in x.spans) for x in view.lines}


def test_the_notice_takes_every_unit_of_the_written_item_and_records_it() -> None:
    before = _notice("sundew", (("sundew", 3), ("spirits", 2), ("salt", 1)))
    after = engine.apply(before, engine.Next(), library().world())
    assert after.held("sundew") == 0 and after.held("spirits") == 2 and after.held("salt") == 1
    assert [r for r in after.results if r[0] == NOTICE] == [(NOTICE, "sundew"), (NOTICE, "seen")]


def test_the_notice_says_it_takes_the_item_after_citing_it() -> None:
    says = _says(_notice("spirits", (("spirits", 1),)))
    ids = list(says)
    assert ids == ["cobb_notice_door", "cobb_notice_cited", TOOK, "cobb_notice_text"]
    assert says[TOOK] == "He boxes the spirits and writes it on the form."


@pytest.mark.parametrize(("written", "stock"), [("sundew", (("spirits", 1),)), (None, (("sundew", 1),))],
                         ids=["sold since", "nothing written"])
def test_a_notice_with_nothing_to_take_takes_nothing_and_says_nothing_of_it(
        written: str | None, stock: tuple[tuple[str, int], ...]) -> None:
    before = _notice(written, stock)
    after = engine.apply(before, engine.Next(), library().world())
    assert after.stock == before.stock
    assert [r for r in after.results if r[0] == NOTICE] == [(NOTICE, "seen")]
    assert TOOK not in _says(before)


def test_the_state_block_still_says_what_the_notice_took_once_it_is_gone() -> None:
    world = library().world()
    after = engine.apply(_notice("sundew", (("sundew", 2),)), engine.Next(), world)
    view = assessor_view(after, world)
    assert view is not None
    assert view.last_visit is not None and TOOK in [x.id for x in view.last_visit.lines]


@pytest.mark.parametrize(("item", "said"), [("sundew", "the sundew"), ("horse_chestnut", "the horse chestnuts"),
                                            ("spirits", "the spirits"), ("camphor", "the camphor")])
def test_the_weighing_warns_it_will_take_the_item_it_wrote(item: str, said: str) -> None:
    weighing = _walk(replace(on(11, (2,)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=(("cobb_introduced", "seen"),),
                             met=("cobb",), stock=((item, 1),)), WEIGH)
    says = _says(weighing)
    assert "cobb_weigh_signed" not in says and says["cobb_weigh_signed_item"].endswith(f"will have me take {said} when I next call.")
    assert f" {said} on his form" in says["cobb_weigh_found"]


def test_a_weighing_that_writes_nothing_keeps_its_closing_line() -> None:
    weighing = _walk(replace(on(11, (2,)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=(("cobb_introduced", "seen"),),
                             met=("cobb",), stock=(("salt", 1),)), WEIGH)
    says = _says(weighing)
    assert "cobb_weigh_signed_item" not in says and says["cobb_weigh_signed"].endswith("do more when I next call.")


def test_the_notice_stage_names_the_item_once_a_weighing_wrote_it() -> None:
    world = library().world()
    def name(state: engine.State) -> str:
        view = assessor_view(state, world)
        assert view is not None
        return next(s.name for s in view.stages if s.id == "notice")
    assert name(_notice("spirits", ())) == "serves a notice and takes Ebba's recipe book and the spirits to the county"
    assert name(_notice(None, ())) == "serves a notice and takes Ebba's recipe book to the county"


@pytest.mark.parametrize("before", [(), ("sundew",)], ids=["first weighing", "second weighing"])
def test_while_the_weighing_is_at_the_counter_the_notice_stage_names_the_item_it_writes(before: tuple[str, ...]) -> None:
    world = library().world()
    rows = (("cobb_introduced", "seen"), *((r for x in before for r in ((WEIGH, x), (WEIGH, "seen")))))
    weighing = _walk(replace(on(11, (2,)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=rows, met=("cobb",),
                             stock=(("sundew", 1), ("spirits", 1))), WEIGH)
    view = assessor_view(weighing, world)
    assert view is not None
    item = "spirits" if before else "sundew"
    assert f" the {item} on his form" in _says(weighing)["cobb_weigh_new" if before else "cobb_weigh_found"]
    assert next(s.name for s in view.stages if s.id == "notice") == (
        f"serves a notice and takes Ebba's recipe book and the {item} to the county")


def test_takes_without_cites_and_took_without_takes_are_not_content() -> None:
    stage = {"id": "s", "name": "n", "label": "l", "level": 1, "scene": "x", "source": "design"}
    base: dict[str, Any] = {"visits_on": "cobb", "signs": [], "source": "design"}
    with pytest.raises(ContentFormatError):
        assessor_from_data({**base, "stages": [{**stage, "takes": True}]})
    with pytest.raises(ContentFormatError):
        assessor_from_data({**base, "stages": [{**stage, "writes": True, "found": {"after": "a", "lines": ["b"], "took": ["c"]}}]})
    with pytest.raises(ContentFormatError):
        assessor_from_data({**base, "stages": [{**stage, "cites": "s", "takes": True, "takes_name": "takes it"}]})
