"""The broker and Led home need both ways finished (docs/decisions.md, "The patron who trusts you most picks the ending"),
so a player must be able to finish both in one run and still keep both patrons' trust inside the mix's rule. For each,
two distinct schedules, played by the steered simulator player from a new game with every invariant checked, finish both
ways and reach the mix. A content change that leaves either mix with fewer than two such schedules fails here; the
answer is content, never a looser rule (owner ruling on #104 and #111). The rule covers every ending, so Boots that fit,
which needs Bryony's way left unfinished, has two as well."""
import random

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, State, World, finishing_piece, trust
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.players import Player

ENDING_DAY = 284
LET_BRYONY_GO: tuple[Aim, ...] = (("bryony_gran_tired", "none"), ("bryony_tom_cough", "none"),
                                  ("bryony_keep_gran", "left"), ("bryony_keep_cottage", "left"))
LET_LETTICE_GO: tuple[Aim, ...] = (("lettice_dream", "none"), ("lettice_son_walks", "none"), ("lettice_forget", "left"))
LET_WAT_GO: tuple[Aim, ...] = (("wat_kit_renewal", "none"), ("wat_sedge_rings", "none"), ("wat_kit_grow", "none"),
                               ("wat_teaches_calling", "left"), ("wat_kit_cough", "none"))
LET_ABNER_GO: tuple[Aim, ...] = (("abner_maud_sleep", "none"), ("abner_maud_yesterday", "none"),
                                 ("abner_maud_years", "none"), ("abner_maud_water", "none"))
WAT_TEACHES: tuple[Aim, ...] = (("wat_kit_renewal", "wat_told"), ("wat_sedge_rings", "alms_release"),
                                ("wat_teaches_calling", "wat_teaches"))
ABNER_GREY: tuple[Aim, ...] = (("abner_maud_sleep", "abner_release"), ("abner_maud_yesterday", "abner_release_yesterday"),
                               ("abner_maud_years", "abner_release_years"))

SCHEDULES: dict[str, tuple[str, tuple[Aim, ...]]] = {
    "broker, Kit let grow, Maud left grey": ("the_broker", (
        *WAT_TEACHES, ("wat_kit_grow", "wat_release_kit"), *ABNER_GREY, ("abner_maud_dropsy", "abner_angelica"),
        ("abner_maud_changing", "none"), *LET_BRYONY_GO, *LET_LETTICE_GO)),
    "broker, Kit to Saltcote, Maud released whole": ("the_broker", (
        *WAT_TEACHES, ("wat_kit_grow", "wat_tonic"), ("wat_kit_cough", "kit_to_saltcote"), *ABNER_GREY,
        ("abner_maud_dropsy", "abner_comfrey"), ("abner_maud_changing", "abner_release_whole"),
        *LET_BRYONY_GO, *LET_LETTICE_GO)),
    "led home, Lettice confesses": ("led_home", (
        ("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"), ("bryony_keep_gran", "left"),
        ("bryony_keep_cottage", "left"), ("lettice_dream", "lettice_confessed"), ("lettice_coat", "coat_burns"),
        ("lettice_son_walks", "none"), ("lettice_forget", "left"), *LET_WAT_GO, *LET_ABNER_GO)),
    "led home, Lettice's boy kept awake": ("led_home", (
        ("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"), ("bryony_keep_gran", "left"),
        ("bryony_keep_cottage", "left"), ("lettice_dream", "lettice_strong_tea"), ("lettice_coat_held", "coat_held"),
        ("lettice_son_walks", "boy_awake"), ("lettice_forget", "left"), *LET_WAT_GO, *LET_ABNER_GO)),
    "boots, Bryony asks for Gran's keeping": ("boots_that_fit", (
        *WAT_TEACHES, ("wat_kit_grow", "wat_tonic"), ("wat_kit_cough", "wat_linctus"),
        ("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"),
        ("bryony_keep_gran", "bryony_asked"), *LET_LETTICE_GO, *LET_ABNER_GO)),
    "boots, Bryony asks for the cottage and seventeen": ("boots_that_fit", (
        *WAT_TEACHES, ("wat_kit_grow", "wat_settled"), ("wat_kit_cough", "none"), ("bryony_gran_tired", "bryony_sleep_tea"),
        ("bryony_tom_cough", "bryony_told"), ("bryony_keep_gran", "left"), ("bryony_keep_cottage", "bryony_asked_cottage"),
        ("bryony_asks_seventeen", "bryony_asked_seventeen"), *LET_LETTICE_GO, *LET_ABNER_GO)),
}


def _once_per_state(player: Player) -> Player:
    """`player`, asked once per state: the run asks again for each retry, and the steered player's answer for a state
    never changes, so the same command comes back for the cost of one ask."""
    last: list[tuple[State, Command]] = []

    def asked(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if not last or last[0][0] is not state:
            last[:] = [(state, player(state, library, world, rng))]
        return last[0][1]

    return asked


@pytest.mark.parametrize("name", SCHEDULES)
def test_a_schedule_finishes_both_ways_and_reaches_the_mix(name: str):
    mix, aims = SCHEDULES[name]
    lib = shipped()
    w = lib.world()
    run = play(lib, 1, name, ENDING_DAY, using=_once_per_state(steered(aims)))
    assert run.failures == ()
    endings = w.content.endings
    assert endings is not None
    row = next(e for e in endings.endings if e.id == mix)
    learned = {x for x, _ in run.state.learned}
    for patron in row.patrons:
        piece = finishing_piece(w, patron)
        assert piece is not None and (piece.id in learned) == (patron in row.finished), patron
    top, second = sorted((trust(run.state, p) for p in row.patrons), reverse=True)
    assert second > 0 and 4 * second >= 3 * top
    assert run.state.ending is not None and run.state.ending.id == mix


def test_each_mix_has_two_distinct_schedules():
    by_mix: dict[str, set[frozenset[Aim]]] = {}
    for mix, aims in SCHEDULES.values():
        by_mix.setdefault(mix, set()).add(frozenset(aims))
    assert {m: len(s) >= 2 for m, s in by_mix.items()} == {"the_broker": True, "led_home": True, "boots_that_fit": True}
