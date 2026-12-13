"""An epilogue keyed on what a keeping did also keys on a later beat that lets the keeping go (issue #992): the content
check `let_go_unkeyed`, and Moss's lines once Hob has forgotten her."""
from dataclasses import replace

from gotobeds_app.content.endings.let_go_checks import check_let_go
from gotobeds_app.engine import Content, EndSlot, Reached, apply, close_chosen
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import overriding, shipped_world, walk
from tests.ending_contract.test_walk import crossing


def _problems(content: Content) -> list[tuple[str, str, tuple[str, ...]]]:
    lib = shipped()
    return [(p.where, p.reason, p.detail) for p in check_let_go(content, lib.threadings, lib.unthreadings, lib.callings, lib.forgettings)]


def _at(content: Content, scene: str) -> int:
    return next(k for k, s in enumerate(content.scenes) if s.id == scene)


def _without(content: Content, scene: str, beat: str) -> Content:
    """`content` with `scene`'s condition on `beat` dropped."""
    k = _at(content, scene)
    s = content.scenes[k]
    assert s.when is not None
    first, *rest = (c for c in s.when.conditions if c.beat != beat)
    when = replace(first, also=tuple(rest))
    return replace(content, scenes=(*content.scenes[:k], replace(s, when=when), *content.scenes[k + 1:]))


def test_the_shipped_epilogues_key_on_every_later_letting_go():
    assert _problems(shipped().content) == []


def test_moss_without_hob_forgetting_her_is_refused():
    content = shipped().content
    for scene in ("epi_moss_warm", "epi_moss_marsh"):
        assert _problems(_without(content, scene, "hob_forget")) == [
            (f"scenes[{_at(content, scene)}].when[1]", "let_go_unkeyed", ("hob_forget",))]


def _without_scenes(content: Content, *scenes: str) -> Content:
    """`content` with `scenes` dropped from the close pool's groups."""
    assert content.endings is not None and content.endings.close is not None
    close = content.endings.close
    pool = tuple(replace(g, scenes=tuple(s for s in g.scenes if s not in scenes)) for g in close.pool)
    return replace(content, endings=replace(content.endings, close=replace(close, pool=pool)))


def test_every_outcome_a_forgetting_burns_has_a_scene_in_the_group_that_keeps_its_ring():
    content = shipped().content
    assert content.endings is not None and content.endings.close is not None
    group = next(g for g, x in enumerate(content.endings.close.pool) if "epi_moss_warm" in x.scenes)
    where = f"endings.close.pool[{group}]"
    lost = {"warm": "epi_moss_lost_warm", "marsh": "epi_moss_lost_marsh"}
    for variant, scene in lost.items():
        assert _problems(_without_scenes(content, scene)) == [(where, "let_go_unplayed", ("hob_forget", "hob_pup_lost"))], variant
    assert _problems(_without_scenes(content, *lost.values())) == [(where, "let_go_unplayed", ("hob_forget", "hob_pup_lost"))]


def test_a_later_letting_go_that_cannot_follow_the_outcome_is_passed_over():
    content = shipped().content
    k = next(i for i, v in enumerate(content.visits) if v.id == "abner_maud_changing")
    free = replace(content, visits=(*content.visits[:k], replace(content.visits[k], when=None), *content.visits[k + 1:]))
    assert [p for p in _problems(free) if p[0].startswith(f"scenes[{_at(content, 'epi_maud_whole_warm')}]")] == [
        (f"scenes[{_at(content, 'epi_maud_whole_warm')}].when[1]", "let_go_unkeyed", ("abner_maud_water",))], \
        "Maud made whole and Abner letting her go wait on his years beat standing differently; unpinned, they can meet"


def test_moss_waits_on_the_step_only_while_hob_has_not_forgotten_her():
    w = shipped_world()
    called = (("hob_moss", "moss_called"),)
    state = walk()
    for forget, plays in (((), True), ((("hob_forget", "owed"),), True), ((("hob_forget", "hob_pup_kept"),), False),
                          ((("hob_forget", "hob_pup_lost"),), False)):
        warm = replace(state, ending=Reached("spread_thin", "spread_thin", "light", None),
                       results=overriding(state, (*called, *forget)))
        assert ("epi_moss_warm" in close_chosen(warm, w, "spread_thin")) is plays, forget
        marsh = apply(replace(crossing(), results=(*called, *forget)), EndSlot(), w)
        assert ("epi_moss_marsh" in close_chosen(marsh, w, "into_the_marsh")) is plays, forget


def test_once_hob_has_forgotten_her_his_own_line_plays_in_moss_place():
    w = shipped_world()
    state = walk()
    for result, which in (("hob_pup_kept", "forgot"), ("hob_pup_lost", "lost")):
        burnt = (("hob_moss", "moss_called"), ("hob_forget", result))
        warm = replace(state, ending=Reached("spread_thin", "spread_thin", "light", None), results=overriding(state, burnt))
        assert f"epi_moss_{which}_warm" in close_chosen(warm, w, "spread_thin")
        marsh = apply(replace(crossing(), results=burnt), EndSlot(), w)
        assert f"epi_moss_{which}_marsh" in close_chosen(marsh, w, "into_the_marsh")
