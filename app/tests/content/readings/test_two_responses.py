"""A person-reading's condition takes two humane responses (docs/decisions/counter.md, "A person-reading offers two
humane responses"): both meet the real problem at the same trust, the second never displaces the first in what later
content reads, and the warned release is the plain one's twin."""
from collections.abc import Callable

from gotobeds_app import engine
from gotobeds_app.minigames.diagnosis import check_case
from gotobeds_app.services import shipped
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
SECONDS = {
    "bryony_tom_cough": ("tonic_told", "tonic_gran"),
    "bryony_tom_again": ("again_tonic_told", "again_tonic_gran"),
    "bryony_friend_awake": ("say_her_sleep", "friend_stands"),
    "wat_kit_renewal": ("tell_kit", "kit_asks_first"),
    "wat_kit_cough": ("easy_end_kit", "awake_end_kit"),
    "wat_almswoman_chest": ("fetch_nephew", "sit_with_her"),
    "lettice_dream": ("ask_door", "read_label"),
    "lettice_coat": ("burn_with_her", "burn_at_home"),
    "lettice_coat_held": ("tell_held", "ask_ribbon"),
    "lettice_son_walks": ("tell_awake", "ask_boy"),
    "abner_maud_years": ("release_years", "release_years_warned"),
    "abner_maud_water": ("let_go_maud", "goodbye_gate"),
}
"""Each reading with its first response and its second."""


def _outcomes(visit_id: str) -> tuple[str, str]:
    case = LIB.cases[LIB.content.visit_by_id[visit_id].case or ""]
    first, second = SECONDS[visit_id]
    return case.remedy(first).outcome, case.remedy(second).outcome


def test_each_reading_s_condition_takes_both_responses_and_both_meet_it_at_the_same_trust() -> None:
    for visit_id, pair in SECONDS.items():
        visit = LIB.content.visit_by_id[visit_id]
        case = LIB.cases[visit.case or ""]
        assert {w.remedy for w in check_case(case).winners} == set(pair), visit_id
        assert [c for c, rs in case.treats.items() if set(pair) <= set(rs)] != [], visit_id
        first, second = (visit.on_outcome[o] for o in _outcomes(visit_id))
        assert first.meets == second.meets == "real_problem", visit_id
        assert (first.trust, first.lets_go) == (second.trust, second.lets_go), visit_id
        assert second.works is None and second.hands_over is None, visit_id


def _reads(beat: str, token: str) -> Callable[[engine.When | None], bool]:
    def reads(when: engine.When | None) -> bool:
        return when is not None and any(c.beat == beat and token in c.states for c in when.conditions)
    return reads


def test_every_name_on_ebba_s_list_a_first_response_writes_the_second_writes_too() -> None:
    learned = [(e.id, e.learned) for e in LIB.content.grimoire.entries
               if e.about[0] == "list" and isinstance(e.learned, engine.When)]
    for visit_id in SECONDS:
        first, second = _outcomes(visit_id)
        for entry, when in learned:
            assert _reads(visit_id, first)(when) == _reads(visit_id, second)(when), (visit_id, entry)


def test_the_warned_release_is_the_plain_one_s_twin_and_whatever_reads_one_reads_both() -> None:
    plain, warned = (LIB.unthreadings[c] for c in ("maud_years", "maud_years_warned"))
    assert (plain.ring, plain.case.frees) == (warned.ring, warned.case.frees)
    assert (plain.case.outcome, warned.case.outcome) == ("maud_grey_hair", "maud_grey_warned")
    beats = (*LIB.content.scenes, *LIB.content.visits)
    hair, grey = _reads("abner_maud_years", "maud_grey_hair"), _reads("abner_maud_years", "maud_grey_warned")
    readers = {b.id for b in beats if hair(b.when)}
    assert {"abner_maud_dropsy", "abner_maud_changing", "new_maud_grey"} <= readers
    assert readers == {b.id for b in beats if grey(b.when)} - {"echo_abner_bed"}


def test_sending_bryony_to_gran_first_closes_her_visit_at_the_trust_telling_her_straight_earns() -> None:
    state = engine.replay(1, (), WORLD)
    for _ in range(120):
        if engine.counter(state, WORLD) == "bryony_tom_cough":
            break
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    told, gran = (engine.apply(state, engine.Serve("bryony_tom_cough", "bryony_unwilling", r), WORLD)
                  for r in SECONDS["bryony_tom_cough"])
    assert (told.results[-1], gran.results[-1]) == (("bryony_tom_cough", "bryony_told"), ("bryony_tom_cough", "bryony_to_gran"))
    assert engine.trust(told, "bryony") == engine.trust(gran, "bryony")
    assert all(o.visit != "bryony_tom_cough" for o in gran.ledger)
