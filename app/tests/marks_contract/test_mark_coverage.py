"""Every way a visit can end has a mark in play before the ending day (`content/marks/`; docs/decisions/principles.md,
"Every choice leaves a mark the player can see or hear"): the shipped content's unread tokens are exactly the held
ones, and the check goes red on a planted unread token."""
from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.content.marks import load_held, named, tokens, unread
from gotobeds_app.content.variants.reads import with_reads
from gotobeds_app.engine import When
from gotobeds_app.services import shipped


def _without(library: Library, *scenes: str) -> Library:
    return replace(library, content=replace(library.content, scenes=tuple(s for s in library.content.scenes if s.id not in scenes)))


def _rewhen(library: Library, rewhen: dict[str, When]) -> Library:
    """`library` with the scenes in `rewhen` given those `when`s, and what each base reads worked out again from them."""
    scenes = tuple(replace(s, when=rewhen[s.id]) if s.id in rewhen else s for s in library.content.scenes)
    content = replace(library.content, scenes=scenes)
    return replace(library, content=with_reads(content, library.threadings, library.unthreadings, library.callings,
                                               library.forgettings))


def test_the_check_sees_the_content() -> None:
    library = shipped()
    assert len(tokens(library)) > 100, "the check would pass on nothing"
    assert ("wilf_eels", "left") in tokens(library)


def test_every_unread_token_is_held_and_every_held_token_is_unread() -> None:
    found, held = unread(shipped()), load_held()
    assert sorted(found - held.keys()) == [], "a way a visit can end has no mark in play: add an echo"
    assert sorted(held.keys() - found) == [], "a held token now has a mark (or is gone): take it off held.json"


def test_a_planted_unread_token_is_caught() -> None:
    assert ("abner_offer", "left") in unread(_without(shipped(), "echo_abner_offer_left", "echo_abner_offer_left_step"))


def test_a_reader_that_waits_on_an_ending_is_not_in_play() -> None:
    library = shipped()
    echoes = {e: library.content.scene_by_id[e].when for e in ("echo_abner_offer_left", "echo_abner_offer_left_step")}
    late = {e: replace(w, also=(*w.also, When(beat=None, states=("memories",), ending="spread_thin"))) for e, w in echoes.items()
            if w is not None}
    assert len(late) == 2
    assert ("abner_offer", "left") in unread(_rewhen(library, late))


def test_a_condition_naming_every_way_is_ordering_not_a_mark() -> None:
    library = shipped()
    every = When(beat="wilf_eels", states=("traded", "left"))
    assert named(library, every) == frozenset()
    assert named(library, When(beat="wilf_eels", states=("left",))) == {("wilf_eels", "left")}


def test_an_offer_whose_due_day_runs_into_the_ending_is_exempt_until_a_day_follows_it() -> None:
    library = shipped()
    assert not any(v == "abner_maud_changing" for v, _ in tokens(library))
    content, days = library.content, library.content.days
    extra = replace(days.played[0], day=280, beats={s: () for s in days.played[0].beats})
    sooner = tuple(replace(v, due_in_days=2) if v.id == "abner_maud_changing" else v for v in content.visits)
    later = replace(library, content=replace(content, visits=sooner, days=replace(days, played=(*days.played, extra))))
    assert ("abner_maud_changing", "declined") in tokens(later)


def test_a_ring_lapsed_condition_reads_the_reply_that_lapses_that_ring() -> None:
    library = shipped()
    assert named(library, When(beat=None, ring="sedge_ferry", states=("lapsed",))) == {("wat_sedge_rings", "ferry_lapse")}
    assert ("wat_sedge_rings", "ferry_lapse") not in unread(library)
    assert ("wat_sedge_rings", "ferry_lapse") in unread(_without(_without(library, "echo_sedge_ferry_gone"), "echo_sedge_ferry_promised"))


def test_a_lapsed_condition_reads_the_none_of_each_visit_with_that_promise() -> None:
    library = shipped()
    assert named(library, When(None, ("hob_forget_owed",), lapsed=("hob_forget", "ivy_forget"))) == {("hob_forget", "none")}
    assert named(library, When(None, ("never",), lapsed=("hob_forget",))) == frozenset()


def test_a_visit_with_a_single_way_is_exempt_and_a_second_way_ends_it() -> None:
    library = shipped()
    assert ("josiah_cart", "traded") not in tokens(library)
    visits = tuple(replace(v, leaves={**v.leaves, "left": v.leaves["traded"]}, settles=False) if v.id == "josiah_cart" else v
                   for v in library.content.visits)
    assert ("josiah_cart", "traded") in tokens(replace(library, content=replace(library.content, visits=visits)))


def test_a_visit_that_settles_is_exempt_and_a_trade_visit_that_does_not_is_covered() -> None:
    library = shipped()
    settling = [v for v in library.content.visits if v.settles]
    assert settling and not {s.id for s in settling} & {v for v, _ in tokens(library)}
    eels = library.content.visit_by_id["wilf_eels"]
    assert eels.kind == "trade" and not eels.settles and ("wilf_eels", "left") in tokens(library)
    unset = tuple(replace(v, settles=False) if v.settles else v for v in library.content.visits)
    assert {s.id for s in settling} & {v for v, _ in tokens(replace(library, content=replace(library.content, visits=unset)))}
