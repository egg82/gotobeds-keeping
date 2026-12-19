"""The ending-scene search's further steering (`sim/scenes/alternatives.py`, `sim/scenes/leanings.py`): a scene's
conditions steered by their other ways, a ring it waits on lapsed left unrenewed, a leaning toward the one colouring it
waits on, and the player that plays a candidate staying up and refusing as it says."""

import random
from collections.abc import Mapping
from dataclasses import replace

from gotobeds_app.engine import Hung, Renew, Slot, StayUp, Thread, When, apply, new_game, stay_up_offer
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from gotobeds_app.engine.standing.pages import finishing_piece
from gotobeds_app.engine.standing.patrons import BOND, worth
from gotobeds_app.engine.standing.record import KEPT_BROKEN, POOR_BROKEN, record
from gotobeds_app.sim.run import play
from gotobeds_app.sim.branches.check import together
from gotobeds_app.sim.branches.placed import LET_GO
from gotobeds_app.sim.branches.shop import BACK_ROOM
from gotobeds_app.sim.branches.trust import best, bond_aims
from gotobeds_app.sim.branches.terms import PREFIX
from gotobeds_app.sim.scenes.alternatives import alternatives
from gotobeds_app.sim.scenes.leanings import FREE, NEW_YEARS, TOPUP, YEARS, Candidate, candidate_player, forgettings, leanings, \
    recorded, unrenewed
from tests.intro_contract.test_back_room_waits import owed_night
from tests.sim_contract.lib import library


def _ending(*states: str, ending: str = "nine_nights") -> When:
    return When(None, states, ending=ending)


def test_a_scene_on_one_colouring_leans_toward_it_and_one_on_several_does_not():
    lib = library()
    sleep, = leanings(lib, _ending("sleep"))
    memories, = leanings(lib, _ending("memories"))
    light, = leanings(lib, _ending("light"))
    shop, = leanings(lib, _ending("some", ending="the_shop"))
    assert (sleep.stays, sleep.refusals, sleep.lean) == (FREE, ((),), {})
    assert (memories.stays, memories.refusals, memories.lean) == (TOPUP, (YEARS, NEW_YEARS, (Renew,)), forgettings(lib))
    assert (light.stays, light.refusals) == (None, (NEW_YEARS, (Renew,)))
    assert (shop.every_route, shop.refusals, shop.breaks) == (True, (BACK_ROOM,), POOR_BROKEN - 1)
    assert [leanings(lib, _ending(*c, ending="the_shop"))[0].breaks for c in (("few",), ("many",), ("some", "many"))] == \
        [None, KEPT_BROKEN, KEPT_BROKEN], "each shop band's most broken promises; several colourings lean to the best"
    assert leanings(lib, _ending("memories", "sleep", "years", "light")) == ()


def test_the_memories_lean_works_every_forgetting_into_its_wish_kept():
    lean = forgettings(library())
    assert lean["lettice_forget"] == "brother_burnt" and lean["ivy_forget"] == "ivy_face_kept"
    assert lean["wilf_forget_dare"] == "wilf_eel_kept" and len(lean) == 6


def test_a_ring_waited_on_gone_and_never_hung_is_left_unrenewed():
    either = When(None, ("lapsed", "hung"), ring="sedge_alms")
    assert unrenewed(either) == frozenset()
    assert unrenewed(When(None, ("lapsed",), ring="sedge_ferry", also=(either,))) == frozenset({"sedge_ferry"})
    gone = When(None, ("lapsed", "let_go", "released", "unhung"), ring="sedge_girl", also=(either,))
    assert unrenewed(gone) == frozenset({"sedge_girl"})
    assert unrenewed(When(None, ("let_go", "released"), ring="sedge_girl")) == frozenset()


def test_rings_waited_on_hung_together_are_declined_and_a_night_stayed_up():
    two = When(None, ("hung",), ring="sedge_alms", also=(When(None, ("hung",), ring="sedge_girl"),))
    [lean] = leanings(library(), two)
    assert lean.lean == {"wat_sedge_rings": "declined"} and lean.stays == "free"
    assert leanings(library(), When(None, ("hung",), ring="sedge_alms")) == ()


def test_the_back_step_leaning_leaves_the_visits_the_scene_waits_on_to_its_own_steering():
    """new_carried_step waits on Abner's offer not carried: the leaning that brings Ebba to the step would serve it."""
    lib = library()
    step = {"hold": "post", "is": ["step"]}
    plain, = leanings(lib, _wanting(step))
    unserved, = leanings(lib, _wanting(step, {"beat": "abner_offer", "is": ["left", "none", "declined"]}))
    assert plain.lean["abner_offer"] == "abner_carried"
    assert unserved.lean == {v: o for v, o in plain.lean.items() if v != "abner_offer"}


def test_a_kept_result_is_steered_by_each_reply_that_leaves_it():
    """Gran kept: Bryony asking first (her sundew offer then never comes), then the shop asking in her place."""
    lib = library()
    found = alternatives(lib, [When("bryony_keep_gran", ("gran_kept",))], 408)
    assert ("bryony_keep_gran", "you_asked") in [a[0] for a in found]


def test_a_term_is_steered_on_each_visit_that_offers_it_latest_first():
    lib = library()
    found = alternatives(lib, [When(None, ("rarity",), terms="bryony")], 408)
    gran = (("bryony_keep_gran", "you_asked"), ("bryony_keep_gran", PREFIX + "rarity"))
    assert gran in found


def test_a_term_on_a_named_job_is_steered_on_that_job_alone():
    lib = library()
    on = When(None, ("rarity",), terms="bryony", job="bryony_keep_gran")
    assert together(lib.world(), [(on, "rarity")], 408) == (("bryony_keep_gran", PREFIX + "rarity"),)
    assert {b for a in alternatives(lib, [on], 408) for b, _ in a} == {"bryony_keep_gran"}


def test_a_candidate_stays_up_on_free_nights_with_work_and_never_works_what_it_refuses():
    """Staying up is offered only with work to do tonight (#746), so a candidate stays up on a night where Kit's threading
    is owed, and then leaves it undone as its refusals say."""
    lib = library()
    world = lib.world()
    night = owed_night()
    awake = candidate_player(world, Candidate((), BACK_ROOM))
    assert not isinstance(awake(night, lib, world, random.Random(1)), StayUp)
    player = candidate_player(world, Candidate((), BACK_ROOM, stays=FREE))
    assert isinstance(player(night, lib, world, random.Random(1)), StayUp)
    state = apply(night, StayUp(), world)
    while state.slot is night.slot and state.day == night.day:
        command = player(state, lib, world, random.Random(1))
        assert not isinstance(command, Thread)
        state = apply(state, command, world)
    assert state.workings == ()


def test_a_candidate_stays_up_for_two_rings_giving_way_tonight_though_the_morning_brings_somebody():
    """Mother Sedge's almswoman's and girl's rings last until one night, and the night's hours renew one. #1230 put a scene on
    the morning after, and a player who then slept lost three of the endings' scenes."""
    lib = library()
    world = lib.world()
    both = tuple(Hung(r, 46, holders=("wat",)) for r in ("sedge_alms", "sedge_girl"))
    night = replace(new_game(1, world), day=46, slot=Slot.NIGHT, hours_left=6, wall=both)
    offer = stay_up_offer(night, world)
    assert offer is not None and offer.refused is None and offer.later, "the morning brings nobody, so nothing is checked"

    def up(candidate: Candidate, wall: tuple[Hung, ...] = both) -> bool:
        return isinstance(candidate_player(world, candidate)(replace(night, wall=wall), lib, world, random.Random(1)), StayUp)

    assert up(Candidate((), stays=FREE))
    assert not up(Candidate((), stays=FREE), both[:1])
    assert not up(Candidate((), stays=FREE), (both[0], replace(both[1], due=47)))
    assert not up(Candidate((), stays=FREE, unrenewed=frozenset({"sedge_girl"})))
    assert not up(Candidate((), (Renew,), stays=FREE))
    assert not up(Candidate(()))


def test_a_patron_held_at_the_bond_earns_it_cheapest_then_lets_go_and_finishes_their_way():
    """Each visit served earns while trust is short of the bond, the one that reaches it by the least, every later one let
    go, and the way's finishing visit served as `"close"` serves it; Maud's yesterday takes sage (1), not her release (2)."""
    world = library().world()
    visits = {v.id: v for v in world.content.visits}
    abner = bond_aims(world, "abner", 283)
    assert abner[:2] == (("abner_maud_sleep", "abner_release"), ("abner_maud_yesterday", "abner_sage"))
    for patron in ("bryony", "wat", "lettice", "abner"):
        piece = finishing_piece(world, patron)
        finisher = piece.learned.beat if piece is not None and isinstance(piece.learned, When) else None
        total = before = 0
        for beat, aim in bond_aims(world, patron, 283):
            visit = visits[beat]
            if beat == finisher:
                assert aim == best(visit), (patron, beat)
            elif total >= BOND or aim == LET_GO[visit.kind]:
                assert aim == LET_GO[visit.kind], (patron, beat, total)
            else:
                before, total = total, total + worth(visit.on_outcome[aim])
        assert before < BOND <= total, (patron, before, total)


def _wanting(*conditions: Mapping[str, object]) -> When:
    return when_from_data(list(conditions), "when")


def test_a_scene_on_the_counters_record_leans_toward_it():
    lib = library()
    ending = {"ending": "led_home", "is": ["years"]}
    wrong, = leanings(lib, _wanting(ending, {"record": "cause", "is": ["wrong", "both"]}))
    assert (wrong.obliging, wrong.breaks) == (True, None)
    kept, = leanings(lib, _wanting(ending, {"record": "counter", "is": ["kept"]}))
    mixed, = leanings(lib, _wanting(ending, {"record": "counter", "is": ["mixed"]}))
    assert (kept.breaks, mixed.breaks, kept.obliging) == (KEPT_BROKEN, POOR_BROKEN - 1, False)
    assert leanings(lib, _wanting(ending, {"record": "counter", "is": ["poor"]})) == ()
    assert leanings(lib, _wanting(ending, {"record": "cause", "is": ["none", "broken"]})) == ()
    assert recorded(_wanting(ending)) == ()


def test_the_shops_leaning_takes_on_wrong_remedies_when_the_scene_waits_on_them():
    lib = library()
    shop = {"ending": "the_shop", "is": ["few"]}
    plain, = leanings(lib, _wanting(shop))
    wrong, = leanings(lib, _wanting(shop, {"record": "cause", "is": ["wrong", "both"]}))
    assert (plain.obliging, wrong.obliging) == (False, True)
    assert (wrong.every_route, wrong.refusals) == (plain.every_route, plain.refusals)


def test_an_obliging_candidate_serves_the_ordinary_customers_what_they_asked_and_a_plain_one_the_real_problem():
    lib, shares = library(), {}
    for obliging in (False, True):
        run = play(lib, 1, "obliging-candidate", 40, using=candidate_player(lib.world(), Candidate((), obliging=obliging)),
                   checked=False)
        found = record(run.state, lib.world())
        shares[obliging] = found.right * 100 // found.serves
    assert shares[False] > 90 and shares[True] < 50, shares
